# Adaptive OCR Corrector Lite

**Enlarge small text in a screenshot and compare the readings before and after.** Lite can run the comparison with Windows OCR or RapidOCR, or save a PNG for another engine. You can also paste text and review it with a personal dictionary.

**1.0.0** · Stable · Maintenance only · Desktop requires Python 3.9+ and Tk · [简体中文](README.zh-CN.md)

**Install the desktop app** · [Windows](#windows) · [macOS](#macos) · [Linux](#linux) · [Python wheel][wheel] · [Source tar.gz][source] · [SHA-256][hashes] · [All files][release]

[Try the example](#try-the-example) · [Python & CLI](#python-library--cli) · [Changelog](CHANGELOG.md) · [Licence](LICENSE)

> Start with Lite for screenshots and short text. For batches, project dictionaries or a Windows installer that includes Python, choose the [full edition](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector). [Compare editions](#choose-an-edition)

## Benchmark results

The charts show **Lite 0.3.0**. [Version 1.0.0](CHANGELOG.md#100) defaults to Auto. We tested 15 screenshots at their original size and at 75% of the original width and height. The hit rate is the number of selected words and phrases found in the output divided by 172, the total number of targets.

![OCR alone versus the best Lite mode, 172 targets per row. At full size, Windows OCR rose from 73.84% to 86.05%, RapidOCR from 93.02% to 95.35%, PaddleOCR from 95.35% to 96.51% and Tesseract.js from 43.60% to 81.40%. At 75% size, the same readers went from 18.02% to 68.60%, 91.86% to 93.60%, 90.12% to 92.44% and 17.44% to 74.42%.](docs/results/comparison-en.svg)

*Note:* The chart compares each engine alone (blue) against its best single Lite mode on this 172-phrase benchmark (green). **Auto** mode picks one preset per image based on target engine and dimensions (`4× Light sharpen` for Tesseract.js, `3× Standard` for other targets, stepping down automatically for large images and capping PaddleOCR at a 4,000 px long edge), so individual results vary by screenshot. Always double-check identifiers, symbols, and numbers against the original image.

- **Windows OCR (75% size):** `18.02% → 68.60%` (+50.58 percentage points; 31 → 118 / 172 matches with **3× Standard**).
- **Tesseract.js (75% size):** `17.44% → 74.42%` (+56.98 percentage points; 30 → 128 / 172 matches with **4× Light sharpen**).
- **RapidOCR & PaddleOCR:** Strong at 100% original size (160 and 164 / 172 unenhanced); on 75% captures, **4× Sharpen** (RapidOCR, 161) and **2× Large** (PaddleOCR, 159) recovered missed phrases.

<details>
<summary>Full 4-mode comparison & per-application breakdown (15 screenshots, 172 targets)</summary>

**100%** is the original manual screenshot; **75%** scales width and height to three quarters via Lanczos resampling.

![Whole-image phrase hit rates for four OCR engines at 100% and 75% input size, with no enhancement, 2× Large, 3× Standard, 4× Light sharpen and 4× Sharpen. Each cell covers 172 targets. Green marks each row’s highest rate. The last column shows its gain over the unenhanced input in percentage points.](docs/results/sizes-en.svg)

![Matches out of 172 before and after 3× Standard. At 100%, Windows OCR 127 to 148, RapidOCR 160 to 164, PaddleOCR 164 to 166, Tesseract.js 75 to 139. At 75%, the same readers scored 31 to 118, 158 to 160, 155 to 158 and 30 to 120.](docs/results/readers-en.svg)

Each cell shows **unenhanced → Lite 3× Standard** phrase matches (out of Targets). Enlarging text can occasionally introduce regressions (for example, `MIDI Devices` becoming `MIDl Devices` on Audacity, while `Username` recovered from `Serna m e` on pgAdmin).

| Application and source pages | Input size | Targets | Windows OCR | RapidOCR | PaddleOCR | Tesseract.js |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Audacity · [Quality](https://manual.audacityteam.org/man/quality_preferences.html), [Interface](https://manual.audacityteam.org/man/interface_preferences.html), [Import/Export](https://manual.audacityteam.org/man/import_export_preferences.html) | 100% | 35 | 31 → 32 | 33 → 33 | 35 → 35 | 11 → 27 |
| Audacity | 75% | 35 | 1 → 28 | 32 → 33 | 30 → 32 | 3 → 30 |
| pgAdmin · [Users](https://www.pgadmin.org/docs/pgadmin4/9.19/user_management.html), [Preferences](https://www.pgadmin.org/docs/pgadmin4/9.19/preferences.html), [Backup](https://www.pgadmin.org/docs/pgadmin4/9.19/backup_dialog.html) | 100% | 46 | 39 → 44 | 41 → 41 | 41 → 41 | 25 → 40 |
| pgAdmin | 75% | 46 | 25 → 43 | 41 → 41 | 41 → 41 | 18 → 38 |
| [Git graphical interfaces](https://git-scm.com/book/en/v2/Appendix-A:-Git-in-Other-Environments-Graphical-Interfaces) | 100% | 40 | 14 → 24 | 38 → 39 | 38 → 39 | 11 → 28 |
| Git | 75% | 40 | 0 → 7 | 35 → 35 | 36 → 35 | 3 → 17 |
| [Wireshark main window](https://www.wireshark.org/docs/wsug_html_chunked/ChUseMainWindowSection.html) | 100% | 12 | 9 → 10 | 12 → 12 | 12 → 12 | 3 → 9 |
| Wireshark | 75% | 12 | 0 → 7 | 12 → 12 | 12 → 12 | 0 → 8 |
| WinSCP · [Preferences](https://winscp.net/eng/docs/ui_preferences), [Panels](https://winscp.net/eng/docs/ui_pref_panels), [Editor](https://winscp.net/eng/docs/ui_pref_editor) | 100% | 39 | 34 → 38 | 36 → 39 | 38 → 39 | 25 → 35 |
| WinSCP | 75% | 39 | 5 → 33 | 38 → 39 | 36 → 38 | 6 → 27 |

- **Scoring & readers:** Unicode NFC normalised, whitespace ignored, case and punctuation preserved; measures whole-image phrase retrieval rather than character coordinates. Tested with Windows OCR (`en-US`), RapidOCR 3.10.1 (`PP-OCRv6 small`), PaddleOCR 3.8.0 (`PP-OCRv5 mobile` + English mobile recogniser), and Tesseract.js 6.0.1 (English, PSM 6).

</details>

## Choose an edition

| What you need | Choose | How to get started |
|---|---|---|
| Windows without Python setup | [Full 1.1.0](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector) | Download the portable x64 installer. It includes Python. |
| Multi-column pages or batches | [Full 1.1.0](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector) | Reread regions, keep project dictionaries and save batch progress. |
| Screenshot or short text | [Lite 1.0.0](#install-the-desktop-app) | Compare the two readings or apply edits from a personal dictionary. |
| macOS or Linux desktop | [Lite 1.0.0](#install-the-desktop-app) | Follow the steps for your OS with Python 3.9+ and Tk. |

**Both editions** can export a prepared image or review existing text. Both have a Python API. Reading text from images requires a compatible OCR engine.

**Reading the charts.** Lite counts phrase matches in screenshots. The full edition scores characters on whole pages. The samples and metrics differ, so the percentages cannot tell you which edition is more accurate.

## How it works

1. **Choose your OCR target** and leave **Auto (recommended)** selected.
2. **Direct comparison (Windows OCR & RapidOCR):** Open a screenshot and click **Compare** to view original vs. enhanced OCR output side by side.
3. **Export workflow (PaddleOCR, Tesseract.js, or any other OCR):** Click **Save PNG** and feed the prepared image to your usual reader.
4. **Text review & personal dictionary:** Paste or import OCR text, review suggestions without modifying the original until applied, and save recurring corrections to your local dictionary.

## Install the desktop app

Lite 1.0.0 ships as a Python package. To run its desktop app, install Python 3.9+ with Tk, then follow the [Windows](#windows), [macOS](#macos) or [Linux](#linux) steps. The commands create a separate `ocr-lite-env` environment in your home folder, verify the wheel, install the desktop dependencies and launch Lite.

For a manual download, choose the [wheel][wheel] or [source archive][source] and check the [SHA-256 list][hashes]. The wheel alone does not include the desktop dependencies.

*(Upgrading from `0.3.0`? Close Lite, rerun the install command below, and reopen—your personal dictionary is kept. Select **Auto** once if you want Auto enabled for your previously saved reader.)*

### Windows

Open a regular **PowerShell** window (check `python --version` is 3.9+; if needed, install from [python.org](https://www.python.org/downloads/windows/) with Tcl/Tk and **Add Python to PATH** enabled) and run:

```powershell
python -m venv "$HOME\ocr-lite-env"
& "$HOME\ocr-lite-env\Scripts\python.exe" -m pip install "adaptive-ocr-lite[desktop,windows] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
& "$HOME\ocr-lite-env\Scripts\python.exe" -m adaptive_ocr_lite gui
```

### Linux

Install Python 3.9+, `venv`, and `tk` (e.g. `sudo apt update && sudo apt install python3 python3-venv python3-tk` on Ubuntu/Debian, or `sudo dnf install python3 python3-pip python3-tkinter` on Fedora), then run as your regular user:

```sh
python3 -m venv "$HOME/ocr-lite-env"
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

### macOS

Install Python 3.9+ with Tk from [python.org](https://www.python.org/downloads/macos/) (run **Install Certificates.command** in `Applications/Python 3.x` after a fresh install), then run in **Terminal**:

```sh
python3 -m venv "$HOME/ocr-lite-env"
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

### Reopen later

You only install once. To launch Lite again:

- **Windows (`Win+R`):** `"%USERPROFILE%\ocr-lite-env\Scripts\adaptive-ocr-lite-gui.exe"`
- **Linux / macOS:** `"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui`

### Try the example

1. Switch the interface to **English** at the top right if needed, then click **Example** in **Text review**.
2. Tick `docurnent → document`, click **Apply selected**, and click **Undo** to verify non-destructive editing—no OCR engine required.
3. For your own workflow, use **Paste text** / **Import**, or click **Open image** → **Compare** (Windows OCR / RapidOCR) or **Save PNG** (any external OCR).

<details>
<summary>Troubleshooting</summary>

| Symptom | Fix |
|---|---|
| Prompt shows `>>>` | You are inside the Python REPL; run `exit()`, then use PowerShell or Terminal. |
| Windows cannot find `python` | Try `py --version`; if it works, replace the first command with `py -m venv "$HOME\ocr-lite-env"`. |
| Missing `tkinter` or `ensurepip` | Install the Python/Tk prerequisites above and verify `python -m tkinter` (`python3 -m tkinter`) opens a test window before rerunning install. |
| Missing module or launcher | Rerun the full `pip install` line (including `[desktop]` or `[desktop,windows]`) for your platform. |
| Download or hash failure | Check network access to [GitHub Releases](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) and [PyPI](https://pypi.org/) (and macOS certificates). Stop if the SHA-256 check fails. |
| **Compare** is disabled | Open an image first. Direct reading requires an installed Windows OCR language pack (subject to [Microsoft desktop package identity requirements](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr)) or a configured local RapidOCR environment. |

</details>

## Python library & CLI

For local checkouts (`pyproject.toml`), install only the extras you need—text review and import use the Python standard library alone:

| Capability | Command |
|---|---|
| Text review & import | `python -m pip install .` |
| Image preparation | `python -m pip install ".[image]"` |
| Desktop UI | `python -m pip install ".[desktop]"` |
| Desktop UI + Windows OCR | `python -m pip install ".[desktop,windows]"` |

### Python example

```python
from adaptive_ocr_lite import Words, apply, enhance, save_png

# 1. Upscale a screenshot for your existing OCR engine
prepared = enhance("input.png", mode="auto", engine="tesseract")
save_png(prepared, "prepared.png")

# 2. Review OCR text non-destructively
text = "Review the docurnent for AX-010."
terms = Words()  # or Words("terms.tsv") to load a personal dictionary
suggestions = terms.find(text)
if suggestions and suggestions[0].source == "docurnent":
    print(apply(text, [suggestions[0]]))  # "Review the document for AX-010."
```

### CLI quick reference

```sh
adaptive-ocr-lite prepare input.png prepared.png --engine tesseract --mode auto
adaptive-ocr-lite read input.png --engine windows --language en-US --compare
adaptive-ocr-lite review result.json                    # TXT, PaddleOCR/RapidOCR/Umi-OCR JSON, Tesseract TSV, or stdin
adaptive-ocr-lite remember docurnent document --dictionary terms.tsv
adaptive-ocr-lite review input.txt --dictionary terms.tsv
adaptive-ocr-lite forget docurnent --dictionary terms.tsv
adaptive-ocr-lite languages
adaptive-ocr-lite gui
```

<details>
<summary>Modes, RapidOCR adapter, personal dictionary format & input limits</summary>

- **Modes:** `auto` (default), `original`, `large` (2×), `standard` (3×), `light` (4× light sharpen), and `sharp` (4× sharpen). `prepare --engine` accepts `windows`, `rapidocr`, `paddleocr`, `tesseract`, or `other`; `read` supports `windows` and `rapidocr`.
- **RapidOCR 3.x adapter:** Select a trusted Python interpreter under **Setup** or pass `--engine rapidocr --python /absolute/path/to/python` (and `--module /path/to/rapidocr/__init__.py` if separated). Expects one ONNX model each for `det`, `cls`, and `rec` in the package's `models` folder. Only point to a trusted environment—third-party code is not sandboxed.
- **Personal dictionary & privacy:** Plain-text two-column UTF-8 TSV (`observed<TAB>replacement`), case-sensitive, managed via `Words("terms.tsv")` (`add`, `forget`, `save`). Desktop preferences and dictionaries are stored locally in plain text—do not store secrets there.
- **Input limits:** 16 MP and 64 MB per image, 4 MB per text import, 1,000 personal pairs, 48 UTF-16 units per term, 200 suggestions per pass. Structured imports extract text only (omitting coordinates and confidence scores); `review --apply` accepts all suggestions at once and `-o` writes to a new file.

</details>

## Testing, maintenance & licence

- **Verification:** Run `python -m unittest discover -s tests -v` locally, or inspect cross-platform runs in [GitHub Actions](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/actions/workflows/verify.yml).
- **Maintenance:** `1.0` is the stable release; the feature set is frozen, with maintenance focused on compatibility and serious defect fixes.
- **Licence:** First-party code and documentation are **source-available** under [MIT + NO CLAUDE 1.0](LICENSE) (`LicenseRef-MITNC-1.0`), which includes an entity exclusion and downstream notice terms. Third-party packages and OCR models retain their own licences. AI tools assisted with implementation, testing, and documentation.

[release]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0
[wheel]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl
[source]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0.tar.gz
[hashes]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/SHA256SUMS.txt
