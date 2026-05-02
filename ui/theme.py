from __future__ import annotations
from dataclasses import dataclass
from tkinter import ttk

@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    panel: str
    panel2: str
    border: str
    text: str
    muted: str
    accent: str
    danger: str
    warn: str
    mono_font: tuple
    ui_font: tuple
    title_font: tuple

HACKER = Theme(
    name="Hacker Green",
    bg="#0b0f0d",
    panel="#0f1713",
    panel2="#101c16",
    border="#1f3a2e",
    text="#c8ffd6",
    muted="#7bdc9b",
    accent="#1aff7a",
    danger="#ff4d6d",
    warn="#ffd166",
    mono_font=("Cascadia Mono", 13),           # BIG + sharp
    ui_font=("Segoe UI", 13),
    title_font=("Segoe UI Semibold", 18),
)

DARK = Theme(
    name="Dark",
    bg="#0f1115",
    panel="#171a21",
    panel2="#1b2030",
    border="#2a3142",
    text="#e6eaf2",
    muted="#a9b1c6",
    accent="#7aa2f7",
    danger="#ff5a7a",
    warn="#ffd166",
    mono_font=("Cascadia Mono", 13),
    ui_font=("Segoe UI", 13),
    title_font=("Segoe UI Semibold", 18),
)

def apply_theme(root, t: Theme) -> None:
    root.configure(bg=t.bg)
    style = ttk.Style(root)

    # clam gives best control
    if "clam" in style.theme_names():
        style.theme_use("clam")

    # Base
    style.configure(".", font=t.ui_font, background=t.bg, foreground=t.text)
    style.configure("TFrame", background=t.bg)
    style.configure("Card.TFrame", background=t.panel, relief="flat")
    style.configure("SubCard.TFrame", background=t.panel2, relief="flat")

    style.configure("TLabel", background=t.bg, foreground=t.text)
    style.configure("Title.TLabel", font=t.title_font, foreground=t.accent, background=t.bg)
    style.configure("Subtitle.TLabel", foreground=t.muted, background=t.bg)
    style.configure("Status.TLabel", foreground=t.muted, background=t.bg)

    # Labelframe
    style.configure("TLabelframe", background=t.bg, bordercolor=t.border, relief="solid")
    style.configure("TLabelframe.Label", background=t.bg, foreground=t.accent, font=("Segoe UI Semibold", 11))

    # Inputs
    style.configure("TEntry", fieldbackground=t.panel2, background=t.panel2, foreground=t.text, bordercolor=t.border)
    style.configure("TCombobox", fieldbackground=t.panel2, background=t.panel2, foreground=t.text, bordercolor=t.border)
    style.map("TCombobox",
              fieldbackground=[("readonly", t.panel2)],
              foreground=[("readonly", t.text)],
              background=[("readonly", t.panel2)])

    # Buttons
    style.configure("TButton", padding=(12, 8), background=t.panel2, foreground=t.text, bordercolor=t.border)
    style.map("TButton",
              background=[("active", t.panel), ("pressed", t.panel)],
              foreground=[("active", t.accent)])

    style.configure("Primary.TButton", padding=(14, 9), background=t.accent, foreground="#001a0b")
    style.map("Primary.TButton",
              background=[("active", t.accent), ("pressed", t.accent)],
              foreground=[("active", "#001a0b")])

    style.configure("Danger.TButton", padding=(12, 8), background=t.danger, foreground="#1a0008")
    style.map("Danger.TButton",
              background=[("active", t.danger), ("pressed", t.danger)])

    style.configure("TSeparator", background=t.border)
