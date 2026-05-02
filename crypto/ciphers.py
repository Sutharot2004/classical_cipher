from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List
from .base import Cipher
from .utils import (
    is_letter, normalize_key_letters, shift_char,
    b64e, b64d, ALPHABET
)

# ---- Caesar ----
@dataclass(frozen=True)
class CaesarCipher(Cipher):
    shift: int = 3

    def encrypt(self, plaintext: str) -> str:
        return "".join(shift_char(ch, self.shift) for ch in plaintext)

    def decrypt(self, ciphertext: str) -> str:
        return "".join(shift_char(ch, -self.shift) for ch in ciphertext)

# ---- Vigenere ----
@dataclass(frozen=True)
class VigenereCipher(Cipher):
    key: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", normalize_key_letters(self.key))

    def _keystream(self):
        while True:
            for ch in self.key:
                yield (ord(ch) - ord("A"))

    def encrypt(self, plaintext: str) -> str:
        ks = self._keystream()
        out = []
        for ch in plaintext:
            out.append(shift_char(ch, next(ks)) if is_letter(ch) else ch)
        return "".join(out)

    def decrypt(self, ciphertext: str) -> str:
        ks = self._keystream()
        out = []
        for ch in ciphertext:
            out.append(shift_char(ch, -next(ks)) if is_letter(ch) else ch)
        return "".join(out)

# ---- OTP / Vernam ----
@dataclass(frozen=True)
class VernamOTPCipher(Cipher):
    key: str

    def __post_init__(self) -> None: 
        object.__setattr__(self, "key", normalize_key_letters(self.key))

    @staticmethod
    def _letters_only(s: str) -> str: #การกรองตัวอักษรภาษาอังกฤษ
        return "".join(ch.upper() for ch in s if ch.isalpha())

    def encrypt(self, plaintext: str) -> str:
        p_letters = self._letters_only(plaintext)
        if len(self.key) != len(p_letters):
            raise ValueError(f"OTP key length must equal message LETTER count. key={len(self.key)} letters={len(p_letters)}")
        out, ki = [], 0
        for ch in plaintext:
            if is_letter(ch):
                pv = ord(ch.upper()) - ord("A") 
                kv = ord(self.key[ki]) - ord("A")
                out.append(chr(((pv + kv) % 26) + ord("A")))
                ki += 1
            else:
                out.append(ch)
        return "".join(out)

    def decrypt(self, ciphertext: str) -> str:
        c_letters = self._letters_only(ciphertext)
        if len(self.key) != len(c_letters):
            raise ValueError(f"OTP key length must equal ciphertext LETTER count. key={len(self.key)} letters={len(c_letters)}")
        out, ki = [], 0
        for ch in ciphertext:
            if is_letter(ch):
                cv = ord(ch.upper()) - ord("A")
                kv = ord(self.key[ki]) - ord("A")
                out.append(chr(((cv - kv) % 26) + ord("A")))
                ki += 1
            else:
                out.append(ch)
        return "".join(out)

# ---- XOR (Base64) ----
@dataclass(frozen=True)
class XORCipher(Cipher):
    key: bytes

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("XOR key must be non-empty.")

    def _xor(self, data: bytes) -> bytes:
        k = self.key
        return bytes(b ^ k[i % len(k)] for i, b in enumerate(data))

    def encrypt(self, plaintext: str) -> str:
        return b64e(self._xor(plaintext.encode("utf-8")))

    def decrypt(self, ciphertext: str) -> str:
        raw = b64d(ciphertext.strip())
        out = self._xor(raw)
        try:
            return out.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError(
                "XOR(Base64) decrypt produced non-UTF-8 bytes. "
                "Check that Base64 input is correct and the XOR key matches the one used to encrypt."
            )


# ---- Bit Transposition (Base64) ----
def _parse_pattern(pattern: Dict[int, int]) -> List[int]:
    if set(pattern.keys()) != set(range(1, 9)) or set(pattern.values()) != set(range(1, 9)):
        raise ValueError("Pattern must be a bijection on {1..8}.")
    return [pattern[i] for i in range(1, 9)]

def _invert_pattern(p: List[int]) -> List[int]:
    inv = [0] * 8
    for i, outpos in enumerate(p, start=1):
        inv[outpos - 1] = i
    return inv

def _permute_byte(b: int, p: List[int]) -> int:
    out = 0
    for i in range(1, 9):
        in_mask = 1 << (8 - i)
        bit = 1 if (b & in_mask) else 0
        out_pos = p[i - 1]
        out_mask = 1 << (8 - out_pos)
        if bit:
            out |= out_mask
    return out

@dataclass(frozen=True)
class BitTranspositionCipher(Cipher):
    pattern: Dict[int, int]

    def __post_init__(self) -> None:
        p = _parse_pattern(self.pattern)
        object.__setattr__(self, "_p", p)
        object.__setattr__(self, "_inv", _invert_pattern(p))

    def encrypt(self, plaintext: str) -> str:
        enc = bytes(_permute_byte(b, self._p) for b in plaintext.encode("utf-8"))
        return b64e(enc)

    def decrypt(self, ciphertext: str) -> str:
        data = b64d(ciphertext.strip())
        dec = bytes(_permute_byte(b, self._inv) for b in data)
        return dec.decode("utf-8", errors="strict")

# ---- Pigpen (Token, reversible) ----
def _pigpen_enc_token(idx: int) -> str:
    if idx < 9:  return f"P{idx+1}"
    if idx < 18: return f"Q{idx-9+1}"
    return f"R{idx-18+1}"

def _pigpen_dec_token(tok: str) -> int:
    group, num = tok[0], int(tok[1:])
    if group == "P": return num - 1
    if group == "Q": return 9 + (num - 1)
    if group == "R": return 18 + (num - 1)
    raise ValueError("Bad Pigpen token.")

# ---- Pigpen (Unicode symbols) ----
PIGPEN_TABLE = {
    0: "⊓", 1: "⊔", 2: "⊐",
    3: "⊏", 4: "⊑", 5: "⊒",
    6: "⊓•", 7: "⊔•", 8: "⊐•",
    9: "⊏•", 10: "⊑•", 11: "⊒•",
    12: "┼", 13: "┤", 14: "┴",
    15: "├", 16: "┼•", 17: "┤•",
    18: "┴•", 19: "├•",
    20: "△", 21: "▽", 22: "◁",
    23: "▷", 24: "△•", 25: "▽•",
}

PIGPEN_REVERSE = {v: k for k, v in PIGPEN_TABLE.items()}

@dataclass(frozen=True)
class PigpenCipher(Cipher):
    sep: str = " "

    def encrypt(self, plaintext: str) -> str:
        out = []
        for ch in plaintext:
            if is_letter(ch):
                idx = ord(ch.upper()) - ord("A")
                out.append(PIGPEN_TABLE[idx])
            else:
                # เก็บสัญลักษณ์อื่นไว้ (เหมือนเดิม)
                out.append(f"{{{ch}}}")
        return self.sep.join(out)

    def decrypt(self, ciphertext: str) -> str:
        parts = ciphertext.split(self.sep) if self.sep else list(ciphertext)
        out = []
        for part in parts:
            if part.startswith("{") and part.endswith("}") and len(part) >= 2:
                out.append(part[1:-1])
            else:
                if part not in PIGPEN_REVERSE:
                    raise ValueError(f"Bad Pigpen symbol: {part}")
                out.append(ALPHABET[PIGPEN_REVERSE[part]])
        return "".join(out)
