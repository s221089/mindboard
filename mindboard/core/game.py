# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, List, Optional, Set
from .types import Side, Result, Piece, PieceType, Cell, PieceKind
from .board import Board
from . import rules
from .phases import PlacementPhase, PlayPhase, EndPhase
from ..config import TURN_LIMIT_TOTAL, FPS

class Game:
    def __init__(self) -> None:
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
        self.winner: Optional[int] = None
        self.next_uid: int = 1 
         

        # 捕獲フラッシュ
        self.last_captured: Optional[Piece] = None
        self.last_captured_at: Optional[Cell] = None
        self.capture_flash_frames: int = 0
        self.capture_flash_duration: int = FPS * 2

        # A2 ジャンプ
        self.a2_jump_armed: Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.a2_jump_used:  Dict[Side, bool] = {Side.P1: False, Side.P2: False}
        self.moving_piece_kind: Optional[PieceKind] = None
        self.last_move_dst: Optional[Cell] = None

        # 恒久公開
        self.perma_revealed: Set[int] = set()
        self.reveal_select_pending: Optional[Side] = None
        self.reveal_target_side: Optional[Side] = None

        self.phase = PlacementPhase()
        self.start_placement()

    def alloc_uid(self) -> int:                    # ← 追加：uid発番関数
        u = self.next_uid
        self.next_uid += 1
        return u

    def start_placement(self) -> None:
        self.board.reset()
        # 各陣の初期駒：A1, A2, G1, G2
        self.remaining = {Side.P1: ["A1","A2","G1","G2"], Side.P2: ["A1","A2","G1","G2"]}
        self.choice_idx = {Side.P1: 0, Side.P2: 0}
        self.current = Side.P1
        self.viewer = Side.P1
        self.selected = None
        self.move_count = 0
        self.freeze_next_turn = {Side.P1: False, Side.P2: False}
        self.winner = None

        # 表示関連リセット
        self.last_captured = None
        self.last_captured_at = None
        self.capture_flash_frames = 0

        # 能力関連リセット
        self.a2_jump_armed = {Side.P1: False, Side.P2: False}
        self.a2_jump_used  = {Side.P1: False, Side.P2: False}
        self.moving_piece_kind = None
        self.last_move_dst = None
        self.perma_revealed.clear()
        self.reveal_select_pending = None
        self.reveal_target_side    = None
        self.next_uid = 1                          # ← リセット
        self.perma_revealed.clear()

        self.phase = PlacementPhase()
        self.phase.enter(self)

    def to_play(self) -> None:
        self.phase = PlayPhase()
        self.phase.enter(self)

    def to_end(self) -> None:
        self.phase = EndPhase()

    def on_cell_click(self, rc: Optional[Cell], button: int) -> None:
        self.phase.on_click(self, rc, button)

    def on_key(self, key) -> None:
        self.phase.on_key(self, key)

    def viewer_toggle(self) -> None:
        self.viewer = Side.P2 if self.viewer == Side.P1 else Side.P1

    def viewer_follow_turn(self) -> None:
        self.viewer = self.current

    def tick(self) -> None:
        if self.capture_flash_frames > 0:
            self.capture_flash_frames -= 1
            if self.capture_flash_frames <= 0:
                self.last_captured = None
                self.last_captured_at = None

        from .phases import PlayPhase
        if isinstance(self.phase, PlayPhase) and self.freeze_next_turn[self.current]:
            self.freeze_next_turn[self.current] = False
            self.move_count += 1
            if self.move_count >= self.turn_limit_total:
                self.winner = 0
                self.to_end()
            else:
                self.current = Side.P2 if self.current == Side.P1 else Side.P1
