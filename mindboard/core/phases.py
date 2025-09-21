# mindboard/core/phases.py
# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Optional
from .types import Side, Piece, Cell, PieceKind
from . import rules

def kind_cat(kind: PieceKind) -> str:
    # "A*" は A、それ以外（"G*"等）は G
    return "A" if kind.name.startswith("A") else "G"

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
        # 右クリック: 自駒を撤去 → クォータ返却 → remainingに戻す（重複なし）
        if button == 3 and rc in game.board.grid:
            p = game.board.get(rc)
            if p and p.side == game.current:
                game.board.remove(rc)
                game.place_quota[game.current][kind_cat(p.kind)] += 1
                # 取り消し時は "手札に戻す"（重複なし運用のため、無ければ append）
                if p.code not in game.remaining[game.current]:
                    game.remaining[game.current].append(p.code)
                game.choice_idx[game.current] = max(0, len(game.remaining[game.current]) - 1)
            return

        # 双方のクォータが全て0 → 何もしない
        if (game.place_quota[Side.P1]["A"] <= 0 and game.place_quota[Side.P1]["G"] <= 0 and
            game.place_quota[Side.P2]["A"] <= 0 and game.place_quota[Side.P2]["G"] <= 0):
            return

        # 現手番に置けるクォータがない → 相手へ
        if (game.place_quota[game.current]["A"] <= 0 and
            game.place_quota[game.current]["G"] <= 0):
            other = Side.P2 if game.current == Side.P1 else Side.P1
            if (game.place_quota[other]["A"] > 0 or game.place_quota[other]["G"] > 0):
                game.current = other
            return

        # 配置不許可セルは無視
        if not rules.valid_place_cell(game.current, rc):
            return

        # 手札（候補・重複なし）が空なら何もしない
        lst = game.remaining[game.current]
        if not lst:
            return

        # 候補を見る
        idx = game.choice_idx[game.current] % len(lst)
        name = lst[idx]
        kind = PieceKind[name]
        cat  = kind_cat(kind)

        # クォータが無ければ置けない → 置ける札に自動フォールバック
        if game.place_quota[game.current][cat] <= 0:
            fallback = None
            for i, nm2 in enumerate(lst):
                kd2 = PieceKind[nm2]
                if game.place_quota[game.current][kind_cat(kd2)] > 0:
                    fallback = i; break
            if fallback is not None:
                game.choice_idx[game.current] = fallback
            else:
                # 本当に置けない → 相手交代
                other = Side.P2 if game.current == Side.P1 else Side.P1
                if (game.place_quota[other]["A"] > 0 or game.place_quota[other]["G"] > 0):
                    game.current = other
            return

        # ===== ここで配置実行（重複なしのため pop で候補から消費）=====
        name = lst.pop(idx)
        kind = PieceKind[name]  # 再解決
        uid  = game.alloc_uid()
        piece = Piece(uid=uid, side=game.current, kind=kind)

        if not game.board.place(rc, piece):
            # 失敗したら戻す（重複なし維持のため insert）
            lst.insert(idx, name)
            return

        # クォータ消費
        game.place_quota[game.current][cat] -= 1

        # 双方クォータが0 → プレイへ
        if (game.place_quota[Side.P1]["A"] <= 0 and game.place_quota[Side.P1]["G"] <= 0 and
            game.place_quota[Side.P2]["A"] <= 0 and game.place_quota[Side.P2]["G"] <= 0):
            game.to_play()
            return

        # 相手にクォータが残っていれば交代
        other = Side.P2 if game.current == Side.P1 else Side.P1
        if (game.place_quota[other]["A"] > 0 or game.place_quota[other]["G"] > 0):
            game.current = other

    def on_key(self, game, key) -> None:
        # 1〜4キーで手札インデックス切替（重複なしのため単純）
        if key in (1, 2, 3, 4):
            rem = game.remaining[game.current]
            if not rem:
                return
            target_i = key - 1
            if target_i < len(rem):
                game.choice_idx[game.current] = target_i

class PlayPhase(Phase):
    name = "play"

    def enter(self, game) -> None:
        game.selected = None
        game.move_count = 0
        game.current = Side.P1
        # viewer_follow_turn() は呼ばない（反転バグ回避）

        # A2 ジャンプ状態（手番ごと）
        game.a2_jump_armed = {Side.P1: False, Side.P2: False}
        game.a2_jump_used  = {Side.P1: False, Side.P2: False}

        # G2 公開関連
        game.perma_revealed.clear()
        game.reveal_select_pending = None
        game.reveal_target_side    = None

    def on_click(self, game, rc: Optional[Cell], button: int) -> None:
        # ---- G2 公開選択モード
        if game.reveal_select_pending is not None:
            if rc is None:
                return
            target = game.board.get(rc)
            if target and game.reveal_target_side is not None and target.side == game.reveal_target_side:
                game.perma_revealed.add(target.uid)
                game.reveal_select_pending = None
                game.reveal_target_side = None
            return

        # 左クリック以外／盤外は選択解除
        if button != 1 or rc is None:
            game.selected = None
            return

        # 1回目のクリック：自駒なら選択
        if game.selected is None:
            p = game.board.get(rc)
            game.selected = rc if (p and p.side == game.current) else None
            return

        # 同じマスなら解除
        if rc == game.selected:
            game.selected = None
            return

        # 自駒の上＝選択切替
        p = game.board.get(rc)
        if p and p.side == game.current:
            game.selected = rc
            return

        # ---- 移動（敵 or 空）
        if rc in rules.legal_moves(game.board, game.selected, game.current, game):
            src = game.selected
            moving = game.board.get(src)
            game.moving_piece_kind = moving.kind

            captured, moved = game.board.move(src, rc)
            game.selected = None
            game.last_move_dst = rc

            # スキル消費（A1/A2/A3）
            game.consume_skills_after_move(src, rc, moved)

            # 捕獲効果
            rules.apply_capture_effect(captured, game, game.current)

            # 捕獲フラッシュ
            if captured is not None:
                game.last_captured = captured
                game.last_captured_at = rc
                game.capture_flash_frames = game.capture_flash_duration

            game.move_count += 1

            # 勝敗・引き分け
            from .types import Result
            res = rules.win_after_move(rc, moved, game.goal_p1, game.goal_p2)
            if res in (Result.P1, Result.P2):
                game.winner = int(res)
                game.to_end(); return
            if rules.draw_by_turn_limit(game.move_count):
                game.winner = 0
                game.to_end(); return

            # 手番交代（viewer は自動追従しない）
            prev = game.current
            game.current = Side.P2 if game.current == Side.P1 else Side.P1
            game.a1_diag_armed[prev] = False
            game.a2_jump_armed[prev] = False

        # 不正移動：解除
        game.selected = None

class EndPhase(Phase):
    name = "end"
    def on_click(self, game, rc: Optional[Cell], button: int) -> None: ...
    def on_key(self, game, key) -> None: ...
