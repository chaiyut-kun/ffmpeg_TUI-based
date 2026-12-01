import asyncio
from dataclasses import dataclass, field
from pathlib import Path

from textual.css.query import NoMatches
from textual.pilot import Pilot
from textual.widgets import OptionList, Static
from textual_fspicker import FileOpen
from textual_fspicker.parts import DirectoryNavigation

from imagery.app import ImageryApp
from imagery.converter import ConversionError
from imagery.domain import TargetFormat


@dataclass
class FakeConverter:
    """In-memory Converter adapter for testing ImageryApp without ffmpeg."""

    available: bool = True
    calls: list[tuple[Path, Path, TargetFormat]] = field(default_factory=list)
    gate: asyncio.Event | None = None
    error: str | None = None

    def is_available(self) -> bool:
        return self.available

    async def convert(
        self,
        source: Path,
        target: Path,
        target_format: TargetFormat,
    ) -> None:
        self.calls.append((source, target, target_format))
        if self.gate is not None:
            await self.gate.wait()
        if self.error is not None:
            raise ConversionError(self.error)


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


async def test_converting_shows_progress_blocks_overlap_and_reports_saved_path(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.png").write_bytes(b"png")
    gate = asyncio.Event()
    converter = FakeConverter(available=True, gate=gate)
    app = ImageryApp(converter=converter, start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await _pick_source_file(pilot, app, "photo.png")

        # First Target option for .png is JPEG
        await pilot.press("enter")
        await pilot.pause()

        status_line = app.query_one("#status-line", Static)
        assert status_line.display is True
        assert "Converting to JPEG..." in str(status_line.render())
        assert len(converter.calls) == 1

        # Busy guards: extra Enter and Space are ignored while Conversion runs
        await pilot.press("enter")
        await pilot.press("space")
        await pilot.pause()
        assert len(converter.calls) == 1
        assert not isinstance(app.screen, FileOpen)

        gate.set()
        await pilot.pause()

        expected_target = tmp_path / "photo.jpg"
        assert converter.calls == [
            (tmp_path / "photo.png", expected_target, TargetFormat.JPEG)
        ]
        assert f"Saved: {expected_target}" in str(status_line.render())


async def test_conversion_failure_displays_error_and_allows_followup(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.png").write_bytes(b"png")
    (tmp_path / "other.tga").write_bytes(b"tga")
    converter = FakeConverter(available=True, error="invalid image data")
    app = ImageryApp(converter=converter, start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await _pick_source_file(pilot, app, "photo.png")
        await pilot.press("enter")
        await pilot.pause()

        status_line = app.query_one("#status-line", Static)
        assert status_line.display is True
        assert "Error: invalid image data" in str(status_line.render())

        # Follow-up Conversion on another Target format works immediately
        converter.error = None
        await pilot.press("down", "enter")
        await pilot.pause()

        expected_webp = tmp_path / "photo.webp"
        assert converter.calls[-1] == (
            tmp_path / "photo.png",
            expected_webp,
            TargetFormat.WEBP,
        )
        assert f"Saved: {expected_webp}" in str(status_line.render())

        # Choosing a new Source clears and hides #status-line
        await _pick_source_file(pilot, app, "other.tga")
        assert status_line.display is False
        assert str(status_line.render()) == ""


async def test_escape_while_converting_cancels_worker_and_quits_cleanly(
    tmp_path: Path,
) -> None:
    (tmp_path / "photo.png").write_bytes(b"png")
    gate = asyncio.Event()
    converter = FakeConverter(available=True, gate=gate)
    app = ImageryApp(converter=converter, start_path=tmp_path)

    async with app.run_test(size=(120, 40)) as pilot:
        await _pick_source_file(pilot, app, "photo.png")
        await pilot.press("enter")
        await pilot.pause()

        assert len(converter.calls) == 1
        await pilot.press("escape")

        assert app.is_running is False
        assert app.return_code == 0
