# Reporting problems

Use a private channel such as GitHub private vulnerability reporting when available. Do not post a confidential screenshot, customer record, credential, personal dictionary or sensitive OCR output in a public issue. If no private channel is available, ask for one without disclosing the problem.

For a reproducible quality issue, use an invented example and report the app version, operating system, OCR language, engine, mode and expected text. Mention whether the original or enhanced reading changed. Do not attach commercial datasets.

## Local processing

The optional RapidOCR adapter runs a Python interpreter and third-party packages you select. Use an environment you trust. The subprocess is not a security sandbox. Keep the user dictionary and settings private. The operating system can retain clipboard history.
