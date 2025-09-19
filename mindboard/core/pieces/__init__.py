# mindboard/core/phases/__init__.py
from __future__ import annotations
from typing import Protocol, Optional, TYPE_CHECKING
from ..types import Cell

if TYPE_CHECKING:
    from ..game import Game  # 循環import回避

class Phase(Protocol):
    def enter(self, game: "Game") -> None: ...
    def on_click(self, game: "Game", rc: Optional[Cell], button: int) -> None: ...
    def on_key(self, game: "Game", key) -> None: ...
