from __future__ import annotations

import os
import secrets
import string
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from crypto.ciphers import (
    BitTranspositionCipher,
    CaesarCipher,
    PigpenCipher,
    VernamOTPCipher,
    VigenereCipher,
    XORCipher,
)
from crypto.utils import parse_pattern_text

from .history import HistoryItem, HistoryStore, make_preview
from .pigpen_view import PigpenCanvas
from .theme import DARK, HACKER, Theme, apply_theme
from .widgets import TextArea, copy_to_clipboard, load_text_file, save_text_file

DEFAULT_PATTERN_TEXT = "1->4,2->8,3->1,4->5,5->7,6->2,7->6,8->3"


def resource_path(relative_path: str) -> str:
    """Support PyInstaller (_MEIPASS) + normal run."""
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, relative_path)


class CryptoGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        # icon
        try:
            self.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass

        # Theme
        self._theme: Theme = HACKER
        apply_theme(self, self._theme)
        self._build_menubar()

        # window
        self.title("Easy Encryption Program by Prof.Dr.Chu And Sutharot")
        self.geometry("1240x760")
        self.minsize(1020, 660)

        # State variables
        self.cipher_var = tk.StringVar(value="Caesar")
        self.mode_var = tk.StringVar(value="Encrypt")

        self.shift_var = tk.StringVar(value="3")
        self.key_var = tk.StringVar(value="")
        self.xor_key_var = tk.StringVar(value="A")
        self.pattern_var = tk.StringVar(value=DEFAULT_PATTERN_TEXT)
        self.pigpen_sep_var = tk.StringVar(value=" ")

        self.status_var = tk.StringVar(value="Ready.")
        self.history = HistoryStore(max_items=10)

        # Build UI
        self._build()
        self._refresh_settings()

        # Shortcuts
        self.bind_all("<Control-Return>", lambda e: self.on_run())
        self.bind_all("<Control-Shift-C>", lambda e: self.on_copy_output())
        self.bind_all("<Control-l>", lambda e: self.on_clear())
        self.bind_all("<Control-o>", lambda e: self.on_load_input())
        self.bind_all("<Control-s>", lambda e: self.on_save_output())

    # -------------------------
    # UI build
    # -------------------------
    def _build(self) -> None:
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True, padx=14, pady=14)

        # Header
        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="CLASSICAL CRYPTOGRAPHY", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Minimal UI • RUN is primary • Everything else in More ▾ • Right-click History for actions",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        ttk.Separator(root).pack(fill="x", pady=(8, 12))

        # Toolbar
        toolbar = ttk.Frame(root)
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Label(toolbar, text="Cipher:").grid(row=0, column=0, sticky="w")
        self.cipher_cb = ttk.Combobox(
            toolbar,
            textvariable=self.cipher_var,
            state="readonly",
            width=30,
            values=[
                "Caesar",
                "Vigenere",
                "OTP/Vernam",
                "XOR(Base64)",
                "Bit-Transposition(Base64)",
                "Pigpen(Token)",
            ],
        )
        self.cipher_cb.grid(row=0, column=1, sticky="w", padx=(8, 18))
        self.cipher_cb.bind("<<ComboboxSelected>>", lambda e: self._refresh_settings())

        ttk.Label(toolbar, text="Mode:").grid(row=0, column=2, sticky="w")
        self.mode_cb = ttk.Combobox(
            toolbar,
            textvariable=self.mode_var,
            state="readonly",
            width=12,
            values=["Encrypt", "Decrypt"],
        )
        self.mode_cb.grid(row=0, column=3, sticky="w", padx=(8, 18))

        ttk.Button(toolbar, text="RUN ▶", style="Primary.TButton", command=self.on_run).grid(
            row=0, column=4, sticky="w"
        )

        # More menu
        self.more_btn = ttk.Menubutton(toolbar, text="More ▾")
        self.more_btn.grid(row=0, column=5, sticky="w", padx=(10, 0))

        self.more_menu = tk.Menu(self.more_btn, tearoff=0)
        self.more_menu.add_command(label="Swap Input/Output", command=self.on_swap)
        self.more_menu.add_command(label="Copy Output", command=self.on_copy_output)
        self.more_menu.add_command(label="Copy Input", command=self.on_copy_input)
        self.more_menu.add_separator()
        self.more_menu.add_command(label="Load Input (.txt)", command=self.on_load_input)
        self.more_menu.add_command(label="Save Output (.txt)", command=self.on_save_output)
        self.more_menu.add_separator()
        self.more_menu.add_command(label="Generate OTP Key (to Key field)", command=self.on_generate_otp_key)
        self.more_menu.add_separator()
        self.more_menu.add_command(label="Toggle Theme", command=self.on_toggle_theme)
        self.more_menu.add_separator()
        self.more_menu.add_command(label="Clear Input & Output", command=self.on_clear)
        self.more_btn["menu"] = self.more_menu

        toolbar.columnconfigure(6, weight=1)

        # Settings
        self.settings = ttk.Labelframe(root, text="SETTINGS")
        self.settings.pack(fill="x", pady=(0, 12))

        # Main area
        self.main_paned = ttk.Panedwindow(root, orient="horizontal")
        self.main_paned.pack(fill="both", expand=True)

        left = ttk.Frame(self.main_paned)
        right = ttk.Frame(self.main_paned)

        self.main_paned.add(left, weight=4)
        self.main_paned.add(right, weight=2)

        # Left: input/output split
        io = ttk.Panedwindow(left, orient="horizontal")
        io.pack(fill="both", expand=True)

        self.input_area = TextArea(io, "INPUT", "(plain text)", theme=self._theme)
        self.output_area = TextArea(io, "OUTPUT", "(result / cipher text)", theme=self._theme)

        # Pigpen preview canvas (hidden by default)
        self.pigpen_preview = PigpenCanvas(self.output_area, bg=self._theme.panel2, fg=self._theme.text)
        self.pigpen_preview.place(relx=0.02, rely=0.12, relwidth=0.96, relheight=0.84)
        self.pigpen_preview.lower()

        io.add(self.input_area, weight=1)
        io.add(self.output_area, weight=1)

        # Right: history
        hist_card = ttk.Labelframe(right, text="HISTORY (last 10)")
        hist_card.pack(fill="both", expand=True)

        hist_card.columnconfigure(0, weight=1)
        hist_card.rowconfigure(1, weight=1)

        # buttons row
        hist_btns = ttk.Frame(hist_card)
        hist_btns.grid(row=0, column=0, sticky="we", padx=10, pady=(10, 8))
        hist_btns.columnconfigure(0, weight=1, uniform="hb")
        hist_btns.columnconfigure(1, weight=1, uniform="hb")

        ttk.Button(hist_btns, text="Load", command=self.on_history_load).grid(
            row=0, column=0, sticky="we", padx=(0, 8)
        )
        ttk.Button(hist_btns, text="Clear", style="Danger.TButton", command=self.on_history_clear).grid(
            row=0, column=1, sticky="we"
        )

        # listbox row
        list_frame = ttk.Frame(hist_card)
        list_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.history_list = tk.Listbox(
            list_frame,
            height=1,
            bg=self._theme.panel2,
            fg=self._theme.text,
            selectbackground=self._theme.accent,
            selectforeground="#001a0b",
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=self._theme.border,
            highlightcolor=self._theme.accent,
            font=self._theme.mono_font,
        )
        self.history_list.grid(row=0, column=0, sticky="nsew")
        self.history_list.bind("<<ListboxSelect>>", lambda e: self.on_history_select())

        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.history_list.yview)
        self.history_list.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns", padx=(8, 0))

        # context menu
        self.hist_ctx = tk.Menu(self, tearoff=0)
        self.hist_ctx.add_command(label="Copy Selected Output", command=self.on_history_copy_output)
        self.hist_ctx.add_command(label="Load Selected → Input/Output", command=self.on_history_load)
        self.hist_ctx.add_separator()
        self.hist_ctx.add_command(label="Clear History", command=self.on_history_clear)

        def _popup_hist_menu(event):
            try:
                idx = self.history_list.nearest(event.y)
                if idx >= 0:
                    self.history_list.selection_clear(0, tk.END)
                    self.history_list.selection_set(idx)
                self.hist_ctx.tk_popup(event.x_root, event.y_root)
            finally:
                self.hist_ctx.grab_release()

        self.history_list.bind("<Button-3>", _popup_hist_menu)

        # Status bar
        status = ttk.Frame(root)
        status.pack(fill="x", pady=(12, 0))
        status.columnconfigure(0, weight=1)
        status.columnconfigure(1, weight=0)

        self.status_label = ttk.Label(status, textvariable=self.status_var, style="Status.TLabel", anchor="w")
        self.status_label.grid(row=0, column=0, sticky="we")

        hint = ttk.Label(
            status,
            text="Ctrl+Enter=Run  •  Ctrl+Shift+C=Copy Output  •  Ctrl+L=Clear",
            style="Status.TLabel",
            anchor="e",
            justify="right",
            wraplength=520,
        )
        hint.grid(row=0, column=1, sticky="e", padx=(16, 0))

        self.after(50, self._set_default_split)

    # -------------------------
    # Settings
    # -------------------------
    def _clear_settings(self) -> None:
        for w in self.settings.winfo_children():
            w.destroy()

    def _is_pigpen(self) -> bool:
        return self.cipher_var.get() == "Pigpen(Token)"

    def _apply_pigpen_view_state(self) -> None:
        """One place to control Pigpen font + canvas visibility."""
        if self._is_pigpen():
            self.output_area.set_font(("Segoe UI Symbol", 18))
            self.input_area.set_font(("Segoe UI Symbol", 18))
            # show canvas (only useful when encrypt; we still keep it available)
            self.pigpen_preview.lift()
        else:
            self.output_area.set_font(self._theme.mono_font)
            self.input_area.set_font(self._theme.mono_font)
            self.pigpen_preview.lower()

    def _refresh_settings(self) -> None:
        self._clear_settings()
        c = self.cipher_var.get()
        r = 0

        if c == "Caesar":
            ttk.Label(self.settings, text="Shift (int):").grid(row=r, column=0, sticky="w")
            ttk.Entry(self.settings, textvariable=self.shift_var, width=12).grid(row=r, column=1, sticky="w", padx=10)

        elif c in ("Vigenere", "OTP/Vernam"):
            ttk.Label(self.settings, text="Key (letters A–Z):").grid(row=r, column=0, sticky="w")
            ttk.Entry(self.settings, textvariable=self.key_var, width=80).grid(row=r, column=1, sticky="we", padx=10)
            if c == "OTP/Vernam":
                r += 1
                ttk.Label(
                    self.settings,
                    text="OTP key length must equal the letter-count of the message.",
                    style="Subtitle.TLabel",
                ).grid(row=r, column=0, columnspan=2, sticky="w", pady=(6, 0))

        elif c == "XOR(Base64)":
            ttk.Label(self.settings, text="XOR Key (UTF-8):").grid(row=r, column=0, sticky="w")
            ttk.Entry(self.settings, textvariable=self.xor_key_var, width=40).grid(row=r, column=1, sticky="w", padx=10)

        elif c == "Bit-Transposition(Base64)":
            ttk.Label(self.settings, text="Bit Pattern (a->b, commas):").grid(row=r, column=0, sticky="w")
            ttk.Entry(self.settings, textvariable=self.pattern_var, width=80).grid(row=r, column=1, sticky="we", padx=10)
            r += 1
            ttk.Label(self.settings, text=f"Default: {DEFAULT_PATTERN_TEXT}", style="Subtitle.TLabel").grid(
                row=r, column=0, columnspan=2, sticky="w", pady=(6, 0)
            )

        elif c == "Pigpen(Token)":
            ttk.Label(self.settings, text="Separator:").grid(row=r, column=0, sticky="w")
            ttk.Entry(self.settings, textvariable=self.pigpen_sep_var, width=12).grid(row=r, column=1, sticky="w", padx=10)
            r += 1
            ttk.Label(
                self.settings,
                text='Non-letters are preserved as "{x}" tokens.',
                style="Subtitle.TLabel",
            ).grid(row=r, column=0, columnspan=2, sticky="w", pady=(6, 0))

        self.settings.columnconfigure(1, weight=1)
        self.status_var.set(f"Ready. Theme: {self._theme.name}")

        # Apply Pigpen related UI changes
        self._apply_pigpen_view_state()

    # -------------------------
    # Cipher factory
    # -------------------------
    def _build_cipher(self):
        c = self.cipher_var.get()

        if c == "Caesar":
            return CaesarCipher(shift=int(self.shift_var.get().strip()))
        if c == "Vigenere":
            return VigenereCipher(key=self.key_var.get())
        if c == "OTP/Vernam":
            return VernamOTPCipher(key=self.key_var.get())
        if c == "XOR(Base64)":
            return XORCipher(key=self.xor_key_var.get().encode("utf-8"))
        if c == "Bit-Transposition(Base64)":
            pat = parse_pattern_text(self.pattern_var.get())
            return BitTranspositionCipher(pattern=pat)
        if c == "Pigpen(Token)":
            return PigpenCipher(sep=self.pigpen_sep_var.get())

        raise ValueError("Unknown cipher selection.")

    # -------------------------
    # Actions
    # -------------------------
    def on_run(self) -> None:
        try:
            text = self.input_area.get()
            if not text.strip():
                self.status_var.set("Nothing to process.")
                return

            cipher = self._build_cipher()
            mode = self.mode_var.get()

            # คำนวณผลลัพธ์ (สำหรับ non-pigpen หรือ pigpen-decrypt)
            out = cipher.encrypt(text) if mode == "Encrypt" else cipher.decrypt(text)

            # ---------- OUTPUT + decide what to store in history ----------
            if self.cipher_var.get() == "Pigpen(Token)" and mode == "Encrypt":
                # แสดงผลแบบ “ภาพ” ด้วย canvas
                self.output_area.set("")            # ไม่ให้มีข้อความค้าง
                self.pigpen_preview.lift()
                self.pigpen_preview.render_text(text)

                # history: ไม่ควรเอา token ไปโชว์ (เพราะ UI ไม่ได้ใช้ token แล้ว)
                out_for_history = "[Pigpen glyph rendered]"
                preview_out = "[Pigpen glyph]"
            else:
                # โหมดอื่นใช้ text ปกติ
                self.pigpen_preview.lower()
                self.output_area.set(out)

                out_for_history = out
                preview_out = make_preview(out)

            self.status_var.set(f"Done: {mode} • {self.cipher_var.get()}")

            # ---------- History (ทำทีหลังสุด) ----------
            item = HistoryItem(
                mode=mode,
                cipher=self.cipher_var.get(),
                preview_in=make_preview(text),
                preview_out=preview_out,
                full_in=text,
                full_out=out_for_history,
            )
            self.history.add(item)
            self.history_list.insert(
                tk.END,
                f"{item.mode[:3]} • {item.cipher:<22}  IN: {item.preview_in}  →  OUT: {item.preview_out}"
            )

        except Exception as e:
            self.status_var.set("Error.")
            messagebox.showerror("Error", str(e))

    def _refresh_history_list_compact(self) -> None:
        """Rebuild listbox from HistoryStore (keeps <= max_items, no UI overflow)."""
        self.history_list.delete(0, tk.END)
        for item in self.history.list():
            self.history_list.insert(
                tk.END,
                f"{item.mode[:3]} • {item.cipher:<22}  IN: {item.preview_in}  →  OUT: {item.preview_out}"
            )

    def on_clear(self) -> None:
        self.input_area.clear()
        self.output_area.clear()
        self.status_var.set("Cleared Input/Output.")
        # if Pigpen canvas is visible, clear it visually by hiding
        if not self._is_pigpen():
            self.pigpen_preview.lower()

    def on_swap(self) -> None:
        a = self.input_area.get()
        b = self.output_area.get()
        self.input_area.set(b)
        self.output_area.set(a)
        self.status_var.set("Swapped.")

    def on_copy_output(self) -> None:
        text = self.output_area.get()
        if not text.strip():
            self.status_var.set("No output to copy.")
            return
        copy_to_clipboard(self, text)
        self.status_var.set("Copied output ✅")

    def on_copy_input(self) -> None:
        text = self.input_area.get()
        if not text.strip():
            self.status_var.set("No input to copy.")
            return
        copy_to_clipboard(self, text)
        self.status_var.set("Copied input ✅")

    def on_load_input(self) -> None:
        content = load_text_file(self)
        if content is None:
            return
        self.input_area.set(content)
        self.status_var.set("Loaded input file.")

    def on_save_output(self) -> None:
        content = self.output_area.get()
        if not content.strip():
            self.status_var.set("No output to save.")
            return
        save_text_file(self, content)
        self.status_var.set("Saved output file.")

    def on_generate_otp_key(self) -> None:
        if self.cipher_var.get() != "OTP/Vernam":
            if not messagebox.askyesno("OTP key", "You are not on OTP/Vernam. Generate OTP key anyway?"):
                return

        text = self.input_area.get()
        letters_count = sum(1 for ch in text if ch.isalpha())
        if letters_count <= 0:
            messagebox.showwarning("OTP key", "Input has no letters (A-Z).")
            return

        key = "".join(secrets.choice(string.ascii_uppercase) for _ in range(letters_count))
        self.key_var.set(key)
        self.status_var.set(f"Generated OTP key length = {letters_count}.")

    def on_toggle_theme(self) -> None:
        self._theme = DARK if self._theme.name == HACKER.name else HACKER
        apply_theme(self, self._theme)

        self.input_area.apply_theme(self._theme)
        self.output_area.apply_theme(self._theme)

        self.history_list.configure(
            bg=self._theme.panel2,
            fg=self._theme.text,
            selectbackground=self._theme.accent,
            selectforeground="#001a0b",
            highlightbackground=self._theme.border,
            highlightcolor=self._theme.accent,
            font=self._theme.mono_font,
        )

        # update canvas colors too
        try:
            self.pigpen_preview.configure(bg=self._theme.panel2)
        except Exception:
            pass

        self.status_var.set(f"Theme switched: {self._theme.name}")
        self._apply_pigpen_view_state()

    # -------------------------
    # History
    # -------------------------
    def _selected_history_index(self) -> int | None:
        sel = self.history_list.curselection()
        return sel[0] if sel else None

    def on_history_select(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            return
        item = self.history.get(idx)
        self.status_var.set(f"Selected history: {item.mode} • {item.cipher}")

    def on_history_load(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            self.status_var.set("No history item selected.")
            return
        item = self.history.get(idx)
        self.input_area.set(item.full_in)
        self.output_area.set(item.full_out)
        self.status_var.set("Loaded selected history into Input/Output.")

    def on_history_copy_output(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            self.status_var.set("No history item selected.")
            return
        item = self.history.get(idx)
        copy_to_clipboard(self, item.full_out)
        self.status_var.set("Copied selected history output ✅")

    def on_history_clear(self) -> None:
        if messagebox.askyesno("Clear history", "Clear all history items?"):
            self.history = HistoryStore(max_items=10)
            self.history_list.delete(0, tk.END)
            self.status_var.set("History cleared ✅")

    # -------------------------
    # Layout helpers
    # -------------------------
    def _set_default_split(self) -> None:
        """Target ~72% left / 28% right split so History is visible."""
        try:
            self.update_idletasks()
            total = self.main_paned.winfo_width()
            if total <= 0:
                return
            left_width = int(total * 0.72)
            self.main_paned.sashpos(0, left_width)
        except Exception:
            pass

    # -------------------------
    # Menubar + status coloring
    # -------------------------
    def _build_menubar(self) -> None:
        menubar = tk.Menu(self)

        filem = tk.Menu(menubar, tearoff=0)
        filem.add_command(label="Load Input…", command=self.on_load_input, accelerator="Ctrl+O")
        filem.add_command(label="Save Output…", command=self.on_save_output, accelerator="Ctrl+S")
        filem.add_separator()
        filem.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=filem)

        editm = tk.Menu(menubar, tearoff=0)
        editm.add_command(label="Run", command=self.on_run, accelerator="Ctrl+Enter")
        editm.add_command(label="Swap", command=self.on_swap)
        editm.add_command(label="Clear", command=self.on_clear, accelerator="Ctrl+L")
        menubar.add_cascade(label="Actions", menu=editm)

        viewm = tk.Menu(menubar, tearoff=0)
        viewm.add_command(label="Toggle Theme", command=self.on_toggle_theme)
        menubar.add_cascade(label="View", menu=viewm)

        helpm = tk.Menu(menubar, tearoff=0)
        helpm.add_command(
            label="About",
            command=lambda: messagebox.showinfo(
                "About",
                "Create by\nThanaphat Chichu 66312244\nSutharot Kiangkaew 66315344 \nNaresuan University",
            ),
        )
        menubar.add_cascade(label="Help", menu=helpm)

        self.config(menu=menubar)

    def set_status(self, msg: str, kind: str = "info") -> None:
        """kind: info | ok | warn | error"""
        self.status_var.set(msg)

        color = self._theme.muted
        if kind == "ok":
            color = self._theme.accent
        elif kind == "warn":
            color = self._theme.warn
        elif kind == "error":
            color = self._theme.danger

        try:
            self.status_label.configure(foreground=color)
        except Exception:
            pass