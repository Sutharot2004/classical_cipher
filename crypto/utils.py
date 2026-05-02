from __future__ import annotations
import base64

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def is_letter(c: str) -> bool:
    return len(c) == 1 and c.isalpha()

def normalize_key_letters(key: str) -> str:
    k = "".join(ch.upper() for ch in key if ch.isalpha())
    if not k:
        raise ValueError("Key must contain at least 1 alphabetic character (A-Z).")
    return k

def shift_char(c: str, shift: int) -> str:
    if not is_letter(c):
        return c
    base = ord("A") if c.isupper() else ord("a")
    return chr((ord(c) - base + shift) % 26 + base)

def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")

def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))

def parse_pattern_text(s: str) -> dict[int, int]:
    s = s.strip()
    if not s:
        raise ValueError("Pattern text is empty.")
    out: dict[int, int] = {}
    parts = [p.strip() for p in s.split(",") if p.strip()]
    for p in parts:
        if "->" not in p:
            raise ValueError("Pattern must use 'a->b' format separated by commas.")
        a, b = [x.strip() for x in p.split("->", 1)]
        out[int(a)] = int(b)
    return out
