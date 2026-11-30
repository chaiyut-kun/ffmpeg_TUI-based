from enum import StrEnum
from pathlib import Path

SUPPORTED_SOURCE_EXTENSIONS: frozenset[str] = frozenset(
    [
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".bmp",
        ".tiff",
        ".tif",
        ".gif",
        ".tga",
        ".ppm",
        ".pgm",
        ".pbm",
        ".jp2",
    ]
)


class TargetFormat(StrEnum):
    """Supported Target formats shown in the UI."""

    PNG = "PNG"
    JPEG = "JPEG"
    WEBP = "WebP"
    BMP = "BMP"
    TIFF = "TIFF"
    GIF = "GIF"


SOURCE_EXTENSION_TO_TARGET: dict[str, TargetFormat] = {
    ".png": TargetFormat.PNG,
    ".jpg": TargetFormat.JPEG,
    ".jpeg": TargetFormat.JPEG,
    ".webp": TargetFormat.WEBP,
    ".bmp": TargetFormat.BMP,
    ".tiff": TargetFormat.TIFF,
    ".tif": TargetFormat.TIFF,
    ".gif": TargetFormat.GIF,
}


def is_supported_source(path: Path) -> bool:
    """Return True if path has a supported Source image extension (case-insensitive)."""
    return path.suffix.lower() in SUPPORTED_SOURCE_EXTENSIONS


def normalize_source_format(path: Path) -> TargetFormat | None:
    """Map a Source path to its corresponding TargetFormat, or None if non-Target."""
    return SOURCE_EXTENSION_TO_TARGET.get(path.suffix.lower())


def target_formats_for_source(path: Path) -> list[TargetFormat]:
    """Return selectable Target formats excluding the Source's own format."""
    source_format = normalize_source_format(path)
    return [fmt for fmt in TargetFormat if fmt != source_format]
