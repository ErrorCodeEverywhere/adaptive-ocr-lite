"""Local, bilingual desktop workspace. All image processing and OCR use the public API."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
from concurrent.futures import Future
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageGrab, ImageTk

from . import (__version__, Words, apply, copy_image, data_dir, enhance, load_image,
               preferred_mode, read_images, read_text, resolve_mode, save_png,
               windows_languages, windows_max_dimension)
from .gui_helpers import (BG, FONT, INK, LINE, MUTED, PAPER, TEAL, Suggestions, Zoom,
                          center, label, scrollbars, style_window, wrap_label)
from .imaging import TARGETS as ENGINES

TITLE = "Adaptive OCR Corrector Lite"
MODES = ("auto", "original", "standard", "sharp", "large", "light")
EXAMPLE = ("The docurnent contains equiprnent information.\nPlease check the systern settings.\n"
           "设备检査记录  AX-010   -2.5 mV\nint docurnent = 42;")


def create_root():
    return tk.Tk()


def _enable_drop(root, target, callback):
    """Load the optional native library after Tk is ready, without opening a second window."""
    try:
        from tkinterdnd2 import TkinterDnD
        # Older releases only exposed _require. They install drop methods on BaseWidget.
        require = getattr(TkinterDnD, "require", None) or TkinterDnD._require
        require(root)
        target.drop_target_register("DND_Files")
        target.dnd_bind("<<Drop>>", callback)
    except (ImportError, OSError, AttributeError, RuntimeError, tk.TclError):
        return False
    return True


def _local_reader(python, module):
    def local(name):
        path = Path(name)
        return path.is_absolute() and not name.startswith(("//", "\\\\")) and path.is_file()
    interpreter = Path(python).name.lower()
    valid = interpreter == "python.exe" if os.name == "nt" else interpreter.startswith("python")
    return valid and local(python) and (not module or (
        Path(module).name == "__init__.py" and Path(module).parent.name == "rapidocr" and local(module)))


def _mode_preferences(settings, engine):
    saved = settings.get("modes")
    if not isinstance(saved, dict):
        # v0.3 stored a single preference. Only apply it to its last selected reader.
        saved = {engine: settings.get("mode")} if settings.get("engine") == engine else {}
    return {key: saved[key] if saved.get(key) in MODES else "auto" for key in ENGINES}


def _prepare(image, mode, engine="other", max_side=None):
    mode = resolve_mode(image.size, engine, mode, max_side=max_side, fallback=True)
    while True:
        try:
            return enhance(image, mode), mode
        except ValueError:
            if mode == "original":
                raise
            mode = {"sharp": "standard", "light": "standard", "standard": "large",
                    "large": "original"}[mode]


def _button(parent, command, caption="", style="TButton", **attrs):
    return ttk.Button(parent, text=caption, command=command, style=style, cursor="hand2", **attrs)


def _combo(parent, width, values=()):
    return ttk.Combobox(parent, values=values, width=width, state="readonly",
                        font=(FONT, -14), exportselection=False)


class Desktop:
    def __init__(self, root, home=None):
        self.root = root
        self.home = Path(home) if home is not None else data_dir()
        self.settings_file = self.home / "settings.json"
        self.terms = self.home / "terms.tsv"
        self.words = Words(self.terms)
        self.stamp = self._stamp()
        settings = {}
        if self.settings_file.exists():
            try:
                saved = json.loads(self.settings_file.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    settings = saved
            except ValueError:
                pass
        self.english = settings.get("ui") == "en"
        self.python = str(settings.get("python") or "")
        self.module = str(settings.get("module") or "")
        self.trusted = None
        self.basic = tk.BooleanVar(root, settings.get("basic") is not False)
        self.show = tk.BooleanVar(root, False)
        self.image = self.processed = self.photo = None
        self.actual_mode = None
        self.exceeds_reader = False
        self.reading_profile = None
        self.busy = False
        self.ocr = False
        self.drafts, self.dirty = [""], [False]
        self.index = 0
        self.review_job = self.preview_job = None
        self.captions = {}
        self.buttons = {}
        root.title(f"{TITLE} {__version__}")
        width = min(1134, root.winfo_screenwidth() - 20)
        height = min(781, root.winfo_screenheight() - 80)
        root.geometry(f"{width}x{height}")
        root.minsize(min(width, 950), min(height, 620))
        root.configure(bg=BG)
        style_window(root)
        self.workspace = tk.Frame(root, bg=BG)
        self.workspace.pack(fill="both", expand=True)
        self.has_drop = _enable_drop(root, self.workspace, self.drop)
        self._layout()
        try:
            langs = windows_languages()
        except (OSError, RuntimeError, ImportError):
            langs = []
        self.language.configure(values=langs)
        if langs:
            preferred = settings.get("language")
            self.language.set(preferred if preferred in langs else "en-US" if "en-US" in langs else langs[0])
        engine = settings.get("engine")
        if engine not in ENGINES:
            engine = "windows"
        self.modes = _mode_preferences(settings, engine)
        self.engine.current(ENGINES.index(engine))
        self.translate(MODES.index(self.modes[engine]))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Destroy>", self._destroyed, add="+")
        root.report_callback_exception = lambda cls, error, tb: self.warn(error)
        modifiers = ("Control", "Command") if sys.platform == "darwin" else ("Control",)
        for modifier in modifiers:
            for key, name in (("o", "open"), ("Return", "read"), ("s", "save_text")):
                for widget in (root, self.editor):
                    widget.bind(f"<{modifier}-{key}>", lambda _, k=name: self.shortcut(k))

    def t(self, zh, en):
        return en if self.english else zh

    def _stamp(self):
        return self.terms.read_bytes() if self.terms.exists() else None

    def _destroyed(self, event):
        if event.widget is self.root:
            for job in (self.preview_job, self.review_job):
                if job:
                    self.root.after_cancel(job)

    def _caption(self, widget, zh, en):
        self.captions[widget] = (zh, en)
        return widget

    def _action(self, parent, key, zh, en, command, style="TButton", **attrs):
        btn = _button(parent, command, style=style, **attrs)
        self.buttons[key] = btn
        return self._caption(btn, zh, en)

    def _layout(self):
        header = tk.Frame(self.workspace, bg="#132C40", padx=26, pady=16)
        header.pack(fill="x")
        icon = tk.Canvas(header, width=40, height=40, bg="#19857F", highlightthickness=0)
        icon.pack(side="left", padx=(0, 14))
        for x, y in ((9, 9), (31, 9), (9, 31), (31, 31)):
            icon.create_line(x, y + (6 if y == 9 else -6), x, y,
                             x + (6 if x == 9 else -6), y, fill=PAPER, width=2)
        for dy in (0, 4, 8):
            icon.create_line(14, 16 + dy, 27 - dy // 2, 16 + dy, fill=PAPER, width=2)
        label(header, "Adaptive OCR Corrector", px=21, bold=True, color=PAPER).pack(side="left")
        badge = label(header, f"LITE  {__version__}", px=12, color="#ABF0DA", bold=True)
        badge.configure(bg="#26495B", padx=8, pady=3)
        badge.pack(side="left", padx=12)
        self._action(header, "switch", "English", "简体中文", self.switch,
                     "Header.TButton").pack(side="right")
        self._caption(label(header, color="#9DDBCB", px=13),
                      "本机处理", "Local processing").pack(side="right", padx=18)
        self.status = label(self.workspace, color=MUTED, px=13)
        self.status.pack(side="bottom", fill="x", padx=26, pady=10)
        body = tk.Frame(self.workspace, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=(20, 0))
        body.rowconfigure(0, weight=1)
        for n, build in enumerate((self._image_panel, self._text_panel)):
            body.columnconfigure(n, weight=(43, 57)[n], uniform="panels")
            panel = tk.Frame(body, bg=PAPER, highlightbackground="#D9E4EA",
                             highlightthickness=1, padx=19, pady=18)
            panel.grid(row=0, column=n, sticky="nsew", padx=(0, 8) if not n else (8, 0))
            panel.columnconfigure(0, weight=1)
            build(panel)

    @staticmethod
    def _row(panel, i, pady=0):
        row = tk.Frame(panel, bg=PAPER)
        row.grid(row=i, column=0, sticky="nsew", pady=pady)
        return row

    def _image_panel(self, panel):
        bar = self._row(panel, 0, (0, 14))
        self._caption(label(bar, bold=True, px=19), "图像增强", "Image").pack(side="left")
        self._action(bar, "open", "打开图片", "Open image", self.open_image).pack(side="right")
        self._action(bar, "paste_image", "粘贴图片", "Paste", self.paste_image).pack(side="right", padx=8)
        panel.rowconfigure(1, weight=1)
        self.preview = tk.Canvas(panel, width=1, height=1, bg="#EDF3F5", highlightthickness=1,
                                 highlightbackground=LINE)
        self.preview.grid(row=1, column=0, sticky="nsew")
        self.preview.bind("<Configure>", lambda _: self._schedule_preview())
        row = self._row(panel, 2, (7, 8))
        self.dimensions = label(row, px=13, color=MUTED)
        self.dimensions.pack(side="left")
        show = ttk.Checkbutton(row, variable=self.show, command=self.display)
        self._caption(show, "预览增强图", "Preview result").pack(side="right")
        self._action(row, "zoom", "放大查看", "Zoom", self.zoom,
                     padding=(7, 2)).pack(side="right", padx=8)
        row = self._row(panel, 3, (0, 5))
        self._caption(label(row, color=MUTED, px=13), "小字增强", "Small text").pack(side="left")
        self.mode_status = label(row, color=TEAL, px=13, bold=True)
        self.mode_status.pack(side="right")
        self.scale = _combo(panel, 16)
        self.scale.grid(row=4, column=0, sticky="ew")
        self.scale.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        row = self._row(panel, 5, 10)
        row.columnconfigure(0, weight=1)
        self.engine = _combo(row, 12, ("Windows OCR", "RapidOCR", "PaddleOCR", "Tesseract.js", "Other OCR"))
        self.engine.grid(row=0, column=0, sticky="ew")
        self.engine.bind("<<ComboboxSelected>>", self.change_engine)
        self.language = _combo(row, 9)
        self.language.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.language.bind("<<ComboboxSelected>>", lambda _: self.display())
        self._action(row, "setup", "设置", "Setup", self.settings, padding=(9, 5)).grid(
            row=0, column=2, padx=(8, 0))
        row = self._row(panel, 6)
        for i, (key, zh, en, action) in enumerate((
                ("save_image", "导出 PNG", "Save PNG", self.save_image),
                ("copy_image", "复制图片", "Copy image", self.copy_image),
                ("read", "识别并对照", "Compare", self.read))):
            row.columnconfigure(i, weight=(5, 5, 6)[i], uniform="buttons")
            self._action(row, key, zh, en, action, "Primary.TButton" if i == 2 else "TButton",
                         padding=(3, 7)).grid(row=0, column=i, sticky="ew", padx=(8 if i else 0, 0))
        if sys.platform != "win32":
            self.buttons["copy_image"].grid_remove()
            row.columnconfigure(1, weight=0, uniform="")
        self.note = wrap_label(panel)
        self.note.grid(row=7, column=0, sticky="ew", pady=(12, 0))
        self.show_check = show

    def _text_panel(self, panel):
        bar = self._row(panel, 0)
        self._caption(label(bar, bold=True, px=19), "文字校对", "Text review").pack(side="left")
        self._action(bar, "paste_text", "粘贴文字", "Paste text", self.paste_text).pack(side="right")
        self._action(bar, "sample", "试用示例", "Example",
                     lambda: self.replace_text(EXAMPLE)).pack(side="right", padx=8)
        self._action(bar, "import", "导入", "Import", self.import_text).pack(side="right")
        bar = self._row(panel, 1, (12, 10))
        self.view = _combo(bar, 17)
        self.view.pack(side="left")
        self.view.bind("<<ComboboxSelected>>", lambda _: self.change_view())
        self._action(bar, "undo", "撤销", "Undo", self.undo, padding=(9, 4)).pack(side="right")
        self._action(bar, "copy", "复制", "Copy", self.copy_text,
                     padding=(9, 4)).pack(side="right", padx=8)
        panel.rowconfigure(2, weight=3, uniform="text")
        area = self._row(panel, 2)
        area.configure(highlightthickness=1, highlightbackground=LINE)
        self.editor = tk.Text(area, wrap="word", undo=True, maxundo=100, width=1, height=1,
                              fg=INK, bg=PAPER, padx=13, pady=10, bd=0, font=(FONT, -16),
                              selectbackground=TEAL, selectforeground=PAPER, exportselection=False,
                              inactiveselectbackground="#A0DEDA", highlightthickness=0)
        scrollbars(area, self.editor)
        self.hint = self._caption(wrap_label(area), "在此粘贴任何 OCR 的识别结果，或从左侧读取图片。",
                                  "Paste text from any OCR tool here, or read an image on the left.")
        self.hint.bind("<Button-1>", lambda _: self.editor.focus_set())
        self.editor.bind("<FocusIn>", lambda _: self.hint.place_forget())
        self.editor.bind("<FocusOut>", lambda _: self._hint())
        self.editor.bind("<<Modified>>", self._modified)
        bar = self._row(panel, 3, (14, 9))
        self.count = label(bar, bold=True, px=15)
        self.count.pack(side="left")
        self._action(bar, "dictionary", "管理词库", "Dictionary", self.dictionary,
                     padding=(9, 6)).pack(side="right")
        self._action(bar, "learn", "记住纠错", "Remember", lambda: self.dictionary(True),
                     padding=(9, 6)).pack(side="right", padx=8)
        self._action(bar, "toggle", "全选 / 清除", "All / none",
                     lambda: self.choices.toggle_all(), padding=(9, 6)).pack(side="right")
        panel.rowconfigure(4, weight=2, uniform="text")
        area = self._row(panel, 4)
        self.choices = Suggestions(area, self.locate)
        scrollbars(area, self.choices)
        self._caption(wrap_label(panel), "选中文字后点「记住纠错」。编号、正负号和单位请对照原图。",
                      "Select a word to remember a correction. Check IDs, signs and units against the image."
                      ).grid(row=5, column=0, sticky="ew", pady=(10, 12))
        bar = self._row(panel, 6)
        self._caption(ttk.Checkbutton(bar, variable=self.basic, command=self.review),
                      "基础词库", "Built-in terms").pack(side="left")
        self._action(bar, "apply", "应用勾选项", "Apply selected", self.apply_selected,
                     "Primary.TButton").pack(side="right")
        self._action(bar, "save_text", "另存文本", "Save text", self.save_text).pack(side="right", padx=8)

    def switch(self):
        self.english = not self.english
        self.translate(self.scale.current())

    def translate(self, index):
        for widget, captions in self.captions.items():
            widget.configure(text=self.t(*captions))
        engine_index = self.engine.current()
        self.engine.configure(values=self.t(
            ("Windows OCR", "RapidOCR", "PaddleOCR · 仅导出", "Tesseract.js · 仅导出", "其他 OCR · 仅导出"),
            ("Windows OCR", "RapidOCR", "PaddleOCR · Export only", "Tesseract.js · Export only", "Other OCR · Export only")))
        self.engine.current(engine_index)
        self.scale.configure(values=self.t(
            ("自动推荐", "原图 · 不处理", "3× 放大 · 标准", "4× 放大 + 锐化", "2× 放大 · 大图", "4× 放大 · 轻锐化"),
            ("Auto (recommended)", "Original image", "3×  Standard", "4×  Sharpen", "2×  Large image", "4×  Light sharpen")))
        self.scale.current(index)
        self.review()
        self.display()
        self.notify("仅保存自定义词条和偏好，不保存图片或识别历史。",
                    "Only saved terms and preferences persist. Images and readings stay in memory.")

    def notify(self, zh, en):
        self.status.configure(text=self.t(zh, en))

    def warn(self, error):
        messagebox.showwarning(TITLE, str(error), parent=self.root.grab_current() or self.root)

    def shortcut(self, name):
        if not self.busy and not self.root.grab_current():
            self.buttons[name].invoke()
        return "break"

    def _schedule_preview(self):
        if self.preview_job:
            self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(30, self._draw)

    def _draw(self):
        self.preview_job = None
        canvas = self.preview
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        x, y = w // 2, h // 2
        pic = self.shown()
        if pic is not None:
            ratio = min(max(1, w - 12) / pic.width, max(1, h - 12) / pic.height)
            size = tuple(max(1, round(n * ratio)) for n in pic.size)
            self.photo = ImageTk.PhotoImage(pic.resize(size, Image.Resampling.LANCZOS), master=canvas)
            canvas.create_image(x, y, image=self.photo)
            return
        if h > 100:
            canvas.create_rectangle(x - 23, y - 43, x + 18, y - 13, outline=TEAL, width=2)
            canvas.create_line(x - 15, y - 50, x + 25, y - 50, x + 25, y - 20, fill=TEAL, width=2)
            canvas.create_oval(x + 4, y - 37, x + 9, y - 32, outline=TEAL, width=2)
            canvas.create_line(x - 23, y - 22, x - 12, y - 33, x, y - 22,
                               x + 6, y - 27, x + 18, y - 16, fill=TEAL, width=2)
        hint = (self.t("拖入截图或打开本地图片", "Drop a screenshot here") if self.has_drop else
                self.t("打开或粘贴本地图片", "Open or paste an image"))
        canvas.create_text(x, y + 14, text=hint, fill=INK, font=(FONT, -17, "bold"))
        canvas.create_text(x, y + 42, text="PNG   /   JPEG   /   BMP   /   TIFF",
                           fill=MUTED, font=(FONT, -13))

    def shown(self):
        return self.processed if self.show.get() and self.processed is not None else self.image

    @property
    def engine_key(self):
        return ENGINES[self.engine.current()]

    def change_engine(self, event=None):
        self.scale.current(MODES.index(self.modes[self.engine_key]))
        self.refresh()

    def _profile(self):
        reader = self.engine_key
        config = (self.python, self.module) if reader == "rapidocr" else self.language.get()
        return reader, self.actual_mode, config

    def _mode_status(self):
        if self.actual_mode is None:
            return ""
        selected = self.modes[self.engine_key]
        preferred = preferred_mode(self.engine_key) if selected == "auto" else selected
        prefix = (self.t("临时降档", "Reduced for size") if self.actual_mode != preferred else
                  self.t("本图", "This image"))
        actual = self.scale.cget("values")[MODES.index(self.actual_mode)]
        return f"{prefix} · {actual}"

    def display(self):
        pic = self.shown()
        ready = self.processed is not None
        self.dimensions.configure(text=self.t("尚未选择图片", "No image selected") if pic is None
                                  else f"{pic.width} × {pic.height} px")
        for widget in (self.buttons["save_image"], self.buttons["copy_image"], self.show_check):
            widget.configure(state="normal" if ready else "disabled")
        self.buttons["zoom"].configure(state="normal" if pic is not None else "disabled")
        self.mode_status.configure(text=self._mode_status())
        self._set_views()
        engine = self.engine_key
        if engine == "windows":
            self.language.grid()
        else:
            self.language.grid_remove()
        if engine in ("windows", "rapidocr"):
            self.buttons["setup"].grid()
        else:
            self.buttons["setup"].grid_remove()
        if engine == "rapidocr":
            note = self.t("使用本机 RapidOCR 3.x，首次使用请先点设置。",
                          "Uses local RapidOCR 3.x. Choose Setup before first use.")
        elif engine == "windows":
            if self.exceeds_reader:
                note = self.t("原图超出 Windows OCR 尺寸上限。请先裁剪，或导出 PNG。",
                              "Too large for Windows OCR. Crop first or save a PNG.")
            elif self.language.get():
                note = self.t("同一引擎分别读取原图和增强图。也可以导出图片。",
                              "Compare both images with the same reader, or export a PNG.")
            else:
                note = self.t("未发现语言包，可切换 RapidOCR 或导入文字。",
                              "No language packs found. Use RapidOCR or import text.")
        else:
            note = self.t("仅准备图片。请导出 PNG，再用自己的 OCR 识别。",
                          "Export only. Save a PNG and open it in your OCR tool.")
        self.note.configure(text=note)
        readable = engine == "rapidocr" or (engine == "windows" and self.language.get() and not self.exceeds_reader)
        self.buttons["read"].configure(state="normal" if ready and readable else "disabled")
        self._schedule_preview()

    def _run(self, job, accept):
        # Never access Tk variables in a worker, even to read a language or mode.
        result = Future()
        self.busy = True
        self.editor.configure(state="disabled")
        self.root.focus_set()
        try:
            self.root.tk.call("tk", "busy", "hold", self.root, "-cursor", "watch")
            blocked = None
        except tk.TclError:
            # Some Tk builds do not provide a busy overlay.
            blocked = [w for w in (*self.buttons.values(), self.scale, self.language, self.view,
                                   self.show_check, self.engine, *self.captions)
                       if isinstance(w, ttk.Widget) and w.instate(["!disabled"])]
            for w in blocked:
                w.state(["disabled"])

        def work():
            try:
                result.set_result(job())
            except Exception as error:
                result.set_exception(error)

        def poll():
            if not result.done():
                self.root.after(30, poll)
                return
            if blocked is None:
                self.root.tk.call("tk", "busy", "forget", self.root)
            else:
                for w in blocked:
                    w.state(["!disabled"])
            self.editor.configure(state="normal")
            self.busy = False
            if result.exception():
                self.notify("处理失败，原有文字已保留。", "Processing failed. The editor is unchanged.")
                self.warn(result.exception())
            else:
                accept(result.result())

        Thread(target=work, daemon=True).start()
        self.root.after(30, poll)

    def open_image(self):
        file = filedialog.askopenfilename(parent=self.root, filetypes=[
            (self.t("图片", "Images"), "*.png *.jpg *.jpeg *.bmp *.tif *.tiff")])
        if file:
            self.load(load_image(file))

    def paste_image(self):
        pic = ImageGrab.grabclipboard()
        if not isinstance(pic, Image.Image):
            raise ValueError(self.t("剪贴板中没有图片。", "No image on the clipboard."))
        self.load(load_image(pic))

    def drop(self, event):
        files = self.root.tk.splitlist(event.data)
        if self.busy or len(files) != 1 or files[0].startswith(("//", "\\\\")):
            return "refuse_drop"
        path = Path(files[0])
        if path.suffix.lower() in {".txt", ".tsv", ".json"}:
            self.replace_text(read_text(path))
        else:
            self.load(load_image(path))
        return "copy"

    def load(self, image):
        if self.busy or (self.ocr and not self.replace_ok()):
            return
        if self.ocr:
            self._set_drafts([""], False)
        self.image = image
        self.show.set(False)
        self.refresh()

    def refresh(self):
        if self.busy:
            return
        image, mode, engine = self.image, MODES[self.scale.current()], self.engine_key
        self.modes[engine] = mode
        self.processed = self.actual_mode = None
        max_side = windows_max_dimension() if engine == "windows" and image is not None else None
        self.exceeds_reader = bool(max_side and max(image.size) > max_side)
        self.display()
        if image is None:
            return

        def done(result):
            self.processed, self.actual_mode = result
            self.display()
            if engine not in ("windows", "rapidocr") or self.exceeds_reader:
                self.notify("可导出 PNG，右侧文字保持不变。",
                            "Ready to save a PNG. The editor is unchanged.")
            elif self.ocr and self.reading_profile != self._profile():
                self.notify("右侧仍为上次读数。点击「识别并对照」重新识别。",
                            "The editor shows the previous reading. Choose Compare to read again.")
            elif self.buttons["read"].instate(["disabled"]):
                self.notify("图片已就绪，可以导出 PNG。", "Image ready. You can save a PNG.")
            else:
                self.notify("图片已就绪。点击「识别并对照」更新右侧文字。",
                            "Image ready. Choose Compare to update the editor.")
        self.notify("正在处理图片…", "Preparing the image…")
        self._run(lambda: _prepare(image, mode, engine, max_side), done)

    def zoom(self):
        if self.shown() is not None:
            return Zoom(self.root, self.shown(), self.t("查看图片", "Image preview"))

    def read(self):
        if self.busy or self.processed is None or self.engine_key not in ("windows", "rapidocr"):
            return
        rapid = self.engine_key == "rapidocr"
        if not rapid and (self.exceeds_reader or not self.language.get()):
            return
        if not self.replace_ok():
            return
        if rapid and not _local_reader(self.python, self.module):
            self.settings()
            return
        if rapid and self.trusted != (self.python, self.module):
            prompt = self.t("允许以下环境在本次会话中处理图片？请仅使用可信的安装和模型。",
                            "Allow this installation to process images during this session? "
                            "Only continue if you trust the environment and its models.")
            if not messagebox.askyesno("RapidOCR", f"{prompt}\n\n{self.python}\n{self.module}",
                                       parent=self.root, default="no"):
                return
            self.trusted = (self.python, self.module)
        frames = [self.image]
        if self.actual_mode != "original":
            frames.append(self.processed)
        params = dict(engine="rapidocr" if rapid else "windows", language=self.language.get(),
                      python=self.python if rapid else None, module=self.module if rapid else None)
        self.notify("正在本机识别…", "Reading locally…")
        self._run(lambda: read_images(frames, **params), self._read_done)

    def _read_done(self, texts):
        self._set_drafts(texts, True)
        if len(texts) == 1:
            self.notify("已读取原图。", "Original image read.")
        elif texts[0] == texts[1]:
            self.notify("两次读数一致。", "The readings match.")
        else:
            self.notify("两次读数有差异，请切换读数并对照原图。",
                        "Readings differ. Switch between them to check against the image.")

    def destination(self, name, parent=None):
        ext = Path(name).suffix
        file = filedialog.asksaveasfilename(parent=parent or self.root, initialfile=name,
                                            defaultextension=ext, confirmoverwrite=False,
                                            filetypes=[(ext[1:].upper(), "*" + ext)])
        if not file:
            return None
        if os.path.lexists(file):
            raise FileExistsError(self.t("为保护原件，请使用新文件名。",
                                         "Use a new file name to preserve the original."))
        return Path(file)

    def save_image(self):
        file = self.destination("enhanced.png")
        if file:
            save_png(self.processed, file)
            self.notify("已导出 PNG。", "PNG saved.")

    def copy_image(self):
        copy_image(self.processed)
        self.notify("已复制所选模式的图片，可粘贴到其他 OCR。",
                    "Image copied. Paste it into your preferred OCR tool.")

    def import_text(self):
        file = filedialog.askopenfilename(parent=self.root, filetypes=[("OCR", "*.txt *.json *.tsv")])
        if file:
            self.replace_text(read_text(file))

    def paste_text(self):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            raise ValueError(self.t("剪贴板中没有文字。", "No text on the clipboard.")) from None
        self.replace_text(text)

    def copy_text(self):
        if self.text():
            self.root.clipboard_clear()
            self.root.clipboard_append(self.text())
            self.notify("已复制编辑区文字。", "Text copied.")

    def save_text(self):
        file = self.destination("reviewed.txt")
        if file:
            with file.open("x", encoding="utf-8-sig") as stream:
                stream.write(self.text())
            self.editor.edit_modified(False)
            self.dirty[self.index] = False
            self.notify("已保存当前草稿。", "Current draft saved.")

    def text(self):
        return self.editor.get("1.0", "end-1c")

    def replace_ok(self):
        self._snapshot()
        if not any(dirty and text for dirty, text in zip(self.dirty, self.drafts)):
            return True
        return messagebox.askyesno(TITLE, self.t("放弃所有未保存的文字（含另一份草稿）？",
                                                "Discard all unsaved text, including the other draft?"),
                                   default="no", parent=self.root)

    def replace_text(self, text):
        if self.replace_ok():
            self._set_drafts([text], False)
            self.notify("已载入文字，勾选建议后再应用。", "Text loaded. Select suggestions before applying them.")

    def _set_drafts(self, texts, ocr):
        self.ocr = ocr
        self.reading_profile = self._profile() if ocr else None
        self.drafts = [s.replace("\r\n", "\n").replace("\r", "\n") for s in texts]
        self.dirty = [bool(s) and not ocr for s in self.drafts]
        self.index = len(texts) - 1
        self._set_views()
        self._fill()

    def _set_views(self):
        views = [self.t("外部文字", "Pasted text")]
        if self.ocr:
            if self.reading_profile != self._profile():
                views = [self.t("上次 · 原图读数", "Prior · Original"), self.t("上次 · 增强读数", "Prior · Enhanced")]
            else:
                views = [self.t("原图读数", "Original OCR"), self.t("增强读数", "Enhanced OCR")]
        self.view.configure(values=views[:len(self.drafts)],
                            state="readonly" if len(self.drafts) == 2 else "disabled")
        self.view.current(self.index)

    def _snapshot(self):
        self.drafts[self.index] = self.text()
        if self.editor.edit_modified():
            self.dirty[self.index] = True

    def change_view(self):
        self._snapshot()
        self.index = self.view.current()
        self._fill()
        self.notify("切换时保留两份草稿，请分别保存。", "Both drafts are retained. Save each one separately.")

    def _fill(self):
        self.editor.replace("1.0", "end-1c", self.drafts[self.index])
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.mark_set("insert", "1.0")
        self.editor.see("1.0")
        self.review()

    def _hint(self):
        if self.editor.compare("end-1c", "==", "1.0") and self.root.focus_get() != self.editor:
            self.hint.place(x=14, y=11, relwidth=1, width=-46)
        else:
            self.hint.place_forget()

    def _modified(self, _):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self.dirty[self.index] = True
        self._hint()
        if self.review_job:
            self.root.after_cancel(self.review_job)
        self.review_job = self.root.after(100, self.review)
        self.choices.populate([], "")
        for name in ("toggle", "apply"):
            self.buttons[name].configure(state="disabled")

    def review(self):
        if self.review_job:
            self.root.after_cancel(self.review_job)
            self.review_job = None
        text = self.text()
        found = self.words.find(text, basic=self.basic.get())
        count = str(len(found)) + ("+" if len(found) == 200 else "")
        self.count.configure(text=self.t("校对建议  ", "Suggestions  ") + count)
        placeholder = (self.t("没有匹配的词条，仍请人工核对。", "No matching terms. Check the text manually.")
                       if text else self.t("在这里逐项确认建议，原文不会自动改写。",
                                           "Review suggestions here before applying changes."))
        self.choices.populate(found, placeholder)
        for name in ("toggle", "apply"):
            self.buttons[name].configure(state="normal" if found else "disabled")
        self._hint()

    def locate(self, item):
        start = f"1.0+{item.start}c"
        self.editor.tag_remove("sel", "1.0", "end")
        self.editor.tag_add("sel", start, f"{start}+{len(item.source)}c")
        self.editor.see(start)

    def apply_selected(self):
        if not self.choices.checked:
            self.notify("先勾选需要的建议。", "Select suggestions to apply.")
            return
        selected = [self.choices.items[i] for i in sorted(self.choices.checked)]
        updated = apply(self.text(), selected)
        self.editor.edit_separator()
        self.editor.replace("1.0", "end-1c", updated)
        self.editor.edit_separator()
        self.editor.mark_set("insert", "1.0")
        self._modified(None)
        self.review()
        self.notify("已应用勾选项，可撤销。", "Selection applied. Undo is available.")

    def undo(self):
        try:
            self.editor.edit_undo()
        except tk.TclError:
            return
        self._modified(None)
        self.review()

    def settings(self):
        dialog = tk.Toplevel(self.root, bg=PAPER, padx=22, pady=20)
        dialog.transient(self.root)
        dialog.title("RapidOCR 3.x")
        label(dialog, self.t(
            "请选择可信的本机 Python 环境。识别时，图片会交给该环境处理。请先确认已安装 RapidOCR 3.x 和本地模型。",
            "Choose a trusted local Python environment with RapidOCR 3.x and its models installed. "
            "This environment will receive your images."), wraplength=540).pack(fill="x")

        def field(title, initial, pattern):
            label(dialog, title, px=13, color=MUTED).pack(fill="x", pady=(16, 5))
            row = tk.Frame(dialog, bg=PAPER)
            row.pack(fill="x")
            entry = ttk.Entry(row, font=(FONT, -14))
            entry.insert(0, initial)
            entry.pack(side="left", fill="x", expand=True, ipady=5)

            def browse():
                path = filedialog.askopenfilename(parent=dialog, filetypes=[(pattern, pattern)])
                if path:
                    entry.delete(0, "end")
                    entry.insert(0, path)
            _button(row, browse, self.t("浏览", "Browse")).pack(side="right", padx=(8, 0))
            return entry

        exe = field("Python 3", self.python, "python.exe" if os.name == "nt" else "python*")
        lib = field(self.t("可选 · 独立安装目录中的 rapidocr/__init__.py",
                           "Optional · rapidocr/__init__.py in a separate package folder"),
                    self.module, "__init__.py")

        def save():
            python, module = exe.get().strip(), lib.get().strip()
            if not _local_reader(python, module):
                raise ValueError(self.t("请选择有效的本机路径。", "Choose valid local paths."))
            self.python, self.module = python, module
            self.trusted = None
            self.engine.current(1)
            dialog.destroy()
            self.change_engine()

        _button(dialog, save, self.t("保存并选择 RapidOCR", "Save and select RapidOCR"),
                "Primary.TButton", name="save").pack(fill="x", pady=(18, 0))
        center(dialog, self.root, 600, 325)
        return dialog

    def dictionary(self, learn=False):
        pending = self.words.clone()
        dialog = tk.Toplevel(self.root, bg=PAPER, padx=20, pady=18)
        dialog.transient(self.root)
        dialog.title(self.t("本地词库", "Local dictionary"))
        dialog.minsize(530, 400)
        label(dialog, self.t("记住纠错", "Remember a correction"), bold=True, px=19).pack(fill="x")
        wrap_label(dialog, text=self.t("原词 → 正确写法。只做精确匹配，不自动替换。词条保存在本机。",
                                       "Observed text → correction. Exact matches only. Entries stay on this computer.")
                   ).pack(fill="x", pady=(8, 12))
        row = tk.Frame(dialog, bg=PAPER)
        row.pack(fill="x")
        src, dst = (ttk.Entry(row, font=(FONT, -14), width=16, name=name)
                    for name in ("source", "target"))
        if learn and self.editor.tag_ranges("sel"):
            selected = self.editor.get("sel.first", "sel.last").strip()
            if len(selected) <= 48:
                src.insert(0, selected)
        src.pack(side="left", fill="x", expand=True, ipady=5)
        label(row, "   →   ").pack(side="left")
        dst.pack(side="left", fill="x", expand=True, ipady=5)
        bottom = tk.Frame(dialog, bg=PAPER)
        bottom.pack(side="bottom", fill="x")
        wrap_label(dialog, text=self.t("使用 UTF-8 TSV 文件，每行一个词对，以制表符分隔。",
                                       "Use UTF-8 TSV files with one tab-separated pair per line.")
                   ).pack(side="bottom", fill="x", pady=(0, 12))
        box = tk.Frame(dialog, bg=PAPER)
        box.pack(fill="both", expand=True, pady=12)
        terms = tk.Listbox(box, name="terms", font=(FONT, -15), bg="#F6F9FA", fg=INK, bd=0,
                           selectbackground=TEAL, selectforeground=PAPER, exportselection=False)
        scrollbars(box, terms, horizontal=True)
        keys = []

        def refresh():
            keys[:] = sorted(pending.pairs)
            terms.delete(0, "end")
            for key in keys:
                terms.insert("end", f"{key}    →    {pending.pairs[key]}")

        def add():
            a, b = src.get().strip(), dst.get().strip()
            if a in pending.pairs and pending.pairs[a] != b:
                if not messagebox.askyesno(dialog.title(), self.t("更新已有词条？", "Update this entry?"),
                                           parent=dialog, default="no"):
                    return False
            pending.add(a, b)
            refresh()
            src.delete(0, "end")
            dst.delete(0, "end")
            src.focus_set()
            return True

        def remove():
            if terms.curselection():
                pending.forget(keys[terms.curselection()[0]])
                refresh()

        def load():
            file = filedialog.askopenfilename(parent=dialog, filetypes=[("TSV", "*.tsv *.txt")])
            if file:
                pending.import_tsv(file)
                refresh()

        def export():
            file = self.destination("terms.tsv", dialog)
            if file:
                # Keep the same TSV encoding as Words.save, but never replace an export.
                with tempfile.TemporaryDirectory() as tmp:
                    staged = Path(tmp) / "terms.tsv"
                    pending.save(staged)
                    with file.open("xb") as output:
                        output.write(staged.read_bytes())

        def save():
            if (src.get().strip() or dst.get().strip()) and not add():
                return
            if self.stamp != self._stamp():
                raise OSError(self.t("词库已被其他窗口修改，请重启后再试。",
                                     "The dictionary changed elsewhere. Reopen the app first."))
            pending.save(self.terms)
            self.words, self.stamp = pending, self._stamp()
            dialog.destroy()
            self.review()
            n = len(pending.pairs)
            self.notify(f"词库已保存，共 {n} 条。", f"Dictionary saved with {n} entries.")

        _button(row, add, self.t("加入", "Add"), name="add").pack(side="left", padx=(8, 0))
        for name, caption, fn in (("remove", self.t("删除", "Delete"), remove),
                                  ("import", self.t("导入", "Import"), load),
                                  ("export", self.t("导出", "Export"), export)):
            _button(bottom, fn, caption, name=name).pack(side="left", padx=(0, 6))
        _button(bottom, save, self.t("保存词库", "Save"), "Primary.TButton", name="save").pack(side="right")
        _button(bottom, dialog.destroy, self.t("取消", "Cancel"), name="cancel").pack(side="right", padx=6)
        refresh()
        center(dialog, self.root, 575, 540)
        (dst if src.get() else src).focus_set()
        return dialog

    def save_settings(self):
        prefs = dict(ui="en" if self.english else "zh", language=self.language.get(),
                     modes=self.modes, basic=self.basic.get(), engine=self.engine_key,
                     python=self.python, module=self.module)
        self.home.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.home, mode="w", encoding="utf-8", delete=False) as f:
            json.dump(prefs, f, ensure_ascii=False, indent=2)
        try:
            os.replace(f.name, self.settings_file)
        finally:
            Path(f.name).unlink(missing_ok=True)

    def close(self):
        if self.busy or not self.replace_ok():
            return
        try:
            self.save_settings()
        except OSError as error:
            self.warn(error)
        self.root.destroy()


def main():
    root = create_root()
    try:
        Desktop(root)
    except Exception as error:
        root.withdraw()
        messagebox.showerror(TITLE, str(error), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
