from pathlib import Path

import pytest

from imagery.domain import (
    TargetFormat,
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
