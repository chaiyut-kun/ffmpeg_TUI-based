import shutil
from typing import Protocol


class Converter(Protocol):
    """Interface for the external image conversion backend."""

    def is_available(self) -> bool:
        """Return True if the ffmpeg binary is available on PATH."""
        ...


class FFmpegConverter:
    """Converter adapter backed by the local ffmpeg binary."""

    def is_available(self) -> bool:
        """Return True when ffmpeg is found on PATH."""
        return shutil.which("ffmpeg") is not None
