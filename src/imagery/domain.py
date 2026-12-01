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

TARGET_FORMAT_EXTENSIONS: dict[TargetFormat, str] = {
    TargetFormat.PNG: ".png",
    TargetFormat.JPEG: ".jpg",
    TargetFormat.WEBP: ".webp",
    TargetFormat.BMP: ".bmp",
    TargetFormat.TIFF: ".tiff",
    TargetFormat.GIF: ".gif",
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


def derive_target_path(source: Path, target_format: TargetFormat) -> Path:
    """Derive the Target path in the Source directory with the canonical extension."""
    return source.with_suffix(TARGET_FORMAT_EXTENSIONS[target_format])


def build_ffmpeg_options(target_format: TargetFormat) -> dict[str, int | str]:
    """Return hardcoded ffmpeg encoding options for a Target format."""
    if target_format is TargetFormat.JPEG:
        return {"q:v": 2}
    if target_format is TargetFormat.WEBP:
        return {"quality": 90}
    return {}
