# Imagery

A terminal UI that lets a user convert an image from one format to another without writing ffmpeg flags.

## Language

**Source**:
The image file the user picks as input to a **Conversion**.
_Avoid_: Input, original

**Target**:
The image file a **Conversion** produces, defined by its format and destination path.
_Avoid_: Output, result

**Conversion**:
One transformation of a single **Source** into a single **Target**.
_Avoid_: Job, task, export
