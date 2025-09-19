# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Optional

from .types import Side, Result, Piece, Cell, PieceKind
from .board import Board
from . import rules

# ②: kind のカテゴリ判定ヘルパ（"A"=攻撃, "G"=ガーディアン）
def kind_cat(kind: PieceKind) -> str:
    return "A" if kind in (PieceKind.A1, PieceKind.A2) else "G"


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
        # 右クリック=自分の駒の取り消し（盤→手札に戻す）＋ クォータ返却
        if button == 3 and rc in game.board.grid:
            p = game.board.get(rc)
            if p and p.side == game.current:
                game.board.remove(rc)
                game.remaining[game.current].append(p.code)  # "A1","G2" など
                # ← ③: 返却するカテゴリの枠を +1
                game.place_quota[game.current][kind_cat(p.kind)] += 1
                game.choice_idx[game.current] = max(0, len(game.remaining[game.current]) - 1)
            return

        # どちらも残っていないなら何もしない
        if not game.remaining[Side.P1] and not game.remaining[Side.P2]:
            return

        # 現手番に残りがないなら手番交代
        if not game.remaining[game.current]:
            game.current = Side.P2 if game.current == Side.P1 else Side.P1
            return

        # 置けないセルは無視
        if not rules.valid_place_cell(game.current, rc):
            return

        # 手番側の手札から選択（まだ pop しない）
        lst = game.remaining[game.current]
        if not lst:
            return  # 念のため二重防衛

        idx = game.choice_idx[game.current] % len(lst)
        name = lst[idx]                # 例: "A1","A2","G1","G2"
        kind = PieceKind[name]         # 例: "A1" -> PieceKind.A1
        cat  = kind_cat(kind)          # ③: "A" or "G"

        # ③: クォータ枠が残っているかチェック
        if game.place_quota[game.current][cat] <= 0:
            # 枠が残っているカードへ自動フォールバック（UX向上）
            fallback = None
            for i, nm in enumerate(lst):
                kd = PieceKind(nm)
                if game.place_quota[game.current][kind_cat(kd)] > 0:
                    fallback = i
                    break
            if fallback is not None:
                game.choice_idx[game.current] = fallback
            else:
                # 本当に何も置けない→相手に交代（相手に残りがある場合）
                other = Side.P2 if game.current == Side.P1 else Side.P1
                if game.remaining[other]:
                    game.current = other
            return

        # ここで初めて札を消費
        name = lst.pop(idx)
        uid = game.alloc_uid()
        piece = Piece(uid=uid, side=game.current, kind=kind)

        # 実際に盤へ配置。失敗したら手札へ戻す（クォータはまだ減らしてない）
        if not game.board.place(rc, piece):
            lst.insert(idx, name)
            return

        # ③: 成功したので該当カテゴリのクォータを1消費
        game.place_quota[game.current][cat] -= 1

        # 双方の残数が0→プレイフェーズへ
        if not game.remaining[Side.P1] and not game.remaining[Side.P2]:
            game.to_play()
            return

        # まだ相手に残りがあれば手番交代
        other = Side.P2 if game.current == Side.P1 else Side.P1
        if game.remaining[other]:
            game.current = other

    def on_key(self, game, key) -> None:
        # 1〜4キーで手札インデックスを素早く切替
        # ③: ただし枠ゼロのカテゴリはスキップして最初の置ける札に寄せる
        if key in (1, 2, 3, 4):
            rem = game.remaining[game.current]
            if not rem:
                return
            target_i = key - 1
            if target_i < len(rem):
                nm = rem[target_i]
                kd = PieceKind(nm)
                if game.place_quota[game.current][kind_cat(kd)] > 0:
                    game.choice_idx[game.current] = target_i
                else:
                    # 置ける札を探してそこに寄せる
                    for i, nm2 in enumerate(rem):
                        kd2 = PieceKind(nm2)
                        if game.place_quota[game.current][kind_cat(kd2)] > 0:
                            game.choice_idx[game.current] = i
                            break


class PlayPhase(Phase):
    name = "play"

    def enter(self, game) -> None:
        game.selected = None
        game.move_count = 0
        game.current = Side.P1
        game.viewer_follow_turn()

        # A2 ジャンプの状態（手番ごと）
        game.a2_jump_armed = {Side.P1: False, Side.P2: False}
        game.a2_jump_used  = {Side.P1: False, Side.P2: False}

        # G2 公開関連
        game.perma_revealed.clear()
        game.reveal_select_pending = None
        game.reveal_target_side    = None

    def on_click(self, game, rc: Optional[Cell], button: int) -> None:
        # ---- G2 公開選択モード（相手駒を1つ選んで恒久公開）
        if game.reveal_select_pending is not None:
            if rc is None:
                return
            target = game.board.get(rc)
            if target and game.reveal_target_side is not None and target.side == game.reveal_target_side:
                game.perma_revealed.add(target.uid)  # uid を公開集合に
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

        # 同じマスをもう一度＝選択解除
        if rc == game.selected:
            game.selected = None
            return

        # 自駒の上をクリック＝選択対象を切り替え
        p = game.board.get(rc)
        if p and p.side == game.current:
            game.selected = rc
            return

        # ---- 移動（相手マス or 空マスへ）
        if rc in rules.legal_moves(game.board, game.selected, game.current, game):
            src = game.selected
            moving = game.board.get(src)
            game.moving_piece_kind = moving.kind  # UI/効果用の記録

            captured, moved = game.board.move(src, rc)
            game.selected = None
            game.last_move_dst = rc

            # A2：2マス跳躍を使ったらフラグを消費（armed & not used のとき）
            if moving.kind == PieceKind.A2 and not game.a2_jump_used[game.current] and game.a2_jump_armed[game.current]:
                if abs(src[0] - rc[0]) + abs(src[1] - rc[1]) == 2:
                    game.a2_jump_used[game.current] = True
                game.a2_jump_armed[game.current] = False  # 発動後は解除

            # 捕獲効果（G1 凍結 / G2 公開など）
            rules.apply_capture_effect(captured, game, game.current)

            # 捕獲フラッシュ（既存UI）
            if captured is not None:
                game.last_captured = captured
                game.last_captured_at = rc
                game.capture_flash_frames = game.capture_flash_duration

            game.move_count += 1

            # 勝敗判定
            res = rules.win_after_move(rc, moved, game.goal_p1, game.goal_p2)
            if res in (Result.P1, Result.P2):
                game.winner = int(res)
                game.to_end()
                return
            if rules.draw_by_turn_limit(game.move_count):
                game.winner = 0
                game.to_end()
                return

            # 手番交代
            game.current = Side.P2 if game.current == Side.P1 else Side.P1
            return

        # 不正移動：選択解除
        game.selected = None


class EndPhase(Phase):
    name = "end"
    def on_click(self, game, rc: Optional[Cell], button: int) -> None: ...
    def on_key(self, game, key) -> None: ...
