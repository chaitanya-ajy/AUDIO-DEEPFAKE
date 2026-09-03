import shutil
import subprocess
import numpy as np

SAMPLE_RATE = 16000
TARGET_LENGTH = 64600

# Formats that librosa+soundfile can handle natively without FFmpeg
NATIVE_AUDIO_EXTENSIONS = {".wav", ".flac", ".aiff", ".aif"}


def _load_via_ffmpeg(file_path, sr=SAMPLE_RATE):
    """Decode any audio/video format to raw float32 PCM via FFmpeg."""
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    if not ffmpeg:
        raise ValueError("FFmpeg is not installed on this server.")
    try:
        decoded = subprocess.run(
            [
                ffmpeg,
                "-v", "error",
                "-i", str(file_path),
                "-f", "f32le",
                "-ac", "1",
                "-ar", str(sr),
                "pipe:1",
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"Audio could not be decoded: {detail or 'unknown format'}")

    waveform = np.frombuffer(decoded.stdout, dtype=np.float32).copy()
    if waveform.size == 0:
        raise ValueError("Audio file appears to be empty or unreadable.")
    return waveform


def load_audio(file_path, sr=SAMPLE_RATE):
    """Load audio as a mono float32 waveform at the target sample rate.
    
    Always uses FFmpeg for robustness across all formats including
    browser-recorded WebM/Opus, MP4, MOV, etc.
    """
    file_path = str(file_path)
    waveform = _load_via_ffmpeg(file_path, sr=sr)
    return waveform, sr


def extract_features(file_path):
    """Load and return a padded mono float32 waveform for the Wav2Vec2 model.

    The Wav2Vec2-anti-deepfake model handles its own internal feature
    extraction (7x Conv1d stack + projection). We just need a 16 kHz mono
    PCM waveform. To keep predictions deterministic across audio of
    varying length, we pad/trim to a fixed window of TARGET_LENGTH samples
    before inference.

    Returns:
        waveform: 1-D np.ndarray of length TARGET_LENGTH, float32
        meta: dict with duration_seconds and sample_rate
    """
    waveform, sr = load_audio(file_path)
    duration = float(len(waveform) / sr)

    # Deterministic first-window crop / wrap-pad to TARGET_LENGTH
    if len(waveform) >= TARGET_LENGTH:
        waveform = waveform[:TARGET_LENGTH]
    else:
        # Repeat-pad (wrap) to fill up to TARGET_LENGTH
        repeats = (TARGET_LENGTH // len(waveform)) + 1
        waveform = np.tile(waveform, repeats)[:TARGET_LENGTH]

    waveform = waveform.astype(np.float32)
    return waveform, {
        "duration_seconds": round(duration, 2),
        "sample_rate": sr,
    }
