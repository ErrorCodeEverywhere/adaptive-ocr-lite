"""Small Tk views for reviewing corrections and inspecting an image."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
import sys

from PIL import Image, ImageTk

INK, MUTED, TEAL = "#183044", "#50697D", "#08766F"
PAPER, BG, LINE = "#FFFFFF", "#F0F4F6", "#CFDEE5"
FONT = {"win32": "Microsoft YaHei UI", "darwin": "PingFang SC"}.get(sys.platform, "sans-serif")


def style_window(root):
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure(".", font=(FONT, -14), background=PAPER, foreground=INK)
    style.configure("TButton", padding=(11, 7), anchor="center", width=0, borderwidth=1,
                    bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER, relief="raised")
    style.map("TButton", background=[("active", "#EAF6F5")],
              foreground=[("disabled", "#899AA6")], bordercolor=[("active", TEAL)])
    for name, fill, hover, edge in (("Primary", TEAL, "#05645E", TEAL),
                                    ("Header", "#254359", "#31566B", "#476276")):
        kind = name + ".TButton"
        style.configure(kind, foreground=PAPER, background=fill, bordercolor=edge,
                        lightcolor=fill, darkcolor=fill, font=(FONT, -14, "bold"))
        style.map(kind, foreground=[("disabled", "#F6FCFB")],
                  background=[("disabled", "#89B8B4"), ("active", hover)])
    style.configure("TCombobox", padding=(6, 5), bordercolor=LINE, arrowcolor=INK)
    style.map("TCombobox", fieldbackground=[("readonly", "#F6F9FA")],
              selectbackground=[("readonly", "#F6F9FA")], selectforeground=[("readonly", INK)])
    style.configure("TCheckbutton", indicatorbackground=PAPER, indicatorforeground=TEAL)
    style.map("TCheckbutton", background=[("active", PAPER)])
    for direction in ("Vertical", "Horizontal"):
        style.configure(direction + ".TScrollbar", troughcolor="#F4F7F8", background="#CBD9E0",
                        arrowsize=13, borderwidth=0, gripcount=0, arrowcolor=MUTED,
                        lightcolor="#CBD9E0", darkcolor="#CBD9E0", bordercolor="#CBD9E0")
    root.option_add("*TCombobox*Listbox.font", (FONT, -14))


def label(parent, text="", *, px=14, color=INK, bold=False, **attrs):
    return tk.Label(parent, text=text, font=(FONT, -px, "bold" if bold else "normal"),
                    bg=parent["bg"], fg=color, anchor="w", justify="left",
                    borderwidth=0, padx=0, pady=0, **attrs)


def wrap_label(parent, **attrs):
    widget = label(parent, color=MUTED, px=13, **attrs)
    widget.bind("<Configure>", lambda e: widget.configure(wraplength=max(1, e.width - 2)))
    return widget


def center(dialog, owner, width, height):
    dialog.update_idletasks()
    w = min(width, owner.winfo_screenwidth())
    h = min(height, owner.winfo_screenheight() - 56)
    x = owner.winfo_rootx() + (owner.winfo_width() - w) // 2
    y = owner.winfo_rooty() + (owner.winfo_height() - h) // 2
    dialog.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")
    dialog.grab_set()
    dialog.bind("<Escape>", lambda _: dialog.destroy())


def scrollbars(parent, target, horizontal=False):
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)
    target.grid(row=0, column=0, sticky="nsew")
    bar = ttk.Scrollbar(parent, orient="vertical", command=target.yview)
    bar.grid(row=0, column=1, sticky="ns")
    target.configure(yscrollcommand=bar.set)
    if horizontal:
        bar = ttk.Scrollbar(parent, orient="horizontal", command=target.xview)
        bar.grid(row=1, column=0, sticky="ew")
        target.configure(xscrollcommand=bar.set)


class Suggestions(tk.Canvas):
    """Display a check mark, the proposed edit and its original context."""

    row_height = 50

    def __init__(self, parent, locate):
        super().__init__(parent, bg="#F6F9FA", highlightthickness=0, width=1, height=1,
                         takefocus=True, yscrollincrement=self.row_height, cursor="hand2")
        self.locate = locate
        self.items = []
        self.checked = set()
        self.current = -1
        self.bind("<Configure>", lambda _: self.draw())
        self.bind("<Button-1>", self.click)
        self.bind("<MouseWheel>", lambda e: self.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.bind("<Button-4>", lambda _: self.yview_scroll(-1, "units"))
        self.bind("<Button-5>", lambda _: self.yview_scroll(1, "units"))
        self.bind("<Down>", lambda _: self.move_to(self.current + 1))
        self.bind("<Up>", lambda _: self.move_to(self.current - 1))
        self.bind("<space>", lambda _: self.toggle(max(0, self.current)))

    def populate(self, items, placeholder):
        self.items = items
        self.placeholder = placeholder
        self.checked.clear()
        self.current = -1
        self.yview_moveto(0)
        self.draw()

    def draw(self):
        self.delete("all")
        w = max(1, self.winfo_width())
        self.configure(scrollregion=(0, 0, w, len(self.items) * self.row_height))
        if not self.items:
            self.create_text(w // 2, 24, text=getattr(self, "placeholder", ""),
                             width=max(w - 28, 1), fill=MUTED, font=(FONT, -13), justify="center")
            return
        for i, item in enumerate(self.items):
            y = i * self.row_height
            mark = "   ★" if item.personal else ""
            caption = f"{item.source}   →   {item.target}{mark}"
            self.create_text(40, y + 16, text=caption, fill="#075F59", anchor="w",
                             font=(FONT, -14, "bold"))
            self.create_text(40, y + 35, text=item.context, fill=MUTED, anchor="w",
                             font=(FONT, -12))
            self.mark(i)

    def mark(self, i):
        y = i * self.row_height + 25
        tag = "check" + str(i)
        self.delete(tag)
        self.create_rectangle(13, y - 7, 27, y + 7, fill=TEAL if i in self.checked else PAPER,
                              outline=TEAL if i in self.checked else "#718493", tags=tag)
        if i in self.checked:
            self.create_line(16, y, 19, y + 4, 25, y - 4, width=2, fill=PAPER, tags=tag)

    def move_to(self, i):
        if not self.items:
            return
        self.current = i = min(len(self.items) - 1, max(0, i))
        top = self.canvasy(0)
        y = i * self.row_height
        if y < top or y + self.row_height > top + self.winfo_height():
            self.yview_moveto(i / len(self.items))
        self.delete("current_row")
        self.create_rectangle(0, y, self.winfo_width(), y + self.row_height,
                              fill="#DFEFEE", outline="", tags="current_row")
        self.tag_lower("current_row")
        self.locate(self.items[i])

    def toggle(self, i):
        if 0 <= i < len(self.items):
            self.move_to(i)
            self.checked.symmetric_difference_update({i})
            self.mark(i)

    def click(self, event):
        self.focus_set()
        self.toggle(int(self.canvasy(event.y) // self.row_height))

    def toggle_all(self):
        self.checked = set() if len(self.checked) == len(self.items) else set(range(len(self.items)))
        self.draw()


class Zoom:
    """Render just the visible crop. A full 800% image may exceed a gigabyte."""

    def __init__(self, owner, image, title):
        self.image, self.title = image, title
        self.window = tk.Toplevel(owner, bg=PAPER)
        self.window.transient(owner)
        self.slider = tk.Scale(self.window, from_=25, to=800, resolution=25,
                               orient="horizontal", bg=PAPER, fg=INK, highlightthickness=0)
        self.slider.set(100)
        self.slider.pack(fill="x", padx=16, pady=8)
        area = tk.Frame(self.window, bg=BG)
        area.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(area, bg=BG, highlightthickness=0)
        scrollbars(area, self.canvas, True)
        self.pending = None
        for axis in ("x", "y"):
            callback = self.canvas.cget(axis + "scrollcommand")

            def changed(first, last, command=callback):
                self.canvas.tk.call(command, first, last)
                self.schedule()
            self.canvas.configure(**{axis + "scrollcommand": changed})
        self.canvas.bind("<Configure>", lambda _: self.schedule())
        self.canvas.bind("<Destroy>", self.cancel)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))
        self.slider.configure(command=self.resize)
        self.resize("100")
        center(self.window, owner, int(owner.winfo_width() * .91), int(owner.winfo_height() * .9))

    def resize(self, percent):
        self.scale = float(percent) / 100
        self.window.title(f"{self.title}   {percent}%")
        self.canvas.configure(scrollregion=(0, 0, round(self.image.width * self.scale),
                                            round(self.image.height * self.scale)))
        self.schedule()

    def schedule(self):
        if self.pending is None:
            self.pending = self.canvas.after_idle(self.draw)

    def cancel(self, _):
        if self.pending:
            self.canvas.after_cancel(self.pending)

    def draw(self):
        self.pending = None
        c, f = self.canvas, self.scale
        left, top = max(0, int(c.canvasx(0))), max(0, int(c.canvasy(0)))
        right = min(left + c.winfo_width(), int(self.image.width * f))
        bottom = min(top + c.winfo_height(), int(self.image.height * f))
        if right <= left or bottom <= top:
            return
        crop = self.image.resize((right - left, bottom - top), Image.Resampling.BICUBIC,
                                 box=(left / f, top / f, right / f, bottom / f))
        self.photo = ImageTk.PhotoImage(crop, master=c)
        c.delete("all")
        c.create_image(left, top, anchor="nw", image=self.photo)
