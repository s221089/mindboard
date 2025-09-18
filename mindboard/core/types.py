# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Tuple

Cell = Tuple[int, int]  # (row, col)

class Side(IntEnum):
    P1 = 1
    P2 = 2

class PieceType(str, Enum):
    A = "A"
    G = "G"

class PieceKind(str, Enum):
    A1 = "A1"  # Assassin（凍結無効）
    A2 = "A2"  # Charger（1回だけ2マス跳躍）
    G1 = "G1"  # Freeze（相手次ターン凍結）
    G2 = "G2"  # Liberator（相手の駒1つを恒久公開）

@dataclass
class Piece:
    uid: int
    side: Side
    ptype: PieceType
    name: str           # 表示用: "A1","A2","G1","G2"
    kind: PieceKind     # 能力判定用: PieceKind(name)

class Result(IntEnum):
    NONE = -1
    DRAW = 0
    P1 = 1
    P2 = 2
