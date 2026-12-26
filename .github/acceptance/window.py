"""Exercise the installed Tk app with a disposable home and real image processing."""
from pathlib import Path
import sys
import time
import traceback

from PIL import Image
from adaptive_ocr_lite import gui


def exercise():
    assert root.state() == "normal"
    backend = root.tk.call("tk", "windowingsystem")
    assert backend == {"linux": "x11", "darwin": "aqua", "win32": "win32"}[sys.platform]
    print("Visible:", backend, root.title(), root.geometry(), flush=True)
    if sys.argv[1] == "reopen":
        assert app.engine_key == "tesseract" and app.modes["paddleocr"] == "large"
        assert app.modes["tesseract"] == gui.MODES[app.scale.current()] == "auto"
        return
    assert all(mode == "auto" for mode in app.modes.values())
    app.switch()
    if sys.platform == "win32" and app.language.get():
        app.load(Image.new("RGB", (190, 90), "white"))
        yield
        assert app.engine_key == "windows" and app.actual_mode == "standard"
        app.buttons["read"].invoke()
        yield
        assert app.ocr and len(app.drafts) == 2
        print("Windows OCR compared both images in the live window", flush=True)
    app.engine.current(gui.ENGINES.index("tesseract"))
    app.engine.event_generate("<<ComboboxSelected>>")
    # Changing the target reprocesses any open image. Wait for that preview
    # before replacing it, just as the desktop's busy overlay requires.
    yield
    assert app.engine_key == "tesseract"
    app.load(Image.new("RGB", (110, 34), "white"))
    yield
    assert app.image.size == (110, 34) and app.actual_mode == "light"
    assert app.buttons["read"].instate(["disabled"])
    output = Path.cwd() / "auto.png"
    app.destination = lambda name: output  # Bypass only the native file picker.
    app.buttons["save_image"].invoke()
    with Image.open(output) as saved:
        saved.load()
        assert saved.format == "PNG" and saved.size == (504, 200)
    app.engine.current(gui.ENGINES.index("paddleocr"))
    app.engine.event_generate("<<ComboboxSelected>>")
    yield
    assert app.actual_mode == "standard"
    app.scale.current(gui.MODES.index("large"))
    app.scale.event_generate("<<ComboboxSelected>>")
    yield
    assert app.actual_mode == "large" and app.processed.size == (284, 132)
    app.engine.current(gui.ENGINES.index("tesseract"))
    app.engine.event_generate("<<ComboboxSelected>>")
    yield
    assert app.actual_mode == "light" and app.processed.size == (504, 200)


def advance():
    if time.monotonic() > deadline:
        raise TimeoutError("The desktop was not ready")
    if all(w.winfo_viewable() and min(w.winfo_width(), w.winfo_height()) > 1
           for w in (root, app.editor, app.scale, app.engine)) and not app.busy:
        if next(steps, False) is False:
            app.close()
            completed.append(True)
            return
    root.after(100, advance)


def fail(*exc):
    traceback.print_exception(*exc)
    root.destroy()


root = gui.create_root()
app = gui.Desktop(root, home=Path.cwd())
root.report_callback_exception = fail
steps, completed = exercise(), []
deadline = time.monotonic() + 40
root.after(250, advance)
root.mainloop()
assert completed and app.settings_file.is_file(), "Desktop closed before acceptance finished"
print("Passed", sys.argv[1], app.modes)
