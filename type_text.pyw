"""
מקליד טקסט לחלון שבמיקוד, דרך SendInput של Windows (מצב Unicode).
שימושי כשהעתקה בין מחשב למחשב חסומה בחיבור מרוחק: מריצים מקומית, מדביקים טקסט,
לוחצים "הקלד", וממקדים את התיבה המרוחקת לפני שההקלדה מתחילה.

מקליד למקום שבו הסמן נמצא, בדיוק כמו מקלדת. אין תלות בחבילות חיצוניות (tkinter + ctypes בלבד).
עצירה בכל רגע: מקש Esc.
"""

import ctypes
import threading
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk

user32 = ctypes.WinDLL("user32", use_last_error=True)

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
VK_TAB = 0x09
VK_ESCAPE = 0x1B

# קודי מקשים פיזיים: זהים בכל פריסת מקלדת, בניגוד ל-keysym שמשתנה בעברית.
CTRL_SHORTCUTS = {
    0x41: "<<SelectAll>>",  # A
    0x43: "<<Copy>>",  # C
    0x56: "<<Paste>>",  # V
    0x58: "<<Cut>>",  # X
    0x5A: "<<Undo>>",  # Z
}
ALT_MASK = 0x20000

PUL = ctypes.POINTER(ctypes.c_ulong)


class KeyBdInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]


class HardwareInput(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_short),
        ("wParamH", ctypes.c_ushort),
    ]


class InputUnion(ctypes.Union):
    _fields_ = [("ki", KeyBdInput), ("mi", MouseInput), ("hi", HardwareInput)]


class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", InputUnion)]


def _send(wVk, wScan, dwFlags):
    extra = ctypes.c_ulong(0)
    union = InputUnion(ki=KeyBdInput(wVk, wScan, dwFlags, 0, ctypes.pointer(extra)))
    inp = Input(INPUT_KEYBOARD, union)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def _press_vk(vk):
    _send(vk, 0, 0)
    _send(vk, 0, KEYEVENTF_KEYUP)


def _type_char(ch):
    """מקליד תו בודד. שובר תווים מחוץ ל-BMP (אימוג'י) לזוגות surrogate."""
    for i in range(0, len(ch.encode("utf-16-le")), 2):
        pair = ch.encode("utf-16-le")[i : i + 2]
        code = pair[0] | (pair[1] << 8)
        _send(0, code, KEYEVENTF_UNICODE)
        _send(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)


def _esc_pressed():
    # הביט הגבוה דולק כשהמקש לחוץ כרגע; עובד גם כשהחלון לא במיקוד.
    return user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000 != 0


class App:
    def __init__(self, root):
        self.root = root
        self.typing = False
        root.title("הקלדת טקסט לחלון מרוחק")
        root.geometry("560x460")
        root.attributes("-topmost", True)

        pad = {"padx": 10, "pady": 6}

        ttk.Label(root, text="הדבק כאן את הטקסט להקלדה:").pack(anchor="e", **pad)

        self.text = tk.Text(root, height=12, wrap="word", font=("Segoe UI", 11), undo=True)
        self.text.pack(fill="both", expand=True, padx=10)
        self.text.focus_set()
        self.text.bind("<Control-KeyPress>", self._on_ctrl_key)
        self.text.bind("<Button-3>", self._show_menu)

        self.menu = tk.Menu(root, tearoff=0)
        for label, event in (
            ("הדבק", "<<Paste>>"),
            ("העתק", "<<Copy>>"),
            ("גזור", "<<Cut>>"),
            ("בחר הכל", "<<SelectAll>>"),
        ):
            self.menu.add_command(label=label, command=lambda e=event: self.text.event_generate(e))

        row = ttk.Frame(root)
        row.pack(fill="x", **pad)

        ttk.Label(row, text="שניות המתנה לפני הקלדה:").pack(side="right")
        self.countdown = tk.IntVar(value=4)
        ttk.Spinbox(row, from_=1, to=20, width=4, textvariable=self.countdown).pack(side="right", padx=6)

        ttk.Label(row, text="   השהיה בין תווים (מ\"ש):").pack(side="right")
        self.delay = tk.IntVar(value=8)
        ttk.Spinbox(row, from_=0, to=200, width=5, textvariable=self.delay).pack(side="right", padx=6)

        self.newline_as_enter = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            root, text="שורה חדשה = מקש Enter (בטל אם Enter שולח את הטופס)", variable=self.newline_as_enter
        ).pack(anchor="e", padx=10)

        btns = ttk.Frame(root)
        btns.pack(fill="x", **pad)
        self.start_btn = ttk.Button(btns, text="הקלד", command=self.start)
        self.start_btn.pack(side="right")
        ttk.Button(btns, text="עצור (Esc)", command=self.stop).pack(side="right", padx=6)

        ttk.Button(btns, text="הדבק מהלוח", command=self.paste).pack(side="left")
        ttk.Button(btns, text="נקה", command=self.clear).pack(side="left", padx=6)

        self.status = ttk.Label(root, text="מוכן. לחץ 'הקלד', ואז לחץ על התיבה המרוחקת.", foreground="#555")
        self.status.pack(anchor="e", padx=10, pady=(0, 10))

    def set_status(self, msg, color="#555"):
        self.root.after(0, lambda: self.status.config(text=msg, foreground=color))

    def _on_ctrl_key(self, event):
        """מפעיל Ctrl+A/C/V/X/Z לפי המקש הפיזי, כדי שיעבדו גם כשהמקלדת בעברית."""
        if event.state & ALT_MASK:
            return None
        action = CTRL_SHORTCUTS.get(event.keycode)
        # כשה-keysym הוא אות לטינית, tkinter מטפל בקיצור בעצמו.
        if action is None or event.keysym.lower() in ("a", "c", "v", "x", "z"):
            return None
        self.text.event_generate(action)
        return "break"

    def _show_menu(self, event):
        self.text.focus_set()
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def paste(self):
        try:
            self.root.clipboard_get()
        except tk.TclError:
            self.set_status("אין טקסט בלוח.", "#b00")
            return
        self.text.focus_set()
        self.text.event_generate("<<Paste>>")

    def clear(self):
        self.text.delete("1.0", "end")
        self.text.focus_set()

    def start(self):
        if self.typing:
            return
        content = self.text.get("1.0", "end-1c")
        if not content:
            self.set_status("אין טקסט להקלדה.", "#b00")
            return
        self.typing = True
        self.start_btn.config(state="disabled")
        threading.Thread(target=self._run, args=(content,), daemon=True).start()

    def stop(self):
        self.typing = False

    def _run(self, content):
        for remaining in range(self.countdown.get(), 0, -1):
            if not self.typing:
                return self._done("בוטל.")
            self.set_status(f"מתחיל בעוד {remaining}... לחץ עכשיו על התיבה המרוחקת.", "#b06")
            time.sleep(1)

        delay = max(self.delay.get(), 0) / 1000.0
        newline_enter = self.newline_as_enter.get()
        total = len(content)

        for i, ch in enumerate(content):
            if not self.typing or _esc_pressed():
                return self._done(f"נעצר אחרי {i} מתוך {total} תווים.", "#b00")
            if ch == "\r":
                continue
            if ch == "\n" and newline_enter:
                _press_vk(VK_RETURN)
            elif ch == "\t":
                _press_vk(VK_TAB)
            else:
                _type_char(ch)
            if delay:
                time.sleep(delay)
            if i % 25 == 0:
                self.set_status(f"מקליד... {i}/{total}", "#06c")

        self._done(f"הושלם: {total} תווים.", "#070")

    def _done(self, msg, color="#070"):
        self.typing = False
        self.set_status(msg, color)
        self.root.after(0, lambda: self.start_btn.config(state="normal"))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
