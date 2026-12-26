# Changes

## 0.3.0

- The library, CLI and desktop share one Python implementation.
- Text review and file import run without third-party packages. Image processing, Windows OCR and the desktop have optional dependencies.
- Existing TSV dictionaries can be imported explicitly. Review suggestions before applying them.
- The desktop retains two editable readings, preview zoom and local dictionary management.

### Migration checks

Using the same English Windows OCR reader on 15 previously tested software screenshots, the default 3× setting found 148 of 172 target phrases in both the previous desktop build and this Python implementation. The unprocessed images yielded 127 of 172. This counts phrases found anywhere in a screenshot after normalising whitespace. It does not measure form completion or accuracy across all text.

Full-image processing was slower in the Python version on the test machine. The median for a single default enhanced read was 269 ms compared with 132 ms previously. Timings exclude file decoding, application startup and manual review. Results depend on the operating system, language pack and input.

### Known limits

Windows OCR is Windows-specific. Model start-up can dominate RapidOCR processing time. The text and image paths can be used independently. Cross-platform compatibility depends on the interpreter, operating system and installed optional packages.
