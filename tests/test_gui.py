"""Desktop acceptance checks. No real preferences, clipboard or external OCR process."""
import gc
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

GUI_AVAILABLE = all(importlib.util.find_spec(name) for name in ("tkinter", "PIL", "numpy"))
if GUI_AVAILABLE:
    import tkinter as tk
    from PIL import Image

    from adaptive_ocr_lite import gui


def tearDownModule():
    # Collect the last destroyed Tk root on this thread before a later OCR
    # test can trigger cyclic garbage collection from a worker thread.
    gc.collect()


def named(parent, name):
    for child in parent.winfo_children():
        if child.winfo_name() == name:
            return child
        nested = named(child, name)
        if nested is not None:
            return nested
    return None


@unittest.skipUnless(GUI_AVAILABLE, "Desktop dependencies are optional")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        # Release the preceding test's Tcl interpreter on the main thread.
        gc.collect()
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        try:
            root = gui.create_root()
        except tk.TclError as error:
            if "display" in str(error).lower():
                self.skipTest("Tk needs a display")
            raise
        self.addCleanup(root.destroy)
        self.root = root
        root.withdraw()
        self.warning = self.mock(gui.messagebox, "showwarning")
        self.confirm = self.mock(gui.messagebox, "askyesno", return_value=False)
        self.mock(gui, "windows_languages", return_value=["fr-FR", "en-US"])
        self.mock(gui, "data_dir", side_effect=AssertionError("Real profile accessed"))
        self.app = gui.Desktop(root, self.home)
        self.root.update()

    def mock(self, obj, name, **kwargs):
        replacement = patch.object(obj, name, **kwargs)
        self.addCleanup(replacement.stop)
        return replacement.start()

    def tearDown(self):
        self.warning.assert_not_called()

    def wait(self):
        deadline = time.monotonic() + 10
        while self.app.busy:
            self.assertLess(time.monotonic(), deadline)
            self.root.update()
            time.sleep(0.01)
        self.root.update()

    def test_example_apply_undo_and_language(self):
        app = self.app
        self.assertEqual(app.language.get(), "en-US")
        app.buttons["sample"].invoke()
        self.assertEqual(len(app.choices.items), 4)
        app.buttons["apply"].invoke()
        self.assertEqual(app.text(), gui.EXAMPLE)
        app.choices.toggle(0)
        self.assertEqual(app.editor.get("sel.first", "sel.last"), "docurnent")
        app.buttons["apply"].invoke()
        self.assertEqual(app.text(), gui.EXAMPLE.replace("docurnent", "document", 1))
        app.buttons["undo"].invoke()
        self.assertEqual(app.text(), gui.EXAMPLE)
        app.buttons["toggle"].invoke()
        self.assertEqual(len(app.choices.checked), 4)
        app.buttons["toggle"].invoke()
        self.assertFalse(app.choices.checked)
        app.buttons["switch"].invoke()
        self.assertEqual(app.buttons["read"].cget("text"), "Compare")
        self.assertEqual(app.text(), gui.EXAMPLE)
        app.basic.set(False)
        app.review()
        self.assertEqual(app.choices.items, [])
        app.save_settings()
        data = json.loads(app.settings_file.read_text(encoding="utf8"))
        self.assertEqual(data["ui"], "en")
        self.assertFalse(data["basic"])
        self.assertNotIn("docurnent", str(data))
        self.assertEqual(list(self.home.iterdir()), [app.settings_file])

    def test_two_drafts_save_and_discard(self):
        app = self.app
        app._read_done(["original", "enhanced"])
        app.editor.insert("end", " B")
        app.view.current(0)
        app.change_view()
        app.editor.insert("end", " A")
        file = self.home / "draft.txt"
        chooser = self.mock(gui.filedialog, "asksaveasfilename", return_value=str(file))
        app.shortcut("save_text")
        self.assertEqual(file.read_text(encoding="utf-8-sig"), "original A")
        self.assertFalse(app.replace_ok())
        self.confirm.assert_called_once()
        app.view.current(1)
        app.change_view()
        self.assertEqual(app.text(), "enhanced B")
        with self.assertRaises(FileExistsError):
            app.save_text()
        self.assertEqual(file.read_text(encoding="utf-8-sig"), "original A")
        chooser.return_value = str(self.home / "second.txt")
        app.save_text()
        self.assertTrue(app.replace_ok())

    def test_drop_ocr_import_and_unicode_selection(self):
        app = self.app
        file = self.home / "result test.json"
        file.write_text(json.dumps({"rec_texts": ["😀 docurnent", "设备检査"]}), encoding="utf8")
        event = SimpleNamespace(data="{" + file.as_posix() + "}")
        self.assertEqual(app.drop(event), "copy")
        app.choices.toggle(0)
        self.assertEqual(app.editor.get("sel.first", "sel.last"), "docurnent")
        self.assertEqual(app.drop(SimpleNamespace(data="//server/dropped.png")), "refuse_drop")
        app.replace_text("discard")
        self.assertTrue(app.text().startswith("😀"))
        self.confirm.assert_called_once()

    def test_native_drop_unavailable_keeps_one_usable_window(self):
        def unsupported(_):
            raise RuntimeError("Unsupported architecture")
        package = SimpleNamespace(TkinterDnD=SimpleNamespace(require=unsupported))
        with patch.dict(sys.modules, {"tkinterdnd2": package}):
            self.assertFalse(gui._enable_drop(self.root, self.app.workspace, self.app.drop))
        self.app.replace_text("docurnent")
        self.assertEqual(len(self.app.choices.items), 1)
        self.assertTrue(self.root.winfo_exists())
        self.assertFalse(any(isinstance(w, tk.Toplevel) for w in self.root.winfo_children()))

    def test_dictionary_save_import_export_delete_cancel_and_conflict(self):
        app = self.app
        app.replace_text("Worcl")
        app.editor.tag_add("sel", "1.0", "end-1c")
        dialog = app.dictionary(True)
        self.assertEqual(named(dialog, "source").get(), "Worcl")
        named(dialog, "target").insert(0, "Word")
        named(dialog, "save").invoke()
        self.assertTrue(app.choices.items[0].personal)
        dialog = app.dictionary()
        source = self.home / "pairs.tsv"
        source.write_text("设各\t设备\n", encoding="utf8")
        self.mock(gui.filedialog, "askopenfilename", return_value=str(source))
        named(dialog, "import").invoke()
        self.assertEqual(named(dialog, "terms").size(), 2)
        output = self.home / "export.tsv"
        self.mock(gui.filedialog, "asksaveasfilename", return_value=str(output))
        named(dialog, "export").invoke()
        self.assertEqual(gui.Words(output).pairs, {"Worcl": "Word", "设各": "设备"})
        named(dialog, "cancel").invoke()
        self.assertEqual(app.words.pairs, {"Worcl": "Word"})
        dialog = app.dictionary()
        named(dialog, "terms").selection_set(0)
        named(dialog, "remove").invoke()
        named(dialog, "save").invoke()
        self.assertEqual(gui.Words(app.terms).pairs, {})
        dialog = app.dictionary()
        app.terms.write_text("other\tsaved\n", encoding="utf8")
        named(dialog, "save").invoke()
        self.warning.assert_called_once()
        self.warning.reset_mock()
        self.assertEqual(gui.Words(app.terms).pairs, {"other": "saved"})
        dialog.destroy()

    def test_image_original_compare_copy_export_and_zoom(self):
        app = self.app
        source = Image.new("RGB", (80, 35), "white")
        self.mock(gui.ImageGrab, "grabclipboard", return_value=source)
        app.paste_image()
        self.wait()
        self.assertEqual(app.shown().size, source.size)
        self.assertGreater(app.processed.width, source.width)
        copy = self.mock(gui, "copy_image")
        app.copy_image()
        copy.assert_called_once_with(app.processed)
        file = self.home / "frame.png"
        self.mock(gui.filedialog, "asksaveasfilename", return_value=str(file))
        app.save_image()
        self.assertEqual(gui.load_image(file).size, app.processed.size)
        app.show.set(True)
        self.assertIs(app.shown(), app.processed)
        zoom = app.zoom()
        # Tk doesn't dispatch slider commands while the parent is withdrawn.
        zoom.resize("800")
        self.root.update()
        self.assertEqual(zoom.scale, 8)
        zoom.window.destroy()
        read = self.mock(gui, "read_images", return_value=["a", "b"])
        app.shortcut("read")
        self.wait()
        self.assertEqual(len(read.call_args.args[0]), 2)
        self.assertEqual(app.text(), "b")
        app.scale.current(gui.MODES.index("original"))
        app.refresh()
        self.wait()
        read.return_value = ["a"]
        app.read()
        self.wait()
        self.assertEqual(len(read.call_args.args[0]), 1)
        self.assertEqual(app.text(), "a")

    def test_rapid_requires_session_approval(self):
        app = self.app
        app.load(Image.new("RGB", (30, 10)))
        self.wait()
        python = self.home / ("python.exe" if gui.os.name == "nt" else "python3")
        python.touch()
        app.python = str(python)
        app.engine.current(1)
        read = self.mock(gui, "read_images", return_value=["a", "b"])
        app.read()
        self.confirm.assert_called_once()
        read.assert_not_called()
        self.confirm.return_value = True
        app.read()
        self.wait()
        self.assertEqual(read.call_args.kwargs["engine"], "rapidocr")
        self.assertEqual(read.call_args.kwargs["python"], str(python))
        app.read()
        self.wait()
        self.assertEqual(self.confirm.call_count, 2)
        self.assertEqual(read.call_count, 2)

    def test_scale_fallback(self):
        image = Image.new("RGB", (30, 10))
        render = self.mock(gui, "enhance", side_effect=[ValueError(), ValueError(), image])
        self.assertEqual(gui._prepare(image, "light"), (image, "large"))
        self.assertEqual([call.args[1] for call in render.call_args_list], ["light", "standard", "large"])

    def select(self, combo, keys, value):
        combo.current(keys.index(value))
        combo.event_generate("<<ComboboxSelected>>")
        self.wait()

    def reopen(self):
        window = tk.Toplevel(self.root)
        window.withdraw()
        app = gui.Desktop(window, self.home)
        self.root.update()
        return app

    def test_engine_preferences_restore_on_restart_and_switch(self):
        app = self.app
        self.assertEqual(app.scale.get(), "自动推荐")
        for engine, mode in (("windows", "sharp"), ("rapidocr", "original"),
                             ("paddleocr", "standard"), ("tesseract", "large")):
            self.select(app.engine, gui.ENGINES, engine)
            self.assertEqual(gui.MODES[app.scale.current()], "auto")
            self.select(app.scale, gui.MODES, mode)
        self.select(app.engine, gui.ENGINES, "windows")
        self.assertEqual(gui.MODES[app.scale.current()], "sharp")
        self.select(app.engine, gui.ENGINES, "tesseract")
        app.switch()
        app.save_settings()
        restored = self.reopen()
        self.assertEqual(restored.engine_key, "tesseract")
        self.assertEqual(gui.MODES[restored.scale.current()], "large")
        self.assertEqual(restored.modes, {"windows": "sharp", "rapidocr": "original",
                                        "paddleocr": "standard", "tesseract": "large", "other": "auto"})
        restored.close()
        self.assertFalse(any(isinstance(w, tk.Toplevel) for w in self.root.winfo_children()))

    def test_migrate_one_legacy_reader_and_validate_settings(self):
        path = self.app.settings_file
        path.write_text(json.dumps({"engine": "rapidocr", "mode": "light"}), encoding="utf8")
        restored = self.reopen()
        self.assertEqual(restored.engine_key, "rapidocr")
        self.assertEqual(restored.modes["rapidocr"], "light")
        self.assertEqual(restored.modes["windows"], "auto")
        restored.close()
        prefs = json.loads(path.read_text(encoding="utf8"))
        self.assertNotIn("mode", prefs)
        self.assertEqual(prefs["modes"]["rapidocr"], "light")
        path.write_text(json.dumps({"engine": "broken", "modes": {"windows": ["large"], "bad": "original"}}),
                        encoding="utf8")
        restored = self.reopen()
        self.assertEqual(restored.engine_key, "windows")
        self.assertEqual(restored.modes, dict.fromkeys(gui.ENGINES, "auto"))
        restored.close()

    def test_external_targets_prepare_only_and_switch_previews(self):
        app = self.app
        self.mock(gui, "windows_max_dimension", side_effect=AssertionError("Unexpected Windows query"))
        read = self.mock(gui, "read_images")
        self.select(app.engine, gui.ENGINES, "tesseract")
        app.load(Image.new("RGB", (80, 35)))
        self.wait()
        self.assertEqual(app.actual_mode, "light")
        self.assertIn("4×", app.mode_status.cget("text"))
        self.assertEqual(app.processed.size, (384, 204))
        app.switch()
        self.assertIn("Export only", app.engine.get())
        self.assertIn("4×", app.mode_status.cget("text"))
        for key in ("paddleocr", "other", "tesseract"):
            self.select(app.engine, gui.ENGINES, key)
            self.assertEqual(app.actual_mode, "light" if key == "tesseract" else "standard")
            self.assertTrue(app.buttons["read"].instate(["disabled"]))
            self.assertTrue(app.buttons["save_image"].instate(["!disabled"]))
            app.shortcut("read")
            app.read()
        read.assert_not_called()
        self.confirm.assert_not_called()
        file = self.home / "for-reader.png"
        self.mock(gui.filedialog, "asksaveasfilename", return_value=str(file))
        app.save_image()
        self.assertEqual(gui.load_image(file).size, (384, 204))

    def test_size_reduction_never_persists_as_preference(self):
        app = self.app
        self.mock(gui, "windows_max_dimension", return_value=244)
        app.load(Image.new("RGB", (80, 35)))
        self.wait()
        self.assertEqual(app.actual_mode, "large")
        self.assertEqual(app.modes["windows"], "auto")
        self.assertIn("临时降档", app.mode_status.cget("text"))
        self.select(app.scale, gui.MODES, "sharp")
        self.assertEqual(app.actual_mode, "large")
        self.assertIn("2×", app.mode_status.cget("text"))
        app.load(Image.new("RGB", (200, 10)))
        self.wait()
        self.assertEqual(app.actual_mode, "original")
        read = self.mock(gui, "read_images", return_value=["raw"])
        app.read()
        self.wait()
        self.assertEqual(len(read.call_args.args[0]), 1)
        app.load(Image.new("RGB", (245, 10)))
        self.wait()
        self.assertTrue(app.buttons["read"].instate(["disabled"]))
        self.assertTrue(app.buttons["save_image"].instate(["!disabled"]))
        app.read()
        self.assertEqual(read.call_count, 1)
        app.save_settings()
        self.assertEqual(json.loads(app.settings_file.read_text(encoding="utf8"))["modes"]["windows"], "sharp")
        app.load(Image.new("RGB", (35, 15)))
        self.wait()
        self.assertEqual(app.actual_mode, "sharp")
        self.assertNotIn("临时降档", app.mode_status.cget("text"))
        self.assertTrue(app.buttons["read"].instate(["!disabled"]))

    def test_old_ocr_drafts_are_marked_and_retained_after_setup(self):
        app = self.app
        app.load(Image.new("RGB", (80, 35)))
        self.wait()
        app._read_done(["original", "enhanced"])
        app.editor.insert("end", " edited")
        self.select(app.scale, gui.MODES, "light")
        self.assertIn("上次", app.view.get())
        self.assertEqual(app.text(), "enhanced edited")
        python = self.home / ("python.exe" if gui.os.name == "nt" else "python3")
        python.touch()
        app.python = str(python)
        dialog = app.settings()
        named(dialog, "save").invoke()
        self.wait()
        self.assertEqual(app.engine_key, "rapidocr")
        self.assertEqual(app.actual_mode, "standard")
        self.assertEqual(app.processed.size, (304, 169))
        app.switch()
        self.assertIn("Prior", app.view.get())
        self.assertEqual(app.text(), "enhanced edited")
        app.view.current(0)
        app.change_view()
        self.assertEqual(app.text(), "original")
        self.confirm.assert_not_called()
        self.assertFalse(app.replace_ok())
