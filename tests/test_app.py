from dataclasses import dataclass

from textual.css.query import NoMatches
from textual.widgets import Static

from imagery.app import ImageryApp


@dataclass
class FakeConverter:
    """In-memory Converter adapter for testing ImageryApp without ffmpeg."""

    available: bool = True

    def is_available(self) -> bool:
        return self.available


async def test_startup_exits_with_install_instructions_when_ffmpeg_missing() -> None:
    app = ImageryApp(converter=FakeConverter(available=False))

    async with app.run_test() as pilot:
        await pilot.pause()

    assert app.return_code == 1
    assert app.return_value is not None
    assert "ffmpeg" in app.return_value.lower()
    assert "brew install ffmpeg" in app.return_value
    assert "apt install ffmpeg" in app.return_value

    try:
        app.query_one("#source-box")
    except NoMatches:
        pass
    else:
        raise AssertionError(
            "Main screen #source-box should not mount when ffmpeg is missing"
        )


async def test_startup_renders_main_screen_when_ffmpeg_available() -> None:
    app = ImageryApp(converter=FakeConverter(available=True))

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()

        logo = str(app.query_one("#logo", Static).render())
        tagline = str(app.query_one("#tagline", Static).render())
        source_box = str(app.query_one("#source-box", Static).render())
        middle_box = str(app.query_one("#middle-box", Static).render())
        footer = str(app.query_one("#footer", Static).render())

        assert len(logo.strip().splitlines()) >= 4
        assert "Convert images between formats. No ffmpeg flags to remember." in tagline
        assert "(Press Space to choose an image)" in source_box
        for fmt in (
            "png",
            "jpg",
            "jpeg",
            "webp",
            "bmp",
            "tiff",
            "tif",
            "gif",
            "tga",
            "ppm",
            "pgm",
            "pbm",
            "jp2",
        ):
            assert fmt in middle_box
        assert "Space - Choose Source | Enter - Convert | Esc - Quit" in footer


async def test_enter_does_nothing_when_no_source_selected() -> None:
    app = ImageryApp(converter=FakeConverter(available=True))

    async with app.run_test() as pilot:
        await pilot.press("enter")

        assert app.is_running is True
        assert app.return_code is None
        source_box = str(app.query_one("#source-box", Static).render())
        assert "(Press Space to choose an image)" in source_box


async def test_escape_quits_imagery() -> None:
    app = ImageryApp(converter=FakeConverter(available=True))

    async with app.run_test() as pilot:
        await pilot.press("escape")

        assert app.is_running is False
        assert app.return_code == 0
