# Adaptive OCR Corrector Lite 1.0.0

[简体中文](README.zh-CN.md) · [Download files](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) · [Changes](CHANGELOG.md) · [Licence](LICENSE)

Enlarge a screenshot for your usual OCR tool, compare two readings, or review text you have already copied. You can try the desktop app without an OCR engine or a sample image.

**Install or reopen the app** · [Windows](#windows) · [Linux](#linux) · [macOS](#macos) · [Already installed?](#open-it-again)

## Use Auto with your OCR engine

Choose your existing reader, leave **Auto (recommended)** selected and open an image. Choose **Compare** for Windows OCR or RapidOCR. PaddleOCR, Tesseract.js and Other OCR are export targets. Choose **Save PNG**, then open the result in your reader. Lite never installs or switches engines.

- Auto uses the target and image dimensions. It starts at 4× Light sharpen for Tesseract.js and 3× Standard for other targets. It steps down for large images, keeping the original if needed. The PaddleOCR preset also limits enlarged images to a 4,000-pixel long edge.
- The label above the menu shows the actual mode. Pick a fixed mode at any time or return to Auto. The desktop saves choices separately for each target on normal exit. A temporary size reduction applies only to the current image. Choose **Compare** again after a settings change to update the readings.
- A saved 0.3.0 mode applies only to the last reader used. Select Auto once to enable it for that reader. The CLI and library ignore desktop settings.

> The charts below show the individual modes tested in 0.3.0. Each row's best score was calculated after testing. Auto prepares one image and cannot guarantee that score.

## How much does Lite help the same OCR engine?

**Blue shows the OCR engine alone. Green shows its best result after Lite enhanced the same input.** For example, at 75% size, Windows OCR went from 18.02% to 68.60%, a gain of 50.58 percentage points.

![OCR alone versus the best Lite mode, 172 targets per row. At full size, Windows OCR rose from 73.84% to 86.05%, RapidOCR from 93.02% to 95.35%, PaddleOCR from 95.35% to 96.51% and Tesseract.js from 43.60% to 81.40%. At 75% size, the same readers went from 18.02% to 68.60%, 91.86% to 93.60%, 90.12% to 92.44% and 17.44% to 74.42%.](docs/results/comparison-en.svg)

We chose 172 English words and phrases from 15 software screenshots before testing. The hit rate is the share found in full in the OCR output for the corresponding screenshot. Each row compares the same engine at the same input size. The chart lists every mode tied for the highest score on this set. You can also choose any of these modes manually.

<details>
<summary>Compare the OCR engine alone with all four Lite modes</summary>

**100% is the size published in the manual. At 75%, both width and height are three quarters of the original.** For example, an 816 × 484 pixel screenshot becomes 612 × 363 pixels. The 2×, 3× and 4× modes enlarge the input shown in each row.

![Whole-image phrase hit rates for four OCR engines at 100% and 75% input size, with no enhancement, 2× Large, 3× Standard, 4× Light sharpen and 4× Sharpen. Each cell covers 172 targets. Green marks each row’s highest rate. The last column shows its gain over the unenhanced input in percentage points.](docs/results/sizes-en.svg)

</details>

### Which mode should I use for small text?

- **Windows OCR.** Try **3× Standard** first. At 75% size, it raised the number of matches from 31 to 118 out of 172.
- **Tesseract.js.** Try **4× Light sharpen** on reduced screenshots. At 75% size, the reader found 30 targets without enhancement, 120 with 3× Standard and 128 with 4× Light sharpen.
- **RapidOCR and PaddleOCR.** Start with the original image. At full size, they already found 160 and 164 targets respectively. If the 75% copy is missing text, try **4× Sharpen** for RapidOCR or **2× Large image** for PaddleOCR. These settings gave each reader its highest count at 75% on this set (161 and 159 matches respectively).

Lite can call Windows OCR and an existing RapidOCR installation directly. For PaddleOCR or Tesseract.js, choose **Save PNG** in Lite, then open the saved image in your usual OCR tool. The charts cover image enhancement alone. Try text correction separately with [the built-in example](#try-the-example).

<details>
<summary>See what 3× Standard gained and lost, with results by application</summary>

![Matches out of 172 before and after 3× Standard. At 100%, Windows OCR 127 to 148, RapidOCR 160 to 164, PaddleOCR 164 to 166, Tesseract.js 75 to 139. At 75%, the same readers scored 31 to 118, 158 to 160, 155 to 158 and 30 to 120.](docs/results/readers-en.svg)

**Check identifiers against the original image.** On the full-size pgAdmin screenshot, Windows OCR read `Username` as `Serna m e` and got it right after enlargement. On an Audacity screenshot, it read `MIDI Devices` correctly at first, then changed the last uppercase `I` to a lowercase `l`.

Each cell below shows matches **without enhancement → with Lite 3× Standard** at the same input size. Higher counts are better. The Targets column gives the number of English words or phrases tested per reader in each row. The links point to the source manuals.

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

- **Scoring.** We reused 172 English targets selected for earlier Lite tests. Each target counts once if it appears in full anywhere in the OCR output for its screenshot. We normalised Unicode to NFC and ignored whitespace, keeping case and punctuation. A match can come from another part of the image or span two lines. This test measures phrase retrieval. It does not verify character accuracy or field positions.
- **Inputs and settings.** We made the 75% copies with Lanczos resampling and scored each size separately, keeping each reader’s settings fixed. The multipliers describe how much Lite enlarges the image content. Readers can resize it again. For example, PaddleOCR scaled a 4,328-pixel-wide image from a 4× test to fit its 4,000-pixel limit.
- **Readers.** Windows OCR (en-US), RapidOCR 3.10.1 (PP-OCRv6 small), PaddleOCR 3.8.0 (PP-OCRv5 mobile detector and English mobile recogniser) and Tesseract.js 6.0.1 (English, single block, PSM 6). Results depend on the images, language and models.

</details>

## Install and open the desktop app

**Upgrading from 0.3.0?** Close Lite first. If you used the steps below, run the package installation command again in the same environment, then reopen the app. Your personal dictionary stays in place.

Follow only the section for your operating system. You need internet access for installation. The commands download version 1.0.0 from GitHub, check the package hash and install the required libraries in a separate folder called `ocr-lite-env` in your home folder. You do not need Git, a source checkout or any programming experience.

Use a maintained version of Python where possible. Copy each command **one line at a time**, press Enter and wait for it to finish. Use the copy button at the top right of each command box. The long download command is a single line. Keep the terminal open while the app runs. If you see an error, stop and check [Troubleshooting](#troubleshooting).

### Windows

1. Open **Start**, search for **PowerShell** and open it normally. Use a regular PowerShell window. You do not need administrator access.
2. Run `python --version`. If you see Python 3.9 or newer, continue. If the command fails or opens a download page, install Python from [python.org for Windows](https://www.python.org/downloads/windows/). If you installed the Python Install Manager and still need Python, run `py install 3.12` in a new PowerShell window. If you use a traditional installer, keep Tcl/Tk enabled. If the installer offers **Add Python to PATH**, tick it. Reopen PowerShell and check the version again.
3. Run these three lines. The installation includes Windows OCR support.

**Create the app folder**

```powershell
python -m venv "$HOME\ocr-lite-env"
```

**Install Lite**

```powershell
& "$HOME\ocr-lite-env\Scripts\python.exe" -m pip install "adaptive-ocr-lite[desktop,windows] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**Open the desktop app**

```powershell
& "$HOME\ocr-lite-env\Scripts\python.exe" -m adaptive_ocr_lite gui
```

Keep the `&` at the start of the last two lines. The window starts in Chinese. Click **English** at the top right, then [try the example](#try-the-example).

### Linux

Use **Terminal** in a graphical desktop session. On Ubuntu, **Ctrl+Alt+T** opens it.

1. Install Python, its environment tool and Tk for the window. On **Ubuntu or Debian**, run the following commands. If asked for your password, type it and press Enter even if no characters appear.

   ```sh
   sudo apt update
   sudo apt install python3 python3-venv python3-tk
   ```

   On **Fedora**, use `sudo dnf install python3 python3-pip python3-tkinter` instead. On other distributions, install Python 3, venv, pip and Tk with your system package manager.
2. Run `python3 --version` and check for Python 3.9 or newer. Run the next three commands as your regular user, without `sudo`.

**Create the app folder**

```sh
python3 -m venv "$HOME/ocr-lite-env"
```

**Install Lite**

```sh
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**Open the desktop app**

```sh
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

Click **English** at the top right. If the app reports no Windows language packs, [try the example](#try-the-example) anyway. For a server without a desktop, use the [command line](#use-the-command-line) instead.

### macOS

1. Install the standard **macOS 64-bit universal2 installer** from [python.org for macOS](https://www.python.org/downloads/macos/). If you already have Python 3.9 or newer with Tk, skip this step. After a new installation, open **Finder → Applications → Python 3.x** (your version) and double-click **Install Certificates.command**.
2. Press **Command+Space**, type **Terminal** and press Return. Run `python3 --version` to check the version. If macOS offers to install developer tools, use the Python installer above and reopen Terminal.
3. Run the following lines. The last line opens the desktop app.

**Create the app folder**

```sh
python3 -m venv "$HOME/ocr-lite-env"
```

**Install Lite**

```sh
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**Open the desktop app**

```sh
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

Click **English** at the top right. To check Tk, run `python3 -m tkinter` and close the test window before launching Lite. See [GitHub Actions](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/actions/workflows/verify.yml) for the macOS test history.

## Open it again

**You only install once.** Keep the `ocr-lite-env` folder in place. You can open Lite from any folder.

- On **Windows**, press **Win+R**, paste the line below and press Enter. Python created this launcher during installation. You do not need to download a separate EXE.

  ```text
  "%USERPROFILE%\ocr-lite-env\Scripts\adaptive-ocr-lite-gui.exe"
  ```

  To see any startup errors, open PowerShell and run the last Windows installation line again.
- On **Linux or macOS**, open Terminal and run this one line.

  ```sh
  "$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
  ```

## Try the example

1. Click **English** at the top right if needed. Click **Example** in the **Text review** panel.
2. Tick the suggestion for `docurnent → document` and click **Apply selected**. Check the first sentence, then click **Undo**. This tests the editor without a language pack or model.
3. To review your own text, click **Paste text** or **Import**. To prepare an image, choose **Open image**, choose your reader and **Auto** and click **Save PNG**. Feed the new PNG to your preferred OCR tool.

**Reading images directly** requires an OCR engine. On Windows, choose **Windows OCR**, select the language of the image and click **Compare**. Switch between **Original OCR** and **Enhanced OCR** above the editor. Save the two drafts separately. On Linux or macOS, use an existing [RapidOCR installation](#use-your-own-reader) for direct recognition. The desktop installation does not include RapidOCR or models. You can always review pasted text and export PNGs without an engine.

## Troubleshooting

| What you see | What to do |
|---|---|
| A prompt showing `>>>` | You opened the Python interpreter. Type `exit()` and press Enter, then use PowerShell or Terminal. |
| Windows cannot find `python` | Try `py --version`. If that works, replace only the first installation line with `py -m venv "$HOME\ocr-lite-env"`. |
| `No module named tkinter`, `_tkinter` or `ensurepip` | Install the Python/Tk prerequisites for your system above. Check that `python -m tkinter` (Windows) or `python3 -m tkinter` (Linux/macOS) opens a small test window. Close it, then repeat the three installation lines. |
| `No module named adaptive_ocr_lite`, a missing launcher or missing dependencies | Repeat the installation lines for your system, including the long line with the brackets. Use the exact path under **Open it again**. No activation command is needed. |
| The download fails | Check access to [GitHub Releases](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) and [PyPI](https://pypi.org/). On macOS, check the certificate step. If the hash check fails, stop and verify the download against the release checksums. |
| **Compare** is disabled | Open an image first. Windows OCR needs an installed OCR language pack. Elsewhere choose **RapidOCR → Setup** if you have it, or use **Save PNG** and **Paste text**. |

The Windows reader is subject to [Microsoft’s desktop package identity requirements](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr). A working GUI does not guarantee that the Windows reader is supported on every system.

## Library and command line

The sections below are optional. Use the commands in your own Python environment. If you followed the desktop steps above, replace `adaptive-ocr-lite` at the start of a command with `& "$HOME\ocr-lite-env\Scripts\python.exe" -m adaptive_ocr_lite` in PowerShell or `"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite` in Terminal.

For a local source checkout, run one of the following in the directory containing `pyproject.toml`. Text review and import use the Python standard library only.

| Use | Installation |
|---|---|
| Text review and import | `python -m pip install .` |
| Image preparation | `python -m pip install ".[image]"` |
| Desktop | `python -m pip install ".[desktop]"` |
| Desktop with Windows OCR | `python -m pip install ".[desktop,windows]"` |

### Try it on a word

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

### Use the command line

The CLI defaults to `--mode auto`. Use `--mode standard` for a fixed 3×. `prepare --engine` accepts `windows`, `rapidocr`, `paddleocr`, `tesseract` or `other` as a preset target. Only the first two support `read`. With `--compare`, `mode` is the actual preset used. The CLI and library reject oversized explicit scales.

```sh
adaptive-ocr-lite prepare input.png prepared.png --engine tesseract --mode auto
adaptive-ocr-lite review result.json
adaptive-ocr-lite remember docurnent document --dictionary terms.tsv
adaptive-ocr-lite review input.txt --dictionary terms.tsv
adaptive-ocr-lite forget docurnent --dictionary terms.tsv
adaptive-ocr-lite languages
adaptive-ocr-lite read input.png --engine windows --language en-US --compare
adaptive-ocr-lite gui
```

`review` accepts UTF-8 TXT, common PaddleOCR, RapidOCR and Umi-OCR JSON layouts, and Tesseract word-level TSV. It also reads UTF-8 stdin. It returns the text and suggestions as JSON. Use `--apply` only if you intend to accept every returned suggestion. Use `-o` for a new output file. Imports omit coordinates and confidence scores.

### Use your own reader

```python
from adaptive_ocr_lite import enhance, save_png

# Supply the returned RGB Pillow image to your existing engine.
prepared = enhance("input.png", mode="auto", engine="tesseract")
save_png(prepared, "prepared.png")
```

Compare the original with the enhanced reading before choosing one. The fixed alternatives to Auto are original, large (2×), standard (3×), sharp (4×) and light (4×). The two 4× modes use different sharpening strengths. Enlarging text can introduce errors.

For local RapidOCR 3.x, select a trusted Python environment under Setup or pass `--engine rapidocr --python /absolute/path/to/python` to `read`. The adapter expects exactly one ONNX model per det, cls and rec in the package's models folder. For a separate package directory, use `--module` with the absolute path to rapidocr/__init__.py. The selected interpreter receives the image over standard input. Third-party code is not sandboxed. Never select an untrusted interpreter or package.

## Personal terms and limits

Call `Words("terms.tsv")` to load personal entries. Use `add`, `forget` and `save` to persist explicit edits. A two-column UTF-8 TSV has one observed term and one replacement per line, separated by a tab. Matching is case sensitive. The app keeps desktop preferences and the personal dictionary in plain text in your local configuration directory. Do not store secrets there. Import a previous dictionary explicitly. No clipboard content or OCR result is included in the distribution.

The input limits are 16 megapixels and 64 MB per image file, 4 MB per text import, 1,000 personal pairs, 48 UTF-16 units per term and 200 suggestions per pass. Check a cleaner source when low resolution or compression has erased detail.

## Maintenance

Lite 1.0 is the stable release. The feature set is frozen. Maintenance focuses on compatibility and fixes for serious defects.

## Verification and licence

Run `python -m unittest discover -s tests -v`. Optional checks can skip when their prerequisites are missing. The manual verification workflow runs tests only. It does not publish packages.

The project's own code and documentation use [MIT + NO CLAUDE 1.0](LICENSE) (`LicenseRef-MITNC-1.0`). This is a source-available licence with an exclusion and downstream conditions. Review the terms before use or redistribution. Third-party packages and models retain their own licences. AI tools assisted with implementation, testing and documentation.
