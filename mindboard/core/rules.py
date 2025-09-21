# mindboard/core/rules.py
# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import List, Optional, Tuple

from .types import Cell, Side, Result, Piece, PieceKind
from .board import Board
from ..config import TURN_LIMIT_TOTAL
from .pieces.behaviors import get_behavior


def compute_fixed_goals() -> Tuple[List[Cell], List[Cell]]:
    """
    goal_p1: P1に対するゴール集合（= P2が到達すべきP1側の端の2マス）
    goal_p2: P2に対するゴール集合（= P1が到達すべきP2側の端の2マス）
    win_after_move 内では:
      P1勝利 ← dst ∈ goal_p2
      P2勝利 ← dst ∈ goal_p1
    """
    goal_p1 = [(7, 0), (7, 7)]
    goal_p2 = [(0, 0), (0, 7)]
    return goal_p1, goal_p2


def valid_place_cell(player: Side, rc: Optional[Cell]) -> bool:
    if rc is None:
        return False
    # Board.in_bounds はタプル渡しに統一
    if not Board.in_bounds(rc):
        return False
    r, _ = rc
    return (r in (6, 7)) if player == Side.P1 else (r in (0, 1))


def legal_moves(board: Board, src: Cell, side: Side, game=None) -> List[Cell]:
    """
    通常は直交1マス。A2が『ジャンプ準備中かつ未使用』なら直線2マスも追加。
    さらに behaviors（A1の斜め1回など）で“追加移動”を合成する。
    """
    base: List[Cell] = board.legal_moves_orth(src, side)

    if game is None:
        return base

    moving = board.get(src)
    if not moving or moving.side != side:
        return base

    # ---- A2: 2マス跳躍（任意タイミング・1回限り・直線・中継空き）
    if (
        moving.kind == PieceKind.A2
        and not game.a2_jump_used[side]
        and game.a2_jump_armed[side]
    ):
        r, c = src
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            mid = (r + dr, c + dc)
            far = (r + 2 * dr, c + 2 * dc)
            if Board.in_bounds(far) and board.get(mid) is None:
                tgt = board.get(far)
                if (tgt is None) or (tgt.side != side):
                    if far not in base:
                        base.append(far)

    # ---- behaviors 由来の追加移動（A1の“斜め1回”など）
    beh = get_behavior(moving.kind)
    if beh:
        for d in beh.extra_moves(board, src, side, game):
            if not Board.in_bounds(d):
                continue
            if moving.kind == PieceKind.A3:
                # A3: 味方マスも候補にする（swap）
                tgt = board.get(d)
                if tgt is not None and tgt.side == side:
                    if d not in base:
                        base.append(d)
            else:
                if board.can_enter(d, side) and d not in base:
                    base.append(d)

    return base


def apply_capture_effect(captured: Optional[Piece], game, mover: Side) -> None:
    """
    捕獲時の特殊効果。
      - behaviors 側 on_captured を先に呼ぶ（必要なら拡張）
      - G1: 取られたら相手の次ターン凍結（= 取った側 mover の次ターンをスキップさせる）
      - G2: 取られたら「G2を失った側」に公開選択権を与え、公開対象は「取った側」の駒
    """
    if not captured:
        return

    # 任意の拡張フック
    beh = get_behavior(captured.kind)
    if beh:
        beh.on_captured(captured, game, mover)

    # G1: Freeze
    if captured.kind == PieceKind.G1:
        game.freeze_next_turn[mover] = True

    # G2: Reveal
    if captured.kind == PieceKind.G2:
        defender = Side.P1 if mover == Side.P2 else Side.P2
        game.reveal_select_pending = defender
        game.reveal_target_side = mover


def win_after_move(dst: Cell, moved: Piece, goal_p1: List[Cell], goal_p2: List[Cell]) -> Result:
    # PieceType を使わず、kind でアタッカー判定
    if moved.kind in (PieceKind.A1, PieceKind.A2):
        if moved.side == Side.P1 and dst in goal_p2:
            return Result.P1
        if moved.side == Side.P2 and dst in goal_p1:
            return Result.P2
    return Result.NONE


def draw_by_turn_limit(move_count: int) -> bool:
    return move_count >= TURN_LIMIT_TOTAL
