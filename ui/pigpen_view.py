from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# -------------------------
# Pigpen mapping (STANDARD)
# A–I  : grid no dot
# J–R  : grid with dot
# S–V  : X no dot
# W–Z  : X with dot
# -------------------------

GRID_MAP = {
    "A": (0, 0), "B": (0, 1), "C": (0, 2),
    "D": (1, 0), "E": (1, 1), "F": (1, 2),
    "G": (2, 0), "H": (2, 1), "I": (2, 2),
}

DOT_GRID_MAP = {
    "J": (0, 0), "K": (0, 1), "L": (0, 2),
    "M": (1, 0), "N": (1, 1), "O": (1, 2),
    "P": (2, 0), "Q": (2, 1), "R": (2, 2),
}

X_MAP = {
    "S": 0, "T": 1, "U": 3, "V": 2,   # ✅ U เป็น < , V เป็น ∨
    "W": 0, "X": 1, "Y": 3, "Z": 2,   # ✅ dotted version ตามคู่กัน
}


class PigpenCanvas(ttk.Frame):
    """
    Canvas widget for rendering Pigpen symbols from plaintext.
    - Designed for "Encrypt" display (plaintext -> glyphs)
    - Mapping is kept in tables above (easy to edit to match your slide).
    """

    def __init__(self, parent, *, bg="#0c1410", fg="#bfffd6"):
        super().__init__(parent)

        self.bg = bg
        self.fg = fg

        self.canvas = tk.Canvas(
            self,
            bg=self.bg,
            highlightthickness=1,
            highlightbackground="#1c3b2a",
        )
        self.canvas.pack(fill="both", expand=True)

        # Tune look (make it closer to slide: thick, sharp corners)
        self.stroke = 8      # line thickness
        self.dot_r = 7       # dot radius
        self.cell = 72       # symbol box size
        self.pad = 18
        self.gap = 18        # gap between symbols

        # Optional: auto-redraw on resize (keeps sharp layout)
        self.canvas.bind("<Configure>", lambda e: self._redraw_last())

        self._last_text: str = ""

    # -------------------------
    # Public API
    # -------------------------
    def apply_colors(self, bg: str, fg: str):
        self.bg = bg
        self.fg = fg
        self.canvas.configure(bg=bg)
        self._redraw_last()

    def clear(self):
        self._last_text = ""
        self.canvas.delete("all")

    def render_text(self, text: str):
        self._last_text = text or ""
        self._render(self._last_text)

    # -------------------------
    # Rendering
    # -------------------------
    def _redraw_last(self):
        if self._last_text:
            self._render(self._last_text)

    def _render(self, text: str):
        self.canvas.delete("all")

        x = self.pad
        y = self.pad

        for ch in text:
            if ch == "\n":
                x = self.pad
                y += self.cell + self.gap
                continue

            if ch.isspace():
                x += self.cell // 2
                continue

            if ch.isalpha():
                self._draw_letter(ch.upper(), x, y)
                x += self.cell + self.gap
            else:
                # ignore punctuation (or treat as small gap)
                x += self.cell // 3

        bbox = self.canvas.bbox("all")
        self.canvas.configure(scrollregion=bbox if bbox else (0, 0, 1, 1))

    # -------------------------
    # Primitives
    # -------------------------
    def _line(self, x1, y1, x2, y2):
        self.canvas.create_line(
            x1, y1, x2, y2,
            fill=self.fg,
            width=self.stroke,
            capstyle="butt",     # sharp ends
            joinstyle="miter",   # sharp corners
        )

    def _dot(self, cx, cy):
        r = self.dot_r
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=self.fg,
            outline="",
        )

    def _xf_grid(self, r: int, c: int) -> tuple[int, int]:
        # ✅ rotate 180° (กลับบน-ล่าง + ซ้าย-ขวา)
        return 2 - r, 2 - c


        # ถ้าเว็บของคุณเป็นแบบหมุน 180° ให้ใช้บรรทัดนี้แทน:
        # return 2 - r, 2 - c


    # -------------------------
    # Letter dispatcher
    # -------------------------
    def _xf_x(self, pos: int) -> int:
        # rotate 180°: 0(top)->2(bottom), 1(right)->3(left), 2->0, 3->1
        return {0: 2, 1: 3, 2: 0, 3: 1}[pos]
    
    def _draw_letter(self, ch: str, x: int, y: int):
        if ch in GRID_MAP:
            r, c = GRID_MAP[ch]
            r, c = self._xf_grid(r, c)
            self._draw_grid(r, c, x, y, dotted=False)
            return

        if ch in DOT_GRID_MAP:
            r, c = DOT_GRID_MAP[ch]
            r, c = self._xf_grid(r, c)
            self._draw_grid(r, c, x, y, dotted=True)
            return

        if ch in X_MAP:
            pos = self._xf_x(X_MAP[ch])
            dotted = (ch >= "W")
            self._draw_x(pos, x, y, dotted=dotted)
            return

    # -------------------------
    # Grid glyphs (A–R)
    # Draw the "cell borders" style:
    # (r,c) chooses which small cell in 3x3
    # and we draw the 2 lines that form the corner/shape.
    # -------------------------
    def _draw_grid(self, r: int, c: int, x: int, y: int, *, dotted: bool):
        s = self.cell

        # symbol padding inside cell (so it looks like slide, not touching edges)
        inset = max(10, self.stroke + 2)
        x0 = x + inset
        y0 = y + inset
        x1 = x + s - inset
        y1 = y + s - inset

        # Decide which borders to draw based on (r,c)
        # top row -> top border is present
        # bottom row -> bottom border is present
        # left col -> left border is present
        # right col -> right border is present
        if r == 0:
            self._line(x0, y0, x1, y0)
        if r == 2:
            self._line(x0, y1, x1, y1)
        if c == 0:
            self._line(x0, y0, x0, y1)
        if c == 2:
            self._line(x1, y0, x1, y1)

        # middle row/col need “two borders” to make a closed box feel
        if r == 1:
            self._line(x0, y0, x1, y0)
            self._line(x0, y1, x1, y1)
        if c == 1:
            self._line(x0, y0, x0, y1)
            self._line(x1, y0, x1, y1)

        if dotted:
            self._dot(x + s // 2, y + s // 2)

    # -------------------------
    # X glyphs (S–Z)
    # pos: 0=top, 1=right, 2=bottom, 3=left
    # Draw ONLY the V / < / > shapes (not full X)
    # -------------------------
    def _draw_x(self, pos: int, x: int, y: int, *, dotted: bool):
        s = self.cell
        inset = max(10, self.stroke + 2)

        x0 = x + inset
        y0 = y + inset
        x1 = x + s - inset
        y1 = y + s - inset

        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2

        if pos == 0:      # top (∧)
            self._line(x0, y0, cx, cy)
            self._line(x1, y0, cx, cy)
        elif pos == 1:    # right (>)
            self._line(x1, y0, cx, cy)
            self._line(x1, y1, cx, cy)
        elif pos == 2:    # bottom (∨)
            self._line(x0, y1, cx, cy)
            self._line(x1, y1, cx, cy)
        else:             # left (<)
            self._line(x0, y0, cx, cy)
            self._line(x0, y1, cx, cy)

        if dotted:
            self._dot(cx, cy)
