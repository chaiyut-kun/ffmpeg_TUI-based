from pathlib import Path

import pytest

from imagery.domain import (
    TargetFormat,
    build_ffmpeg_options,
    derive_target_path,
    is_supported_source,
    normalize_source_format,
    target_formats_for_source,
)


def test_is_supported_source_accepts_image_extensions() -> None:
    for filename in (
        "photo.png",
        "PHOTO.PNG",
        "pic.jpg",
        "pic.jpeg",
        "PIC.JPG",
        "anim.webp",
        "bitmap.bmp",
        "scan.tif",
        "scan.tiff",
        "loop.gif",
        "sprite.tga",
        "raw.ppm",
        "gray.pgm",
        "mono.pbm",
        "arch.jp2",
    ):
        assert is_supported_source(Path(filename)) is True


def test_is_supported_source_rejects_non_image_extensions() -> None:
    assert is_supported_source(Path("photo.txt")) is False
    assert is_supported_source(Path("test.mp4")) is False
    assert is_supported_source(Path("README")) is False


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("photo.png", TargetFormat.PNG),
        ("PHOTO.PNG", TargetFormat.PNG),
        ("pic.jpg", TargetFormat.JPEG),
        ("pic.jpeg", TargetFormat.JPEG),
        ("PIC.JPG", TargetFormat.JPEG),
        ("anim.webp", TargetFormat.WEBP),
        ("bitmap.bmp", TargetFormat.BMP),
        ("scan.tif", TargetFormat.TIFF),
        ("scan.tiff", TargetFormat.TIFF),
        ("SCAN.TIFF", TargetFormat.TIFF),
        ("loop.gif", TargetFormat.GIF),
        ("sprite.tga", None),
        ("raw.ppm", None),
        ("gray.pgm", None),
        ("mono.pbm", None),
        ("arch.jp2", None),
    ],
)
def test_normalize_source_format(filename: str, expected: TargetFormat | None) -> None:
    assert normalize_source_format(Path(filename)) is expected


def test_target_formats_for_source_excludes_source_format() -> None:
    assert target_formats_for_source(Path("photo.png")) == [
        TargetFormat.JPEG,
        TargetFormat.WEBP,
        TargetFormat.BMP,
        TargetFormat.TIFF,
        TargetFormat.GIF,
    ]
    assert target_formats_for_source(Path("me.gif")) == [
        TargetFormat.PNG,
        TargetFormat.JPEG,
        TargetFormat.WEBP,
        TargetFormat.BMP,
        TargetFormat.TIFF,
    ]


@pytest.mark.parametrize("filename", ["pic.jpg", "pic.jpeg", "PIC.JPG"])
def test_target_formats_for_source_handles_jpeg_aliases_case_insensitively(
    filename: str,
) -> None:
    assert target_formats_for_source(Path(filename)) == [
        TargetFormat.PNG,
        TargetFormat.WEBP,
        TargetFormat.BMP,
        TargetFormat.TIFF,
        TargetFormat.GIF,
    ]


@pytest.mark.parametrize("filename", ["scan.tif", "scan.tiff", "SCAN.TIF"])
def test_target_formats_for_source_handles_tiff_aliases_case_insensitively(
    filename: str,
) -> None:
    assert target_formats_for_source(Path(filename)) == [
        TargetFormat.PNG,
        TargetFormat.JPEG,
        TargetFormat.WEBP,
        TargetFormat.BMP,
        TargetFormat.GIF,
    ]


@pytest.mark.parametrize(
    "filename",
    ["sprite.tga", "raw.ppm", "gray.pgm", "mono.pbm", "arch.jp2"],
)
def test_target_formats_for_source_keeps_all_targets_for_non_target_sources(
    filename: str,
) -> None:
    assert target_formats_for_source(Path(filename)) == [
        TargetFormat.PNG,
        TargetFormat.JPEG,
        TargetFormat.WEBP,
        TargetFormat.BMP,
        TargetFormat.TIFF,
        TargetFormat.GIF,
    ]


@pytest.mark.parametrize(
    ("target_format", "expected_suffix"),
    [
        (TargetFormat.PNG, ".png"),
        (TargetFormat.JPEG, ".jpg"),
        (TargetFormat.WEBP, ".webp"),
        (TargetFormat.BMP, ".bmp"),
        (TargetFormat.TIFF, ".tiff"),
        (TargetFormat.GIF, ".gif"),
    ],
)
def test_derive_target_path_applies_canonical_extension(
    target_format: TargetFormat,
    expected_suffix: str,
) -> None:
    source = Path("/photos/trip/image.tga")
    assert derive_target_path(source, target_format) == Path(
        f"/photos/trip/image{expected_suffix}"
    )


def test_derive_target_path_preserves_multi_dot_stem_and_normalizes_uppercase() -> None:
    assert derive_target_path(
        Path("/photos/archive.2026.final.png"), TargetFormat.JPEG
    ) == Path("/photos/archive.2026.final.jpg")
    assert derive_target_path(Path("PHOTO.JPEG"), TargetFormat.WEBP) == Path(
        "PHOTO.webp"
    )


@pytest.mark.parametrize(
    ("target_format", "expected_options"),
    [
        (TargetFormat.PNG, {}),
        (TargetFormat.JPEG, {"q:v": 2}),
        (TargetFormat.WEBP, {"quality": 90}),
        (TargetFormat.BMP, {}),
        (TargetFormat.TIFF, {}),
        (TargetFormat.GIF, {}),
    ],
)
def test_build_ffmpeg_options_returns_encoding_defaults(
    target_format: TargetFormat,
    expected_options: dict[str, int | str],
) -> None:
    assert build_ffmpeg_options(target_format) == expected_options
