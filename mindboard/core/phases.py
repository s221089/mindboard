# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Optional
from .types import Side, Result, Piece, PieceType, Cell, PieceKind
from .board import Board
from . import rules

class Phase:
    name: str = "base"
    def on_click(self, game, rc: Optional[Cell], button: int) -> None: ...
    def on_key(self, game, key) -> None: ...
    def enter(self, game) -> None: ...

class PlacementPhase(Phase):
    name = "place"
    def enter(self, game) -> None:
        game.selected = None

    def on_click(self, game, rc: Optional[Cell], button: int) -> None:
        if button == 3 and rc in game.board.grid:
            p = game.board.get(rc)
            if p and p.side == game.current:
                game.board.remove(rc)
                game.remaining[game.current].append(p.name)
                game.choice_idx[game.current] = max(0, len(game.remaining[game.current]) - 1)
            return
        if not game.remaining[Side.P1] and not game.remaining[Side.P2]:
            return
        if not game.remaining[game.current]:
            game.current = Side.P2 if game.current == Side.P1 else Side.P1
            return
        if not rules.valid_place_cell(game.current, rc):
            return
        lst = game.remaining[game.current]
        idx = game.choice_idx[game.current] % len(lst)
        name = lst.pop(idx)
        ptype = PieceType(name[0])
        kind = PieceKind(name)  # "A1"→PieceKind.A1 etc.
        # PlacementPhase.on_click 内（place直前）
        uid = game.alloc_uid()                                        # ← 追加 # ← 一意IDを発番
        piece = Piece(uid=uid, side=game.current, ptype=ptype, name=name, kind=kind)                           # ← 変更

        
        if not game.board.place(rc, piece):
            lst.insert(idx, name); return
        if not game.remaining[Side.P1] and not game.remaining[Side.P2]:
            game.to_play(); return
        other = Side.P2 if game.current == Side.P1 else Side.P1
        if game.remaining[other]:
            game.current = other
        
    def on_key(self, game, key) -> None:
        if key in (1,2,3,4):
            rem = game.remaining[game.current]
            if rem and key-1 < len(rem):
                game.choice_idx[game.current] = key-1

class PlayPhase(Phase):
    name = "play"
    def enter(self, game) -> None:
        game.selected = None
        game.move_count = 0
        game.current = Side.P1
        game.viewer_follow_turn()
        # A2 ジャンプの初期状態は未使用・未準備
        game.a2_jump_armed = {Side.P1: False, Side.P2: False}
        game.a2_jump_used  = {Side.P1: False, Side.P2: False}
        # 公開関連
        game.perma_revealed.clear()
        game.reveal_select_pending = None

    def on_click(self, game, rc: Optional[Cell], button: int) -> None:
        # ---- G2公開の選択モード中：相手駒を1つクリックで公開
        if game.reveal_select_pending is not None:
            if rc is None:
                return
            target = game.board.get(rc)
            if target and game.reveal_target_side is not None and target.side == game.reveal_target_side:
                game.perma_revealed.add(target.uid)     # ← uid を公開集合に追加
                game.reveal_select_pending = None
                game.reveal_target_side    = None
            return

        if button != 1 or rc is None:
            game.selected = None; return

        if game.selected is None:
            p = game.board.get(rc)
            game.selected = rc if (p and p.side == game.current) else None
            return

        if rc == game.selected:
            game.selected = None; return

        p = game.board.get(rc)
        if p and p.side == game.current:
            game.selected = rc; return

        # 移動
        if rc in rules.legal_moves(game.board, game.selected, game.current, game):
            src = game.selected
            moving = game.board.get(src)
            game.moving_piece_kind = moving.kind
            captured, moved = game.board.move(src, rc)
            game.selected = None
            game.last_move_dst = rc

            # A2：実際に2マス跳んだら使用済みにする
            if moving.kind == PieceKind.A2 and not game.a2_jump_used[game.current] and game.a2_jump_armed[game.current]:
                if abs(src[0]-rc[0]) + abs(src[1]-rc[1]) == 2:
                    game.a2_jump_used[game.current] = True
                # 成功・不成功に関わらず発動後は解除（任意：好みで）
                game.a2_jump_armed[game.current] = False

            # 捕獲効果
            rules.apply_capture_effect(captured, game, game.current)

            # 捕獲フラッシュ（既存UI用）
            if captured is not None:
                game.last_captured = captured
                game.last_captured_at = rc
                game.capture_flash_frames = game.capture_flash_duration

            game.move_count += 1

            # 勝敗
            res = rules.win_after_move(rc, moved, game.goal_p1, game.goal_p2)
            if res in (Result.P1, Result.P2):
                game.winner = int(res); game.to_end(); return
            if rules.draw_by_turn_limit(game.move_count):
                game.winner = 0; game.to_end(); return

            # 手番交代
            game.current = Side.P2 if game.current == Side.P1 else Side.P1
            return

        game.selected = None

class EndPhase(Phase):
    name = "end"
    def on_click(self, game, rc: Optional[Cell], button: int) -> None: ...
    def on_key(self, game, key) -> None: ...
