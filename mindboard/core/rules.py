# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import List, Optional, Tuple
from .types import Cell, Side, PieceType, Result, Piece, PieceKind
from .board import Board
from ..config import BOARD_N, TURN_LIMIT_TOTAL

def compute_fixed_goals() -> Tuple[List[Cell], List[Cell]]:
    """
    goal_p1: P1に対するゴール集合（= P2の最奥段の左右端ではなく、P2が到達すべきP1側の端）。
    本コードベースでは win_after_move 内で:
      P1勝利 ← dst ∈ goal_p2
      P2勝利 ← dst ∈ goal_p1
    なので、命名はそのままにして「各サイドが到達すべき相手陣端の2マス」を返す。
    """
    goal_p1 = [(7, 0), (7, 7)]  # P2が目指すP1側（下端 左右端）
    goal_p2 = [(0, 0), (0, 7)]  # P1が目指すP2側（上端 左右端）
    return goal_p1, goal_p2

def valid_place_cell(player: Side, rc: Optional[Cell]) -> bool:
    if rc is None: return False
    r, c = rc
    if not Board.in_bounds(r, c): return False
    return (r in (6,7)) if player == Side.P1 else (r in (0,1))

def legal_moves(board: Board, src: Cell, player: Side, game=None) -> List[Cell]:
    """通常は1マス直交。A2が『ジャンプ準備中かつ未使用』なら2マス先も追加。"""
    base = board.legal_moves_orth(src, player)
    if game is None:
        return base
    p = board.get(src)
    if not p: return base
    # A2: 2マス跳躍（任意タイミング・1回きり・直線・中継空き）
    if p.kind == PieceKind.A2 and (not game.a2_jump_used[p.side]) and game.a2_jump_armed[p.side]:
        r, c = src
        for dr,dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            mid = (r+dr, c+dc)
            far = (r+2*dr, c+2*dc)
            if Board.in_bounds(*(far)) and board.get(mid) is None:
                tgt = board.get(far)
                if (tgt is None) or (tgt.side != player):
                    base.append(far)
    return base

def apply_capture_effect(captured: Optional[Piece], game, mover: Side) -> None:
    """捕獲時の特殊効果。G系は『取られた時のみ発動』。A1は凍結無効の修正をここで反映。"""
    if captured is None:
        return
    # ---- G1: Freeze（相手の次ターン凍結）
    if captured.kind == PieceKind.G1:
        game.freeze_next_turn[mover] = True
        # A1: Assassin なら凍結無効
        if game.moving_piece_kind == PieceKind.A1:
            game.freeze_next_turn[mover] = False

    # ---- G2: Liberator（相手の駒1つ恒久公開を選択）
    if captured.kind == PieceKind.G2:
        defender = Side.P1 if mover == Side.P2 else Side.P2
        game.reveal_select_pending = defender   # 選ぶのは“G2を失った側”
        game.reveal_target_side    = mover      # 公開対象は“取った側”の駒

def win_after_move(dst: Cell, moved: Piece, goal_p1: List[Cell], goal_p2: List[Cell]) -> Result:
    if moved.ptype == PieceType.A:
        if moved.side == Side.P1 and dst in goal_p2:
            return Result.P1
        if moved.side == Side.P2 and dst in goal_p1:
            return Result.P2
    return Result.NONE

def draw_by_turn_limit(move_count: int) -> bool:
    return move_count >= TURN_LIMIT_TOTAL
