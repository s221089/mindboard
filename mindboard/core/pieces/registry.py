# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Callable, Dict, Iterable, Optional
from ..types import Cell, Side, Piece, PieceKind

# ====== レジストリ基盤（テーブル駆動） ======
ExtraMovesFn   = Callable[[object, Cell, Side, object], Iterable[Cell]]
OnCapturedFn   = Callable[[Piece, object, Side], None]

class Behavior:
    __slots__ = ("extra_moves", "on_captured")
    def __init__(self,
                 extra_moves: Optional[ExtraMovesFn] = None,
                 on_captured: Optional[OnCapturedFn] = None) -> None:
        self.extra_moves = extra_moves or (lambda board, src, side, game: ())
        self.on_captured = on_captured or (lambda captured, game, capturer_side: None)

# PieceKind -> 振る舞い
REGISTRY: Dict[PieceKind, Behavior] = {}

def register(kind: PieceKind,
             *,
             extra_moves: Optional[ExtraMovesFn] = None,
             on_captured: Optional[OnCapturedFn] = None) -> None:
    REGISTRY[kind] = Behavior(extra_moves, on_captured)

def get_behavior(kind: PieceKind) -> Optional[Behavior]:
    return REGISTRY.get(kind)

# ====== 表示名（いつでも差し替え可能） ======
DISPLAY_NAME: Dict[PieceKind, str] = {
    PieceKind.A1: "Assassin",   # ← 好きに変えられる
    PieceKind.A2: "Charger",
    PieceKind.G1: "Freeze",
    PieceKind.G2: "Liberator",
}
def display_name(kind: PieceKind) -> str:
    return DISPLAY_NAME.get(kind, kind.value)  # デフォルトは "A1" 等

# ====== A1: 一度だけ斜めに動ける ======
def _a1_extra_moves(board, src: Cell, side: Side, game) -> Iterable[Cell]:
    # 1度だけ斜め移動が可能（使用済みなら追加なし）
    if getattr(game, "a1_diag_used", {}).get(side, False):
        return   # ← ここを `return ()` から値なしに

    r, c = src
    cand = ((r-1, c-1), (r-1, c+1), (r+1, c-1), (r+1, c+1))
    for d in cand:
        if board.in_bounds(d) and board.can_enter(d, side):
            yield d

register(PieceKind.A1, extra_moves=_a1_extra_moves)

# ====== ここに今後 A2/G1/G2 を “関数＋register” で追記 ======
# 例）
# def _a2_extra_moves(...): ...
# def _g1_on_captured(...): ...
# register(PieceKind.A2, extra_moves=_a2_extra_moves)
# register(PieceKind.G1, on_captured=_g1_on_captured)
