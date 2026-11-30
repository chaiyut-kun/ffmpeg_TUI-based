from pathlib import Path

import pytest
from ffmpeg.asyncio import FFmpeg

from imagery.converter import ConversionError, FFmpegConverter
from imagery.domain import TargetFormat


async def _create_sample_png(path: Path) -> None:
    """Create a real 16x16 PNG image using ffmpeg for integration testing."""
    await (
        FFmpeg()
        .option("y")
        .input("color=c=red:s=16x16:d=1", f="lavfi")
        .output(path, {"frames:v": 1})
        .execute()
    )


def _has_expected_signature(data: bytes, target_format: TargetFormat) -> bool:
    if target_format is TargetFormat.JPEG:
        return data.startswith(b"\xff\xd8\xff")
    if target_format is TargetFormat.WEBP:
        return data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    if target_format is TargetFormat.BMP:
        return data.startswith(b"BM")
    if target_format is TargetFormat.TIFF:
        return data.startswith((b"II*\x00", b"MM\x00*"))
    if target_format is TargetFormat.GIF:
        return data.startswith(b"GIF8")
    if target_format is TargetFormat.PNG:
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    return False


def test_ffmpeg_converter_is_available_false_when_not_on_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PATH", "")

    assert FFmpegConverter().is_available() is False


def test_ffmpeg_converter_is_available_true_when_installed() -> None:
    assert FFmpegConverter().is_available() is True


@pytest.mark.parametrize(
    ("target_format", "extension"),
    [
        (TargetFormat.JPEG, ".jpg"),
        (TargetFormat.WEBP, ".webp"),
        (TargetFormat.BMP, ".bmp"),
        (TargetFormat.TIFF, ".tiff"),
        (TargetFormat.GIF, ".gif"),
    ],
)
async def test_ffmpeg_converter_converts_real_png_and_leaves_no_staging_files(
    tmp_path: Path,
    target_format: TargetFormat,
    extension: str,
) -> None:
    source = tmp_path / "sample.png"
    target = tmp_path / f"sample{extension}"
    await _create_sample_png(source)

    await FFmpegConverter().convert(source, target, target_format)

    assert target.exists()
    data = target.read_bytes()
    assert len(data) > 0
    assert _has_expected_signature(data, target_format)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(
        [source.name, target.name]
    )


async def test_ffmpeg_converter_converts_real_bmp_to_png_and_leaves_no_staging_files(
    tmp_path: Path,
) -> None:
    png_seed = tmp_path / "seed.png"
    bmp_source = tmp_path / "source.bmp"
    png_target = tmp_path / "source.png"
    await _create_sample_png(png_seed)
    await FFmpegConverter().convert(png_seed, bmp_source, TargetFormat.BMP)
    png_seed.unlink()

    await FFmpegConverter().convert(bmp_source, png_target, TargetFormat.PNG)

    assert png_target.exists()
    data = png_target.read_bytes()
    assert len(data) > 0
    assert _has_expected_signature(data, TargetFormat.PNG)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(
        [bmp_source.name, png_target.name]
    )


async def test_ffmpeg_converter_corrupt_source_raises_and_leaves_no_partial_files(
    tmp_path: Path,
) -> None:
    source = tmp_path / "corrupt.png"
    target = tmp_path / "corrupt.jpg"
    source.write_bytes(b"not-a-valid-image")

    with pytest.raises(ConversionError) as exc_info:
        await FFmpegConverter().convert(source, target, TargetFormat.JPEG)

    message = str(exc_info.value)
    assert message.strip() != ""
    assert "\n" not in message
    assert not target.exists()
    assert [p.name for p in tmp_path.iterdir()] == ["corrupt.png"]
