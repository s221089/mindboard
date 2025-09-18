# -*- coding: utf-8 -*-
import random
from typing import Optional, Tuple
from ..core.types import Side, Cell
from ..core.rules import legal_moves

def choose_random_move(game) -> Optional[Tuple[Cell, Cell]]:
    """MVP用: current側の任意の駒から合法手をランダム選択。なければNone"""
    cand = []
    for rc, piece in game.board.grid.items():
        if piece.side == game.current:
            moves = legal_moves(game.board, rc, game.current)
            for dst in moves:
                cand.append((rc, dst))
    return random.choice(cand) if cand else None
