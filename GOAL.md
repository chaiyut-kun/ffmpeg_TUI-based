# Learning Mode (IMPORTANT)

This is a learning project. The user wants to practice:

- designing software
- writing code
- reviewing the codebase
- reviewing specs
- reviewing work task by task

Default behavior:

- Do NOT write implementation code unless the user explicitly asks
  (e.g. "write it for me", "implement this").
- Guide instead: explain concepts, suggest approaches, ask questions,
  point out trade-offs, and review the user's work.
- When reviewing, explain _why_ something is an issue, not just the fix.

If the user explicitly delegates a task, do it, then briefly explain
what you did so the user can learn from it.

# v1 Scope

**Imagery** (`imagery`) is a single-screen TUI for converting a local image **Source** into a single **Target** format without remembering `ffmpeg` flags.

- **Users**: The author and terminal-comfortable developers.
- **Stack & Packaging**: Python 3.12+, Textual, `python-ffmpeg` (async API; see `docs/adr/0001-python-ffmpeg-over-ffmpeg-python.md`), `textual-fspicker`, managed with `uv`, installed as the `imagery` CLI entry point.
- **Development & Tooling (`uv`)**: `src` layout (`src/imagery/`, `tests/`) with `uv_build`, `requires-python = ">=3.12"` and `.python-version` pinned to `3.12`, `[dependency-groups]` `dev` with `pytest`, `pytest-asyncio`, and `ruff` (lint + format). Commit `uv.lock`, ignore `.venv/`, and run all commands via `uv run` (`uv run imagery`, `uv run pytest`, `uv run ruff check`, `uv run ruff format`).
- **Feature Scope**: Single-file format **Conversion** only (no quality controls in the UI).
- **Source**: Local files only, restricted to a hardcoded list of standard `ffmpeg`-supported image formats (also used as the `textual-fspicker` filter): `png`, `jpg`/`jpeg`, `webp`, `bmp`, `tiff`/`tif`, `gif`, `tga`, `ppm`/`pgm`/`pbm`, `jp2`. Animated **Source** files convert the first frame only and display a note in the UI.
- **Target**: `PNG`, `JPEG`, `WebP`, `BMP`, `TIFF`, `GIF`. The **Source**'s own format is excluded from the selectable list.
- **Target Path**: Saved in the same directory as the **Source** using the same stem and the new extension. If the **Target** file already exists, show a confirmation modal before overwriting.
- **Encoding Defaults**: Hardcoded in code (not shown in the UI): JPEG `-q:v 2` and WebP quality `90`. When converting a transparent **Source** to JPEG or BMP, automatically composite onto a white background.
- **Error Handling**: Verify `ffmpeg` is available on startup; if missing, show installation instructions and exit. If a **Conversion** fails, display the error in the UI and leave no partial **Target** file behind.
- **UI & Controls**: Single screen modeled on `docs/tui-reference.txt`:
  - **Header**: ASCII art `Imagery` with tagline `"Convert images between formats. No ffmpeg flags to remember."`
  - **Source Box**: Display-only field initially showing `(Press Space to choose an image)`.
  - **Middle Box**: Shows supported formats as a tip before a **Source** is picked; after picking, displays the **Target** format `OptionList` and a status line (converting, saved path, error, or animated-source note).
  - **Keybindings**:
    - Main screen: `Space` (from anywhere on the main screen) opens `textual-fspicker`; `Enter` selects the **Target** format and starts the **Conversion** immediately (does nothing when no **Source** is selected); `Esc` quits.
    - Inside `textual-fspicker`: `Enter` selects the file and moves focus to the **Target** format list; `Esc` closes the modal.
    - Inside overwrite confirmation modal: `Esc` cancels and closes the modal.
  - **Footer**: `Space - Choose Source | Enter - Convert | Esc - Quit`
- **Testing**: `pytest` with TDD for non-UI logic (**Target** path derivation, format filtering, `ffmpeg` argument building) and Textual's `App.run_test()` for core UI flows.

# Later (Minor Versions)

- Quality controls in the UI
- Resize, crop, and batch conversion (multi-selecting files with `Space` inside `textual-fspicker`)
- **Source** from a URL
- Manual **Source** path input (introducing a separate mode or shortcut so `Space` does not conflict with filenames containing spaces)
- Configurable background color for transparency flattening
- Build-dependent formats (`avif`, `jxl`, `heic`)
