import sys

from imagery.app import ImageryApp


def main() -> None:
    """Launch the Imagery TUI application."""
    app = ImageryApp()
    app.run()
    sys.exit(app.return_code or 0)
