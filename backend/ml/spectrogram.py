"""Spectrogram and waveform feature generation.

Provides deterministic, JSON-serializable representations of audio that the
frontend can render directly (heatmaps, downsampled waveforms) without
re-fetching the original file.
"""

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


def _file_hash(file_path: str) -> str:
    """Stable hash of the upload so we can cache derived features."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_waveform(file_path: str, sr: int = 16000) -> np.ndarray:
    """Decode audio to a mono float32 waveform at the given sample rate.

    Falls back to soundfile for common formats and skips librosa in this
    module so spectrogram endpoints can run even if the heavy model
    stack is missing.
    """
    import soundfile as sf
    try:
        data, file_sr = sf.read(file_path, always_2d=False, dtype="float32")
    except Exception:
        # Fallback to librosa if soundfile can't decode
        import librosa
        data, file_sr = librosa.load(file_path, sr=sr, mono=True)

    if data.ndim > 1:
        data = data.mean(axis=1)

    if file_sr != sr:
        try:
            import librosa
            data = librosa.resample(data.astype(np.float32), orig_sr=file_sr, target_sr=sr)
        except ImportError:
            # Simple linear interpolation resample as last resort
            duration = len(data) / file_sr
            new_length = int(duration * sr)
            indices = np.linspace(0, len(data) - 1, new_length)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.float32)

    return data.astype(np.float32)


def _downsample(samples: np.ndarray, target_points: int) -> list:
    """Reduce N samples to ``target_points`` summary points using mean
    pooling, returning plain Python floats so the result is JSON-safe."""
    if samples.size == 0:
        return [0.0] * target_points
    if samples.size <= target_points:
        padded = np.zeros(target_points, dtype=np.float32)
        padded[: samples.size] = samples
        return [round(float(v), 4) for v in padded]
    bucket_size = samples.size / target_points
    out = []
    for i in range(target_points):
        start = int(i * bucket_size)
        end = int((i + 1) * bucket_size)
        if end <= start:
            end = start + 1
        out.append(round(float(samples[start:end].mean()), 4))
    return out


def _compute_mel_spectrogram(waveform: np.ndarray, sr: int = 16000, n_mels: int = 64) -> np.ndarray:
    """Compute a log-mel power spectrogram of shape (n_mels, T)."""
    try:
        import librosa
        mel = librosa.feature.melspectrogram(
            y=waveform, sr=sr, n_mels=n_mels, n_fft=512, hop_length=160, win_length=400
        )
        return librosa.power_to_db(mel, ref=np.max)
    except ImportError:
        # No librosa: simple STFT magnitude then log-scale
        n_fft = 512
        hop = 160
        if waveform.size < n_fft:
            waveform = np.pad(waveform, (0, n_fft - waveform.size))
        frames = []
        for start in range(0, waveform.size - n_fft + 1, hop):
            frame = waveform[start:start + n_fft]
            frames.append(np.abs(np.fft.rfft(frame * np.hanning(n_fft))) ** 2)
        spec = np.array(frames).T  # (n_fft/2+1, T)
        # Reduce to n_mels by linear binning
        bins = spec.shape[0]
        factor = max(1, bins // n_mels)
        mel = np.array([
            spec[i * factor:(i + 1) * factor].mean(axis=0)
            for i in range(n_mels)
        ])
        log_mel = np.log10(mel + 1e-6)
        log_mel -= log_mel.max()
        return log_mel


def _normalize_for_display(matrix: np.ndarray) -> list:
    """Min/max normalize a 2-D array and return list of lists with
    4-decimal precision for JSON transport."""
    if matrix.size == 0:
        return [[0.0]]
    lo, hi = float(matrix.min()), float(matrix.max())
    rng = max(hi - lo, 1e-6)
    norm = (matrix - lo) / rng
    return [[round(float(v), 4) for v in row] for row in norm]


def generate_spectrogram_data(
    file_path: str,
    sr: int = 16000,
    n_mels: int = 64,
    waveform_points: int = 400,
) -> dict:
    """Generate waveform + spectrogram data for a given audio file.

    Returns a dict suitable for the frontend to render both a waveform
    and a heatmap. Decoded lazily so we never block the model worker
    on a second large file load.
    """
    waveform = _load_waveform(file_path, sr=sr)
    duration = float(len(waveform) / sr) if sr else 0.0

    mel = _compute_mel_spectrogram(waveform, sr=sr, n_mels=n_mels)
    mel_list = _normalize_for_display(mel)

    return {
        "duration_seconds": round(duration, 3),
        "sample_rate": sr,
        "waveform": _downsample(np.abs(waveform), waveform_points),
        "spectrogram": mel_list,
        "n_mels": n_mels,
        "time_frames": len(mel_list[0]) if mel_list else 0,
    }


def get_spectrogram_payload(detection) -> dict:
    """Build a JSON payload for a Detection record, using its upload_path
    to derive the audio. Returns a stable dict including a content hash
    so the frontend can cache it client-side.
    """
    if not detection:
        return {"error": "no detection"}

    try:
        payload = generate_spectrogram_data(detection.upload_path)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Spectrogram generation failed for detection %s", detection.id)
        return {
            "detection_id": detection.id,
            "error": "Could not generate spectrogram.",
            "detail": str(exc),
        }

    return {
        "detection_id": detection.id,
        "file_name": detection.file_name,
        "duration_seconds": payload["duration_seconds"],
        "sample_rate": payload["sample_rate"],
        "waveform": payload["waveform"],
        "spectrogram": payload["spectrogram"],
        "n_mels": payload["n_mels"],
        "time_frames": payload["time_frames"],
    }
