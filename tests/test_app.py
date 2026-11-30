from dataclasses import dataclass
from pathlib import Path

from textual.css.query import NoMatches
from textual.pilot import Pilot
from textual.widgets import OptionList, Static
from textual_fspicker import FileOpen
from textual_fspicker.parts import DirectoryNavigation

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
        middle_tip = str(app.query_one("#middle-tip", Static).render())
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
            assert fmt in middle_tip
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


async def test_space_opens_filtered_file_picker_and_escape_cancels(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.jpg").write_bytes(b"jpg")
    (tmp_path / "pic.PNG").write_bytes(b"png")
    (tmp_path / "notes.txt").write_text("ignore me")

    app = ImageryApp(converter=FakeConverter(available=True), start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.press("space")
        await pilot.pause()

        assert isinstance(app.screen, FileOpen)
        nav = app.screen.query_one(DirectoryNavigation)
        visible_names = {entry.location.name for entry in nav.options}
        assert "photo.jpg" in visible_names
        assert "pic.PNG" in visible_names
        assert "notes.txt" not in visible_names

        await pilot.press("escape")
        await pilot.pause()

        assert not isinstance(app.screen, FileOpen)
        assert app.is_running is True
        assert app.selected_source is None
        source_box = str(app.query_one("#source-box", Static).render())
        assert "(Press Space to choose an image)" in source_box


async def _pick_source_file(
    pilot: Pilot[object], app: ImageryApp, filename: str
) -> None:
    """Open FileOpen via Space, highlight filename, and confirm with Enter."""
    await pilot.press("space")
    await pilot.pause()

    assert isinstance(app.screen, FileOpen)
    nav = app.screen.query_one(DirectoryNavigation)
    nav.focus()
    nav.highlighted = next(
        i for i, opt in enumerate(nav.options) if opt.location.name == filename
    )
    await pilot.press("enter", "enter")
    await pilot.pause()


async def test_selecting_source_updates_box_populates_target_list_and_focuses_it(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.jpg").write_bytes(b"jpg")
    (tmp_path / "notes.txt").write_text("ignore me")

    app = ImageryApp(converter=FakeConverter(available=True), start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await _pick_source_file(pilot, app, "photo.jpg")

        assert not isinstance(app.screen, FileOpen)
        assert app.selected_source == tmp_path / "photo.jpg"
        source_box = str(app.query_one("#source-box", Static).render())
        assert str(tmp_path / "photo.jpg") in source_box

        assert app.query_one("#middle-tip", Static).display is False
        target_list = app.query_one("#target-list", OptionList)
        assert target_list.display is True
        assert [str(opt.prompt) for opt in target_list.options] == [
            "PNG",
            "WebP",
            "BMP",
            "TIFF",
            "GIF",
        ]
        assert app.focused is target_list


async def test_space_while_target_list_focused_repicks_source(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.jpg").write_bytes(b"jpg")
    (tmp_path / "sprite.tga").write_bytes(b"tga")

    app = ImageryApp(converter=FakeConverter(available=True), start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await _pick_source_file(pilot, app, "photo.jpg")

        target_list = app.query_one("#target-list", OptionList)
        assert app.focused is target_list

        # Press Space while focused on Target list -> re-opens FileOpen; Esc keeps photo.jpg
        await pilot.press("space")
        await pilot.pause()
        assert isinstance(app.screen, FileOpen)
        await pilot.press("escape")
        await pilot.pause()
        assert app.selected_source == tmp_path / "photo.jpg"

        # Re-open and pick sprite.tga -> all 6 Target formats appear
        await _pick_source_file(pilot, app, "sprite.tga")

        assert app.selected_source == tmp_path / "sprite.tga"
        assert [str(opt.prompt) for opt in target_list.options] == [
            "PNG",
            "JPEG",
            "WebP",
            "BMP",
            "TIFF",
            "GIF",
        ]
        assert app.focused is target_list
