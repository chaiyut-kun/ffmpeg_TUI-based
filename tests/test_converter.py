import pytest

from imagery.converter import FFmpegConverter


def test_ffmpeg_converter_is_available_false_when_not_on_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PATH", "")

    assert FFmpegConverter().is_available() is False


def test_ffmpeg_converter_is_available_true_when_installed() -> None:
    assert FFmpegConverter().is_available() is True
