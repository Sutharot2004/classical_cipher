from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox

from .theme import Theme


def pick_mono_font(theme: Theme) -> tuple[str, int]:
    """
    Pick a mono font that exists on the machine.
    Prefer theme.mono_font[0], fallback to Consolas.
    """
    preferred, size = theme.mono_font
    try:
        families = set(tkfont.families())
    except Exception:
        families = set()
    if preferred in families:
        return (preferred, size)
    return ("Consolas", size)


class TextArea(ttk.Frame):
    def __init__(self, parent, title: str, subtitle: str, theme: Theme):
        super().__init__(parent, style="Card.TFrame")
        self.theme = theme
        self._mono = pick_mono_font(theme)

        head = ttk.Frame(self, style="Card.TFrame")
        head.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Label(head, text=title, style="Subtitle.TLabel").pack(side="left")
        ttk.Label(head, text=subtitle, style="Subtitle.TLabel").pack(side="left", padx=(8, 0))

        body = ttk.Frame(self, style="Card.TFrame")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.text = tk.Text(
            body,
            wrap="word",
            undo=True,
            padx=12, pady=12,
            bg=theme.panel2,
            fg=theme.text,
            insertbackground=theme.accent,
            selectbackground=theme.accent,
            selectforeground="#001a0b",
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme.border,
            highlightcolor=theme.accent,
            font=self._mono,
        )
        self.text.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="left", fill="y", padx=(8, 0))

    def apply_theme(self, theme: Theme) -> None:
        self.theme = theme
        self._mono = pick_mono_font(theme)
        self.text.configure(
            bg=theme.panel2,
            fg=theme.text,
            insertbackground=theme.accent,
            selectbackground=theme.accent,
            selectforeground="#001a0b",
            highlightbackground=theme.border,
            highlightcolor=theme.accent,
            font=self._mono,
        )
        
    def set_font(self, font_tuple) -> None:
        self.text.configure(font=font_tuple)

    def get(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set(self, value: str) -> None:
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)

    def clear(self) -> None:
        self.text.delete("1.0", "end")


def copy_to_clipboard(root: tk.Tk, text: str) -> None:
    root.clipboard_clear()
    root.clipboard_append(text)


def load_text_file(parent) -> str | None:
    path = filedialog.askopenfilename(
        parent=parent,
        title="Load text file",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )
    if not path:
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        messagebox.showerror("Load error", str(e))
        return None


def save_text_file(parent, content: str) -> None:
    path = filedialog.asksaveasfilename(
        parent=parent,
        title="Save text file",
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        messagebox.showerror("Save error", str(e))
