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
        self.remaining: Dict[Side, List[str]] = {Side.P1: [], Side.P2: []}
        self.choice_idx: Dict[Side, int] = {Side.P1: 0, Side.P2: 0}
        self.winner: Optional[int] = None  # None:進行中 / 0:引き分け / 1:P1勝ち / 2:P2勝ち
        self.next_uid: int = 1  # 駒IDの採番

        # 初期配置制約（必要なら使用）
        self.place_quota = {
            Side.P1: {"A": 2, "G": 2},
            Side.P2: {"A": 2, "G": 2},
        }

        # --- 表示系 ---
        self._reset_display()

        # --- スキル状態 ---
        self._reset_skills()

        # --- 公開系（恒久公開やG2公開の状態）---
        self.perma_revealed: Set[int] = set()
        self.reveal_select_pending: Optional[Side] = None
        self.reveal_target_side: Optional[Side] = None

        # --- フェーズを作ってから配置開始 ---
        self.phase: Phase = PlacementPhase()
        self.start_placement()

    # ===== 内部ユーティリティ: リセット群 =====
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
        self.moving_piece_kind: Optional[PieceKind] = None
        self.last_move_dst: Optional[Cell] = None

    def _reset_reveal(self) -> None:
        self.perma_revealed.clear()
        self.reveal_select_pending = None
        self.reveal_target_side = None

    def _reset_uid(self) -> None:
        self.next_uid = 1

    # ===== ターン駆動 =====
    def _advance_turn(self) -> None:
        """ターンを1つ進める（手数カウント→引き分け判定→手番交代→視点追従）"""
        self.move_count += 1
        if self.move_count >= self.turn_limit_total:
            self.winner = 0  # 引き分け
            self.to_end()
            return
        self.current = Side.P2 if self.current == Side.P1 else Side.P1
        self.viewer_follow_turn()

    def alloc_uid(self) -> int:
        u = self.next_uid
        self.next_uid += 1
        return u

    # ===== フェーズ遷移 =====
    def start_placement(self) -> None:
        # 盤面リセット
        self.board.reset()

        # 残り駒（UIの選択回転などで使用。例: ["A1","A2","G1","G2"]）
        self.remaining = {
            Side.P1: ["A1", "A2", "G1", "G2"],
            Side.P2: ["A1", "A2", "G1", "G2"],
        }
        self.choice_idx = {Side.P1: 0, Side.P2: 0}

        # 基本状態
        self.current = Side.P1
        self.viewer = Side.P1
        self.selected = None
        self.move_count = 0
        self.freeze_next_turn = {Side.P1: False, Side.P2: False}
        self.winner = None

        # 表示・スキル・公開・UID の初期化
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

    # ===== 入力ハンドラ（フェーズに委譲）=====
    def on_cell_click(self, rc: Optional[Cell], button: int) -> None:
        self.phase.on_click(self, rc, button)

    def on_key(self, key) -> None:
        self.phase.on_key(self, key)

    # ===== ビューア（表示側） =====
    def viewer_toggle(self) -> None:
        self.viewer = Side.P2 if self.viewer == Side.P1 else Side.P1

    def viewer_follow_turn(self) -> None:
        self.viewer = self.current

    # ===== スキル：UIボタンやキーから呼ぶ =====
    def activate_skill(self) -> bool:
        """
        選択中の自駒が A1/A2 なら「アーム」する。
        - A1: 斜め1回（未使用時のみ）
        - A2: 2マスジャンプ（未使用時のみ）
        戻り値: 成功したら True
        """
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

        return False

    def cancel_arming(self) -> None:
        """現在手番側のスキル準備状態を解除"""
        self.a1_diag_armed[self.current] = False
        self.a2_jump_armed[self.current] = False

    # ===== スキル消費：実際の移動が成立した後に呼ぶ =====
    def consume_skills_after_move(self, src: Cell, dst: Cell, moved_piece: Piece) -> None:
        """
        実際に該当する移動をした場合のみ、armed → used へ遷移して消費。
        - A1: 斜め1マス移動（|dr|=|dc|=1）
        - A2: 直線2マス移動（(2,0) or (0,2)）
        """
        side = moved_piece.side
        dr = dst[0] - src[0]
        dc = dst[1] - src[1]

        # A1 斜め1マス
        if self.a1_diag_armed[side] and abs(dr) == 1 and abs(dc) == 1:
            self.a1_diag_used[side] = True
            self.a1_diag_armed[side] = False

        # A2 直線2マス
        if self.a2_jump_armed[side] and (
            (abs(dr) == 2 and dc == 0) or (abs(dc) == 2 and dr == 0)
        ):
            self.a2_jump_used[side] = True
            self.a2_jump_armed[side] = False

    # ===== 毎フレーム更新（フラッシュ＆凍結スキップ）=====
    def tick(self) -> None:
        # 捕獲フラッシュの更新
        if self.capture_flash_frames > 0:
            self.capture_flash_frames -= 1
            if self.capture_flash_frames <= 0:
                self.last_captured = None
                self.last_captured_at = None

        # 凍結：現在手番がスキップ対象なら、このフレームで即スキップ
        if isinstance(self.phase, PlayPhase) and self.freeze_next_turn[self.current]:
            # 一度だけ有効：消費してからターンを進める
            self.freeze_next_turn[self.current] = False
            self._advance_turn()
