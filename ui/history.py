from __future__ import annotations
from dataclasses import dataclass
from collections import deque
from typing import Deque, List

@dataclass(frozen=True)
class HistoryItem:
    mode: str
    cipher: str
    preview_in: str
    preview_out: str
    full_in: str
    full_out: str

class HistoryStore:
    def __init__(self, max_items: int = 10) -> None:
        self._items: Deque[HistoryItem] = deque(maxlen=max_items)

    def add(self, item: HistoryItem) -> None:
        self._items.appendleft(item)

    def list(self) -> List[HistoryItem]:
        return list(self._items)

    def get(self, index: int) -> HistoryItem:
        return self.list()[index]

def make_preview(s: str, n: int = 60) -> str:
    s = s.replace("\n", "⏎")
    return s if len(s) <= n else (s[:n] + "…")
