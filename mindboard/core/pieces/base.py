# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Iterable, Protocol
from ..types import Cell, Side, Piece, PieceKind  # core/types.py への相対

class PieceBehavior(Protocol):
    kind: PieceKind
    def extra_moves(self, board, src: Cell, side: Side, game) -> Iterable[Cell]: ...
    def on_captured(self, captured: Piece, game, capturer_side: Side) -> None: ...
