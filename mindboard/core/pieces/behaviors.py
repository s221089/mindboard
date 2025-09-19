# mindboard/core/pieces/behaviors.py
from __future__ import annotations
from typing import Callable, Dict, Iterable, Optional
from ..types import Cell, Side, Piece, PieceKind

ExtraMovesFn = Callable[[object, Cell, Side, object], Iterable[Cell]]
OnCapturedFn = Callable[[Piece, object, Side], None]

class Behavior:
    __slots__ = ("extra_moves", "on_captured")
    def __init__(self,
                 extra_moves: Optional[ExtraMovesFn] = None,
                 on_captured: Optional[OnCapturedFn] = None) -> None:
        self.extra_moves = extra_moves or (lambda board, src, side, game: ())
        self.on_captured = on_captured or (lambda captured, game, capturer_side: None)

REGISTRY: Dict[PieceKind, Behavior] = {}

def register(kind: PieceKind, *, 
             extra_moves: Optional[ExtraMovesFn] = None,
             on_captured: Optional[OnCapturedFn] = None) -> None:
    REGISTRY[kind] = Behavior(extra_moves, on_captured)

def get_behavior(kind: PieceKind) -> Optional[Behavior]:
    return REGISTRY.get(kind)

DISPLAY_NAME: Dict[PieceKind, str] = {
    PieceKind.A1: "Assassin",
    PieceKind.A2: "Charger",
    PieceKind.G1: "Freeze",
    PieceKind.G2: "Liberator",
}
def display_name(kind: PieceKind) -> str:
    return DISPLAY_NAME.get(kind, kind.value)

# --- A1: 斜め1回（スキルボタンで armed → 次の移動でのみ有効）
def _a1_extra_moves(board, src: Cell, side: Side, game) -> Iterable[Cell]:
    if not getattr(game, "a1_diag_armed", {}).get(side, False):
        return
    if getattr(game, "a1_diag_used", {}).get(side, False):
        return
    r, c = src
    for d in ((r-1,c-1),(r-1,c+1),(r+1,c-1),(r+1,c+1)):
        if board.in_bounds(d) and board.can_enter(d, side):
            yield d
register(PieceKind.A1, extra_moves=_a1_extra_moves)

# --- A2: extra_moves は rules 側で直線2マスを追加するのでここは登録なし ---

# --- G1: 取られたら「取った側」を凍結（次の自分の番がスキップ）
def _g1_on_captured(captured: Piece, game, capturer_side: Side) -> None:
    game.freeze_next_turn[capturer_side] = True
register(PieceKind.G1, on_captured=_g1_on_captured)

# --- G2: 取られたら、取られた側に公開選択権（相手の駒1つを恒久公開）
def _g2_on_captured(captured: Piece, game, capturer_side: Side) -> None:
    defender = Side.P1 if capturer_side == Side.P2 else Side.P2
    game.reveal_select_pending = defender
    game.reveal_target_side    = capturer_side
register(PieceKind.G2, on_captured=_g2_on_captured)
