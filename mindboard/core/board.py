# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, Optional, List, Iterable, Tuple
from .types import Cell, Piece, Side
from ..config import BOARD_N

class Board:
    def __init__(self) -> None:
        # 盤上: {(r, c): Piece}
        self.grid: Dict[Cell, Piece] = {}

    def reset(self) -> None:
        self.grid.clear()

    @staticmethod
    def in_bounds(cell_or_r, c=None) -> bool:
        """
        盤面内判定。呼び方どちらでもOK:
          - Board.in_bounds(r, c)
          - Board.in_bounds((r, c))
        """
        if c is None:
            r, c = cell_or_r  # タプル想定
        else:
            r = cell_or_r
        return 0 <= r < BOARD_N and 0 <= c < BOARD_N

    @staticmethod
    def orth_neighbors(r: int, c: int) -> Iterable[Cell]:
        for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
            nr, nc = r + dr, c + dc
            if Board.in_bounds(nr, nc):
                yield (nr, nc)

    def get(self, rc: Cell) -> Optional[Piece]:
        # Dict なので dict.get を使う
        return self.grid.get(rc)

    def can_enter(self, rc: Cell, side: Side) -> bool:
        """
        side の駒が rc に入れるか？
        - 空き: True
        - 敵駒: True（= 捕獲可）
        - 味方駒: False
        """
        p = self.get(rc)
        return (p is None) or (p.side != side)

    def place(self, rc: Cell, piece: Piece) -> bool:
        # 任意：盤外/重複チェック
        if not Board.in_bounds(rc): 
            return False
        if rc in self.grid:
            return False
        self.grid[rc] = piece
        return True

    def remove(self, rc: Cell) -> Optional[Piece]:
        return self.grid.pop(rc, None)

    def move(self, src: Cell, dst: Cell):
        moving = self.grid.pop(src)
        dst_piece = self.grid.get(dst)

    # 味方駒がいるマス → swap
        if dst_piece is not None and dst_piece.side == moving.side:
            self.grid[dst] = moving
            self.grid[src] = dst_piece
            captured = None
            return captured, moving

    # それ以外は従来どおり
        captured = self.grid.pop(dst, None)
        self.grid[dst] = moving
        return captured, moving

    def legal_moves_orth(self, src: Cell, player: Side) -> List[Cell]:
        """
        上下左右1マスの基本移動（盤内 & 味方未占有）。
        """
        if self.get(src) is None:
            return []
        r, c = src
        moves: List[Cell] = []
        for nr, nc in self.orth_neighbors(r, c):
            if self.can_enter((nr, nc), player):
                moves.append((nr, nc))
        return moves
