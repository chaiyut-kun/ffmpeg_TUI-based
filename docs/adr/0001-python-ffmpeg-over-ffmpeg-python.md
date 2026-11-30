---
status: accepted
---

# Use `python-ffmpeg` Instead of `ffmpeg-python`

We need a Python library to invoke `ffmpeg` from a Textual TUI. We chose `python-ffmpeg` over the more widely known `ffmpeg-python` because `ffmpeg-python` has been unmaintained since July 2019, whereas `python-ffmpeg` is actively maintained and provides a native `asyncio` API that integrates cleanly with Textual without blocking the UI.

## Considered Options

- **`ffmpeg-python`**: Widely known, but unmaintained since July 2019 and synchronous by default.
- **Raw `subprocess`**: Zero extra dependencies, but requires manually wiring async process management and flag construction.
- **`PyAV`**: Avoids spawning a subprocess, which primarily benefits high-volume batch workloads, at the cost of native wheel complexity; unnecessary for single-image conversion in v1.

## Consequences

- Users must still have the `ffmpeg` binary installed on their `PATH` (checked on app startup).
- Keeping `ffmpeg` invocation behind a small internal boundary makes it straightforward to swap backends later if needed.
