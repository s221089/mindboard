# mindboard/core/types.py
from enum import Enum, IntEnum, auto
from dataclasses import dataclass
from typing import Tuple

Cell = Tuple[int, int]

class Side(Enum):
    P1 = auto()
    P2 = auto()

class PieceKind(Enum):
    A1 = auto()
    A2 = auto()
    A3 = auto()
    A4 = auto()
    G1 = auto()
    G2 = auto()

class Result(IntEnum):
    NONE = -1
    P1   = 1
    P2   = 2

@dataclass(init=False)
class Piece:
    uid: int
    side: Side
    kind: PieceKind
    revealed: bool = False

    def __init__(self, uid: int, side: Side, kind: PieceKind, revealed: bool = False, **kwargs):
        # kwargs で ptype が渡ってきても無視
        self.uid = uid
        self.side = side
        self.kind = kind
        self.revealed = revealed

    @property
    def code(self) -> str:
        return self.kind.name  # "A1","G2" など

    @property
    def is_attacker(self) -> bool:
        return self.kind in (PieceKind.A1, PieceKind.A2)
