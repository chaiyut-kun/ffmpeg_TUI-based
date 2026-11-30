import os
import shutil
import tempfile
from pathlib import Path
from typing import Protocol

from ffmpeg.asyncio import FFmpeg
from ffmpeg.errors import FFmpegError

from imagery.domain import TargetFormat, build_ffmpeg_options


class ConversionError(Exception):
    """Domain-level error raised when an image Conversion fails."""


class Converter(Protocol):
    """Interface for the external image conversion backend."""

    def is_available(self) -> bool:
        """Return True if the ffmpeg binary is available on PATH."""
        ...

    async def convert(
        self,
        source: Path,
        target: Path,
        target_format: TargetFormat,
    ) -> None:
        """Convert Source into Target asynchronously, or raise ConversionError."""
        ...


def _summarize_error(message: str) -> str:
    """Extract a concise single-line summary from an error message."""
    for line in reversed(message.splitlines()):
        stripped = line.strip()
        if stripped:
            return stripped
    return "Conversion failed."


class FFmpegConverter:
    """Converter adapter backed by the local ffmpeg binary."""

    def is_available(self) -> bool:
        """Return True when ffmpeg is found on PATH."""
        return shutil.which("ffmpeg") is not None

    async def convert(
        self,
        source: Path,
        target: Path,
        target_format: TargetFormat,
    ) -> None:
        """Convert Source into Target via a staging file for atomic replacement."""
        options = build_ffmpeg_options(target_format)
        with tempfile.NamedTemporaryFile(
            dir=target.parent,
            prefix=f".{target.stem}.",
            suffix=target.suffix,
            delete=False,
        ) as handle:
            staging_path = Path(handle.name)

        replaced = False
        try:
            command = (
                FFmpeg()
                .option("y")
                .input(source)
                .output(staging_path, options=options or None)
            )
            await command.execute()
            os.replace(staging_path, target)
            replaced = True
        except FFmpegError as exc:
            raise ConversionError(_summarize_error(exc.message)) from exc
        except OSError as exc:
            raise ConversionError(_summarize_error(str(exc))) from exc
        finally:
            if not replaced:
                staging_path.unlink(missing_ok=True)
