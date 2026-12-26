# Local verification

Use an isolated environment and non-sensitive test data. The suite does not require a private repository or an account. The application tests for the native Windows OCR reader may skip if its language pack is missing. Linux and macOS require a graphical session for the optional desktop tests.

From the repository root, after activating a fresh virtual environment, run the following commands.

```sh
python -m pip install build
python -m build --sdist --wheel
python -m pip install "./dist/adaptive_ocr_lite-0.3.0-py3-none-any.whl[desktop,windows]"
python -m pip check
python -I -m adaptive_ocr_lite --version
python -I -m unittest discover -s tests -v
```

For headless Linux machines, use `xvfb-run -a python -I -m unittest discover -s tests -v` if Xvfb is installed. Inspect the final test and skip counts. A skipped desktop test does not establish GUI compatibility.

On a desktop, check that the example produces suggestions, undo restores the text, and an exported dictionary imports into a fresh profile. Try a local image, compare the two readings, edit both drafts and save them separately. Verify that the application does not overwrite the original. Record the OS version and processor architecture alongside any failures.

The optional GitHub Actions workflow requires a manual trigger. It checks installation and tests without creating releases, publishing packages, using distribution tokens or uploading build artefacts.
