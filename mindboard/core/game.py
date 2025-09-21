# mindboard/core/game.py
# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, List, Optional, Set
from .types import Side, Result, Piece, Cell, PieceKind
from .board import Board
from . import rules
from .phases import PlacementPhase, PlayPhase, EndPhase, Phase
from ..config import TURN_LIMIT_TOTAL, FPS


class Game:
    def __init__(self) -> None:
        # 盤・基本状態
        self.board = Board()
        self.goal_p1, self.goal_p2 = rules.compute_fixed_goals()
        self.current: Side = Side.P1
        self.viewer: Side = Side.P1
        self.selected: Optional[Cell] = None
        self.move_count: int = 0
        self.turn_limit_total = TURN_LIMIT_TOTAL
        self.freeze_next_turn: Dict[Side, bool] = {Side.P1: False, Side.P2: False}

        # ドラフト/配置用
        self.remaining: Dict[Side, List[str]] = {Side.P1: [], Side.P2: []}  # 候補（重複なし）
        self.place_quota = {
            Side.P1: {"A": 2, "G": 2},
            Side.P2: {"A": 2, "G": 2},
        }
        self.choice_idx: Dict[Side, int] = {Side.P1: 0, Side.P2: 0}

        # 勝敗・ID
        self.winner: Optional[int] = None  # None:進行中 / 0:引分 / 1:P1 / 2:P2
        self.next_uid: int = 1

        # 表示・スキル・公開
        self._reset_display()
        self._reset_skills()
        self.perma_revealed: Set[int] = set()
        self.reveal_select_pending: Optional[Side] = None
        self.reveal_target_side: Optional[Side] = None

        # フェーズ
        self.phase: Phase = PlacementPhase()
        self.start_placement()

    # ===== 内部ユーティリティ =====
    def _reset_display(self) -> None:
        self.last_captured: Optional[Piece] = None
        self.last_captured_at: Optional[Cell] = None
        self.capture_flash_frames: int = 0
        self.capture_flash_duration: int = FPS * 2

    def _reset_skills(self) -> None:
        self.a1_diag_armed: Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a1_diag_used:  Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a2_jump_armed: Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a2_jump_used:  Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a3_swap_armed: Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a3_swap_used:  Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.moving_piece_kind: Optional[PieceKind] = None
        self.last_move_dst: Optional[Cell] = None

    def _reset_reveal(self) -> None:
        self.perma_revealed.clear()
        self.reveal_select_pending = None
        self.reveal_target_side = None

    def _reset_uid(self) -> None:
        self.next_uid = 1

    # ===== ターン =====
    def _advance_turn(self) -> None:
        self.move_count += 1
        if self.move_count >= self.turn_limit_total:
            self.winner = 0
            self.to_end()
            return
        self.current = Side.P2 if self.current == Side.P1 else Side.P1
        # self.viewer_follow_turn()  # ←視点反転バグ回避のため自動追従しない

    def alloc_uid(self) -> int:
        u = self.next_uid
        self.next_uid += 1
        return u

    # ===== フェーズ遷移 =====
    def start_placement(self) -> None:
        """候補＝全PieceKind、A/Gクォータを2にリセット（重複なしドラフト）"""
        self.board.reset()

        # 候補（重複なし）：列挙から自動生成
        all_names = [k.name for k in PieceKind]  # 例: ["A1","A2","A3","G1","G2",...]
        self.remaining = {
            Side.P1: list(all_names),
            Side.P2: list(all_names),
        }
        self.choice_idx = {Side.P1: 0, Side.P2: 0}

        # クォータ（A:2,G:2）
        self.place_quota = {
            Side.P1: {"A": 2, "G": 2},
            Side.P2: {"A": 2, "G": 2},
        }

        # 基本状態
        self.current = Side.P1
        self.viewer = Side.P1
        self.selected = None
        self.move_count = 0
        self.freeze_next_turn = {Side.P1: False, Side.P2: False}
        self.winner = None

        # リセット群
        self._reset_display()
        self._reset_skills()
        self._reset_reveal()
        self._reset_uid()

        # フェーズ入場
        self.phase = PlacementPhase()
        self.phase.enter(self)

    def to_play(self) -> None:
        self.phase = PlayPhase()
        self.phase.enter(self)

    def to_end(self) -> None:
        self.phase = EndPhase()

    # ===== 入力委譲 =====
    def on_cell_click(self, rc: Optional[Cell], button: int) -> None:
        self.phase.on_click(self, rc, button)

    def on_key(self, key) -> None:
        self.phase.on_key(self, key)

    # ===== ビューア =====
    def viewer_toggle(self) -> None:
        self.viewer = Side.P2 if self.viewer == Side.P1 else Side.P1

    def viewer_follow_turn(self) -> None:
        self.viewer = self.current

    # ===== スキルUI =====
    def activate_skill(self) -> bool:
        if self.selected is None:
            return False
        piece = self.board.get(self.selected)
        if not piece or piece.side != self.current:
            return False

        if piece.kind == PieceKind.A1 and not self.a1_diag_used[self.current]:
            self.a1_diag_armed[self.current] = True
            return True

        if piece.kind == PieceKind.A2 and not self.a2_jump_used[self.current]:
            self.a2_jump_armed[self.current] = True
            return True

        if piece.kind == PieceKind.A3 and not self.a3_swap_used[self.current]:
            self.a3_swap_armed[self.current] = True
            return True

        return False

    def cancel_arming(self) -> None:
        self.a1_diag_armed[self.current] = False
        self.a2_jump_armed[self.current] = False
        self.a3_swap_armed[self.current] = False

    # ===== スキル消費 =====
    def consume_skills_after_move(self, src: Cell, dst: Cell, moved_piece: Piece) -> None:
        side = moved_piece.side
        dr = dst[0] - src[0]
        dc = dst[1] - src[1]

        # A1: 斜め1マス
        if self.a1_diag_armed[side] and abs(dr) == 1 and abs(dc) == 1:
            self.a1_diag_used[side] = True
            self.a1_diag_armed[side] = False

        # A2: 直線2マス
        if self.a2_jump_armed[side] and (
            (abs(dr) == 2 and dc == 0) or (abs(dc) == 2 and dr == 0)
        ):
            self.a2_jump_used[side] = True
            self.a2_jump_armed[side] = False

        # A3: スワップ成立（移動後に src に味方がいる）
        if self.a3_swap_armed.get(side) and moved_piece.kind == PieceKind.A3:
            stayed = self.board.get(src)
            if stayed is not None and stayed.side == side:
                self.a3_swap_used[side] = True
                self.a3_swap_armed[side] = False

    # ===== 毎フレーム =====
    def tick(self) -> None:
        # 捕獲フラッシュ
        if self.capture_flash_frames > 0:
            self.capture_flash_frames -= 1
            if self.capture_flash_frames <= 0:
                self.last_captured = None
                self.last_captured_at = None

        # 凍結：スキップ実行
        if isinstance(self.phase, PlayPhase) and self.freeze_next_turn[self.current]:
            print("[DEBUG] freeze-skip fired for", self.current)
            self.freeze_next_turn[self.current] = False
            self._advance_turn()
