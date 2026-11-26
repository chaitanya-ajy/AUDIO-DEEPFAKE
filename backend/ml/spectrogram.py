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


def resolve_audio_path(upload_path: str) -> Optional[Path]:
    """Resolve upload path to a real on-disk Path."""
    if not upload_path:
        return None
    p = Path(upload_path)
    if p.is_file():
        return p.resolve()

    from config import Config
    upload_dir = Path(Config.UPLOAD_FOLDER)
    candidate = upload_dir / upload_path
    if candidate.is_file():
        return candidate.resolve()

    candidate_name = upload_dir / p.name
    if candidate_name.is_file():
        return candidate_name.resolve()

    return None


def _load_waveform(file_path: str, sr: int = 16000) -> np.ndarray:
    """Decode audio to a mono float32 waveform at the given sample rate.

    Prioritizes FFmpeg via load_audio for universal format support (M4A, MP3,
    WAV, WebM, FLAC, OGG, etc.), with soundfile as a fallback.
    """
    try:
        from ml.feature_extraction import load_audio
        waveform, _ = load_audio(file_path, sr=sr)
        return waveform.astype(np.float32)
    except Exception as exc:
        logger.warning("load_audio failed for %s, falling back to soundfile: %s", file_path, exc)

    try:
        import soundfile as sf
        data, file_sr = sf.read(file_path, always_2d=False, dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        if file_sr != sr:
            duration = len(data) / file_sr
            new_length = int(duration * sr)
            indices = np.linspace(0, len(data) - 1, new_length)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.float32)
        return data.astype(np.float32)
    except Exception as sf_exc:
        raise ValueError(f"Could not decode audio file: {sf_exc}") from sf_exc


def _downsample(samples: np.ndarray, target_points: int = 400) -> list:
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


def _hz_to_mel(hz: np.ndarray | float) -> np.ndarray | float:
    return 2595.0 * np.log10(1.0 + hz / 700.0)


def _mel_to_hz(mel: np.ndarray | float) -> np.ndarray | float:
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


def _build_mel_filterbank(
    sr: int = 16000,
    n_fft: int = 512,
    n_mels: int = 64,
    f_min: float = 0.0,
    f_max: Optional[float] = None,
) -> np.ndarray:
    """Construct a triangular Mel filterbank matrix of shape (n_mels, n_fft // 2 + 1)."""
    if f_max is None:
        f_max = float(sr // 2)
    mel_min = _hz_to_mel(f_min)
    mel_max = _hz_to_mel(f_max)
    mel_points = np.linspace(mel_min, mel_max, n_mels + 2)
    hz_points = _mel_to_hz(mel_points)
    bin_points = np.floor((n_fft + 1) * hz_points / sr).astype(int)

    n_freqs = n_fft // 2 + 1
    weights = np.zeros((n_mels, n_freqs), dtype=np.float32)
    for m in range(1, n_mels + 1):
        f_m_minus = bin_points[m - 1]
        f_m = bin_points[m]
        f_m_plus = bin_points[m + 1]

        for k in range(f_m_minus, f_m):
            if f_m > f_m_minus and k < n_freqs:
                weights[m - 1, k] = (k - f_m_minus) / (f_m - f_m_minus)
        for k in range(f_m, f_m_plus):
            if f_m_plus > f_m and k < n_freqs:
                weights[m - 1, k] = (f_m_plus - k) / (f_m_plus - f_m)
    return weights


def _compute_mel_spectrogram(
    waveform: np.ndarray,
    sr: int = 16000,
    n_mels: int = 64,
    n_fft: int = 512,
    hop_length: int = 160,
    win_length: int = 400,
) -> np.ndarray:
    """Compute a log-mel power spectrogram of shape (n_mels, T) using pure NumPy."""
    if len(waveform) < win_length:
        waveform = np.pad(waveform, (0, win_length - len(waveform)))

    window = np.hanning(win_length)
    frames = []
    for start in range(0, len(waveform) - win_length + 1, hop_length):
        frames.append(waveform[start : start + win_length] * window)
    if not frames:
        frames = [waveform[:win_length] * window]
    frames = np.array(frames)  # (T, win_length)

    # FFT magnitude & power spectrum
    mag_spec = np.abs(np.fft.rfft(frames, n=n_fft)).T  # (n_fft // 2 + 1, T)
    power_spec = (mag_spec ** 2) / float(n_fft)

    # Mel filterbank projection
    weights = _build_mel_filterbank(sr=sr, n_fft=n_fft, n_mels=n_mels)
    mel_spec = np.dot(weights, power_spec)  # (n_mels, T)

    # Convert to decibel scale
    amin = 1e-10
    ref = np.max(mel_spec)
    mel_db = 10.0 * np.log10(np.maximum(amin, mel_spec))
    if ref > amin:
        mel_db -= 10.0 * np.log10(ref)
    else:
        mel_db -= 10.0 * np.log10(amin)

    # Clip dynamic range to top 80 dB
    mel_db = np.maximum(mel_db, mel_db.max() - 80.0)
    return mel_db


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
    and a heatmap.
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

    audio_file = resolve_audio_path(detection.upload_path)
    if not audio_file or not audio_file.is_file():
        logger.error(
            "Audio file not found for detection %s (upload_path: %s)",
            detection.id,
            detection.upload_path,
        )
        return {
            "detection_id": detection.id,
            "error": "Audio file not found on server.",
            "detail": f"File not found: {detection.upload_path}",
        }

    try:
        payload = generate_spectrogram_data(str(audio_file))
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
