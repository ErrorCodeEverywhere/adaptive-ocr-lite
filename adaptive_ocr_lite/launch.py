"""Do not import tkinter when using the library or command line tools."""
def main():
    try:
        from . import gui
    except ImportError as exc:
        raise RuntimeError("Desktop requires Tk and adaptive-ocr-lite[desktop].") from exc
    try:
        gui.main()
    except gui.tk.TclError as exc:
        raise RuntimeError("Cannot open the desktop. Use the CLI or check Tk and display access.") from exc
    return 0
