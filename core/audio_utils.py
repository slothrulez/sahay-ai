"""Shared helpers for audio file storage."""
import os

TEMP_AUDIO_DIR = "temp_audio"
STATIC_DIR = "static"


def ensure_dirs():
    for folder in (TEMP_AUDIO_DIR, STATIC_DIR):
        os.makedirs(folder, exist_ok=True)


def temp_audio_path(filename):
    return os.path.join(TEMP_AUDIO_DIR, filename)


def save_audio_bytes(data, filename):
    """Writes raw audio bytes into temp_audio and returns the file path."""
    ensure_dirs()
    path = temp_audio_path(filename)
    with open(path, "wb") as f:
        f.write(data)
    return path
