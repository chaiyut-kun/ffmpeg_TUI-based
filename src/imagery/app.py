from pathlib import Path
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option
from textual_fspicker import FileOpen, Filters

from imagery.converter import ConversionError, Converter, FFmpegConverter
from imagery.domain import (
    TargetFormat,
    derive_target_path,
    is_supported_source,
    target_formats_for_source,
)

ASCII_LOGO = """\
██╗███╗   ███╗ █████╗  ██████╗ ███████╗██████╗ ██╗   ██╗
██║████╗ ████║██╔══██╗██╔════╝ ██╔════╝██╔══██╗╚██╗ ██╔╝
██║██╔████╔██║███████║██║  ███╗█████╗  ██████╔╝ ╚████╔╝ 
██║██║╚██╔╝██║██╔══██║██║   ██║██╔══╝  ██╔══██╗  ╚██╔╝  
██║██║ ╚═╝ ██║██║  ██║╚██████╔╝███████╗██║  ██║   ██║   
╚═╝╚═╝     ╚═╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝   """

TAGLINE = "Convert images between formats. No ffmpeg flags to remember."
SOURCE_PLACEHOLDER = "(Press Space to choose an image)"
SUPPORTED_SOURCE_FORMATS_TIP = (
    "Supported Source formats:\n\n"
    ">> png, jpg/jpeg, webp, bmp, tiff/tif, gif, tga, ppm/pgm/pbm, jp2 <<\n\n"
    "Tip: Press Space anywhere to choose a local image file."
)
FOOTER_TEXT = "Space - Choose Source | Enter - Convert | Esc - Quit"

FFMPEG_INSTALL_INSTRUCTIONS = """\
Error: ffmpeg was not found on your PATH.

Imagery requires ffmpeg to convert images. Install it using one of the commands below:
  - macOS (Homebrew):  brew install ffmpeg
  - Ubuntu / Debian:   sudo apt install ffmpeg
  - Fedora:            sudo dnf install ffmpeg
  - Arch Linux:        sudo pacman -S ffmpeg
  - Windows (winget):  winget install Gyan.FFmpeg

More options: https://ffmpeg.org/download.html"""


class ImageryApp(App[str | None]):
    """Single-screen TUI for converting a local image Source into a Target format."""

    BINDINGS: ClassVar[list[tuple[str, str, str]]] = [
        ("space", "choose_source", "Choose Source"),
        ("enter", "convert", "Convert"),
        ("escape", "quit", "Quit"),
    ]

    CSS = """
    Screen {
        align: center middle;
    }

    #main-container {
        width: 96;
        max-width: 95%;
        height: auto;
        align: center middle;
    }

    #logo {
        width: 100%;
        text-align: center;
        color: $accent;
        margin-bottom: 1;
    }

    #tagline {
        width: 100%;
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    #source-box {
        width: 100%;
        border: round $primary;
        padding: 0 2;
        margin-bottom: 1;
        color: $text-muted;
    }

    #middle-box {
        width: 100%;
        height: auto;
        border: round $surface-lighten-2;
        padding: 1 2;
        margin-bottom: 1;
    }

    #target-list {
        display: none;
        height: auto;
        border: none;
        background: transparent;
    }

    #status-line {
        display: none;
        margin-top: 1;
    }

    #footer {
        width: 100%;
        text-align: center;
        color: $text-muted;
    }
    """

    def __init__(
        self,
        converter: Converter | None = None,
        start_path: Path | None = None,
    ) -> None:
        super().__init__()
        self.converter = converter or FFmpegConverter()
        self.start_path = start_path or Path.cwd()
        self.selected_source: Path | None = None
        self._is_converting: bool = False
        self._ffmpeg_available = self.converter.is_available()

    def compose(self) -> ComposeResult:
        if not self._ffmpeg_available:
            return
        with Vertical(id="main-container"):
            yield Static(ASCII_LOGO, id="logo")
            yield Static(TAGLINE, id="tagline")
            source_box = Static(SOURCE_PLACEHOLDER, id="source-box")
            source_box.border_title = "Source"
            yield source_box
            with Vertical(id="middle-box"):
                yield Static(SUPPORTED_SOURCE_FORMATS_TIP, id="middle-tip")
                yield OptionList(id="target-list")
                yield Static("", id="status-line")
            yield Static(FOOTER_TEXT, id="footer")

    def on_mount(self) -> None:
        if not self._ffmpeg_available:
            self.exit(
                result=FFMPEG_INSTALL_INSTRUCTIONS,
                return_code=1,
                message=FFMPEG_INSTALL_INSTRUCTIONS,
            )

    def action_choose_source(self) -> None:
        """Open textual-fspicker filtered to supported Source image formats."""
        if self._is_converting:
            return
        self.push_screen(
            FileOpen(
                location=self.start_path,
                title="Choose Source Image",
                filters=Filters(("Supported Images", is_supported_source)),
            ),
            callback=self._on_source_selected,
        )

    def _on_source_selected(self, path: Path | None) -> None:
        """Update Source box and filtered Target OptionList when a file is chosen."""
        if path is None:
            return
        self.selected_source = path
        self.query_one("#source-box", Static).update(str(path))
        self.query_one("#middle-tip", Static).display = False

        status_line = self.query_one("#status-line", Static)
        status_line.update("")
        status_line.display = False

        target_list = self.query_one("#target-list", OptionList)
        target_list.clear_options()
        target_list.add_options(
            [Option(fmt.value, id=fmt.name) for fmt in target_formats_for_source(path)]
        )
        if target_list.option_count > 0:
            target_list.highlighted = 0
        target_list.display = True
        target_list.focus()

    def on_option_list_option_selected(
        self,
        event: OptionList.OptionSelected,
    ) -> None:
        """Start an async Conversion when the user confirms a Target format."""
        if (
            self._is_converting
            or self.selected_source is None
            or event.option.id is None
        ):
            return

        target_format = TargetFormat[event.option.id]
        target_path = derive_target_path(self.selected_source, target_format)

        self._is_converting = True
        status_line = self.query_one("#status-line", Static)
        status_line.update(f"Converting to {target_format.value}...")
        status_line.display = True

        self.run_worker(
            self._run_conversion(self.selected_source, target_path, target_format),
            group="conversion",
            exclusive=True,
        )

    async def _run_conversion(
        self,
        source: Path,
        target: Path,
        target_format: TargetFormat,
    ) -> None:
        """Execute Conversion in a worker and update the status line."""
        status_line = self.query_one("#status-line", Static)
        try:
            await self.converter.convert(source, target, target_format)
            status_line.update(f"Saved: {target}")
        except ConversionError as exc:
            status_line.update(f"Error: {exc}")
        finally:
            self._is_converting = False

    def action_convert(self) -> None:
        """No-op when no Source is selected; OptionList handles Enter when focused."""
        return

    async def action_quit(self) -> None:
        """Cancel any active worker and exit Imagery cleanly."""
        self.workers.cancel_all()
        self.exit(return_code=0)
