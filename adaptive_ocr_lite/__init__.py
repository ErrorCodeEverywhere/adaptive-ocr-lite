"""Offline OCR utilities. Importing the package never starts an engine or GUI."""
import os
import sys
from pathlib import Path

__version__ = "1.0.0"


def data_dir():
    """Location for explicit preferences. Never create it on import."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "AdaptiveOCRLitePy"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/AdaptiveOCRLite"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "adaptive-ocr-lite"


_exports = {
    "Words": "words", "Suggestion": "words", "apply": "words",
    "read_text": "formats", "extract_text": "formats",
    "load_image": "imaging", "enhance": "imaging", "save_png": "imaging",
    "resolve_mode": "imaging", "preferred_mode": "imaging",
    "windows_max_dimension": "readers",
    "windows_languages": "readers", "read_images": "readers", "copy_image": "readers",
}
__all__ = list(_exports) + ["data_dir", "__version__"]


def __getattr__(name):
    from importlib import import_module
    if name not in _exports:
        raise AttributeError(name)
    try:
        value = getattr(import_module("." + _exports[name], __name__), name)
    except ModuleNotFoundError as exc:
        if exc.name in {"PIL", "numpy"}:
            raise ImportError("Image support requires adaptive-ocr-lite[image].") from exc
        raise
    globals()[name] = value
    return value
