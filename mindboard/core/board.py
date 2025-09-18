# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, Optional, List, Iterable, Tuple
from .types import Cell, Piece, Side
from ..config import BOARD_N

class Board:
    def __init__(self) -> None:
        self.grid: Dict[Cell, Piece] = {}

    def reset(self) -> None:
        self.grid.clear()

    @staticmethod
    def in_bounds(r: int, c: int) -> bool:
        return 0 <= r < BOARD_N and 0 <= c < BOARD_N

    @staticmethod
    def orth_neighbors(r: int, c: int) -> Iterable[Cell]:
        for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
            nr, nc = r+dr, c+dc
            if Board.in_bounds(nr, nc):
                yield (nr, nc)

    def get(self, rc: Cell) -> Optional[Piece]:
        return self.grid.get(rc)

    def place(self, rc: Cell, piece: Piece) -> bool:
        if rc in self.grid:
            return False
        self.grid[rc] = piece
        return True

    def remove(self, rc: Cell) -> Optional[Piece]:
        return self.grid.pop(rc, None)

    def move(self, src: Cell, dst: Cell) -> Tuple[Optional[Piece], Piece]:
        """Returns (captured_piece, moved_piece) after applying the move.
           Raises KeyError if src is empty.
        """
        moving = self.grid.pop(src)  # KeyError if absent -> バグ検知
        captured = self.grid.pop(dst, None)
        self.grid[dst] = moving
        return captured, moving

    def legal_moves_orth(self, src: Cell, player: Side) -> List[Cell]:
        r, c = src
        if self.get(src) is None:
            return []
        moves: List[Cell] = []
        for nr, nc in self.orth_neighbors(r, c):
            p = self.get((nr, nc))
            if p is None or p.side != player:
                moves.append((nr, nc))
        return moves
