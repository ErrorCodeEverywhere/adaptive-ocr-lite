"""Fail closed unless the installed app displays a working window and saves its settings."""
import json
import os
from pathlib import Path
import sys
import traceback

marker = Path(os.environ["LITE_RESULT"])
attempt = int(os.environ["LITE_PASS"])


def fail(*exc):
    marker.write_text(json.dumps(dict(success=False, error="".join(traceback.format_exception(*exc)))), "utf8")
    os._exit(1)


try:
    from adaptive_ocr_lite import gui
    assert Path(gui.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    original = gui.Desktop.__init__

    def observe(app, root, *args, **kwargs):
        root.report_callback_exception = fail
        original(app, root, *args, **kwargs)

        def exercise():
            try:
                assert root.title() == "Adaptive OCR Corrector Lite 0.3.0"
                backend = root.tk.call("tk","windowingsystem")
                assert backend == {"linux":"x11","darwin":"aqua","win32":"win32"}[sys.platform]
                assert root.state() == "normal"
                for widget in (root, app.editor, app.buttons["sample"]):
                    assert widget.winfo_ismapped() and widget.winfo_viewable(), widget
                    assert widget.winfo_width() > 1 and widget.winfo_height() > 1
                report = dict(size=f"{root.winfo_width()}x{root.winfo_height()}",
                              tk=root.tk.call("info","patchlevel"), backend=backend)
                if attempt == 1:
                    assert not app.english
                    app.buttons["switch"].invoke()
                    assert app.buttons["sample"].cget("text") == "Example"
                    app.buttons["sample"].invoke()
                    assert app.text() == gui.EXAMPLE
                    assert len(app.choices.items) == 4
                    app.choices.toggle(0)
                    assert app.editor.get("sel.first","sel.last") == "docurnent"
                    app.buttons["apply"].invoke()
                    assert app.text() == gui.EXAMPLE.replace("docurnent","document",1)
                    app.buttons["undo"].invoke()
                    assert app.text() == gui.EXAMPLE
                    app.editor.delete("1.0","end")
                    report["check"] = "Example / Apply selected / Undo passed"
                else:
                    assert app.english and app.text() == ""
                    app.buttons["switch"].invoke()
                    assert app.buttons["sample"].cget("text") == "试用示例"
                    report["check"] = "saved language, empty new draft, switch back passed"
                app.close()
                assert app.settings_file.is_file()
                marker.write_text(json.dumps(dict(report,success=True)), "utf8")
            except BaseException:
                fail(*sys.exc_info())
        root.after(1200, exercise)

    def unexpected(*args, **kwargs):
        raise RuntimeError(f"Unexpected dialog: {args}")

    gui.messagebox.showerror = gui.messagebox.showwarning = gui.messagebox.askyesno = unexpected
    gui.Desktop.__init__ = observe
except BaseException:
    fail(*sys.exc_info())
