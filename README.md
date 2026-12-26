# Adaptive OCR Corrector Lite 0.3.0

[中文说明](README.zh-CN.md) · [Changes](CHANGELOG.md) · [Licence](LICENSE)

Prepare a screenshot for your existing OCR engine, or review text it has already returned. The Python library, command line and desktop app use the same image and text routines. Text review works offline with the Python standard library alone.

## Try it on a word

From a local checkout, use Python 3.9 or later. A maintained Python release is recommended. Run these commands in a virtual environment.

```sh
python -m pip install .
python -m adaptive_ocr_lite --help
```

```python
from adaptive_ocr_lite import Words, apply

text = "Review the docurnent for AX-010."
terms = Words()
suggestions = terms.find(text)
for item in suggestions:
    print(item.source, item.target)
if suggestions and suggestions[0].source == "docurnent":
    print(apply(text, [suggestions[0]]))
```

The suggested correction is `document`. The original text stays unchanged until you apply a selection. Inspect identifiers, signs, decimal points and units against the original. Protection for code and numeric strings is best effort.

## Choose an installation

| Use | From the source directory | Requirements |
|---|---|---|
| Text review and import | `python -m pip install .` | Python 3.9+ |
| Image preparation | `python -m pip install ".[image]"` | Pillow and NumPy |
| Desktop | `python -m pip install ".[desktop]"` | Python with Tk 8.6 and a graphical session |
| Desktop with Windows OCR | `python -m pip install ".[desktop,windows]"` | Windows, WinRT bindings and an installed OCR language pack |

For a local wheel, replace the dot with the wheel path. For example, run `python -m pip install "./adaptive_ocr_lite-0.3.0-py3-none-any.whl[image]"`. Installing extras may require package downloads. The app does not download OCR models.

On Linux or macOS, use the library or CLI without a desktop. Image clipboard support varies by platform. Copying an enhanced bitmap directly to the clipboard is Windows-specific. Export PNGs for a portable workflow. The Windows OCR adapter depends on [Microsoft’s desktop package identity requirements](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr). Test it in your target deployment. A portable Windows preview is not a supported enterprise deployment.

## Use the command line

```sh
adaptive-ocr-lite prepare input.png prepared.png --mode standard
adaptive-ocr-lite review result.json
adaptive-ocr-lite remember docurnent document --dictionary terms.tsv
adaptive-ocr-lite review input.txt --dictionary terms.tsv
adaptive-ocr-lite forget docurnent --dictionary terms.tsv
adaptive-ocr-lite languages
adaptive-ocr-lite read input.png --engine windows --language en-US --compare
adaptive-ocr-lite gui
```

`review` accepts UTF-8 TXT, common PaddleOCR, RapidOCR and Umi-OCR JSON layouts, and Tesseract word-level TSV. It also reads UTF-8 stdin. It returns the text and suggestions as JSON. Use `--apply` only if you intend to accept every returned suggestion. Use `-o` for a new output file. Imports omit coordinates and confidence scores.

## Use your own reader

```python
from adaptive_ocr_lite import enhance, save_png

# Supply the returned RGB Pillow image to your existing engine.
prepared = enhance("input.png", mode="standard")
save_png(prepared, "prepared.png")
```

Compare the original with the enhanced reading before choosing one. Available modes are original, large (2×), standard (3×), sharp (4×) and light (4×). The two 4× modes use different sharpening strengths. Enlarging text can introduce errors.

For local RapidOCR 3.x, select a trusted Python environment under Setup or pass `--engine rapidocr --python /absolute/path/to/python` to `read`. The adapter expects exactly one ONNX model per det, cls and rec in the package's models folder. For a separate package directory, use `--module` with the absolute path to rapidocr/__init__.py. The selected interpreter receives the image over standard input. Third-party code is not sandboxed. Never select an untrusted interpreter or package.

## Personal terms and limits

Call `Words("terms.tsv")` to load personal entries. Use `add`, `forget` and `save` to persist explicit edits. A two-column UTF-8 TSV has one observed term and one replacement per line, separated by a tab. Matching is case sensitive. The app keeps desktop preferences and the personal dictionary in plain text in your local configuration directory. Do not store secrets there. Import a previous dictionary explicitly. No clipboard content or OCR result is included in the distribution.

The input limits are 16 megapixels and 64 MB per image file, 4 MB per text import, 1,000 personal pairs, 48 UTF-16 units per term and 200 suggestions per pass. Check a cleaner source when low resolution or compression has erased detail.

## Verification and licence

Run `python -m unittest discover -s tests -v`. Optional checks can skip when their prerequisites are missing. The manual verification workflow runs tests only. It does not publish packages.

The project's own code and documentation use [MIT + NO CLAUDE 1.0](LICENSE) (`LicenseRef-MITNC-1.0`). This is a source-available licence with an exclusion and downstream conditions. Review the terms before use or redistribution. Third-party packages and models retain their own licences. AI tools assisted with implementation, testing and documentation.
