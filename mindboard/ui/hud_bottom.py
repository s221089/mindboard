# -*- coding: utf-8 -*-
"""
Right sidebar HUD:
- タイトル
- 選択中の駒の説明
- スキルボタン: A1 / A2 / A3 / キャンセル
前提:
- game は Game インスタンスで、board, selected, current などを持つ
- Game.activate_skill() / Game.cancel_arming() は A1/A2/A3 に対応済み
"""
from __future__ import annotations
import pygame
from typing import Optional
from ..core.types import PieceKind, Side, Piece

# 右サイドバーの幅
SIDEBAR_W = 600


class _Button:
    def __init__(self, rect: pygame.Rect, label: str, on_click):
        self.rect = rect
        self.label = label
        self.on_click = on_click
        self.enabled = True
        self.hovered = False

    def handle_event(self, e: pygame.event.Event):
        if not self.enabled:
            return
        if e.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.rect.collidepoint(e.pos):
                self.on_click()

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        if not self.enabled:
            bg = (120, 120, 120)
        elif self.hovered:
            bg = (70, 120, 220)
        else:
            bg = (50, 90, 180)
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, (20, 20, 40), self.rect, width=2, border_radius=10)
        text = font.render(self.label, True, (255, 255, 255))
        tx = self.rect.x + (self.rect.w - text.get_width()) // 2
        ty = self.rect.y + (self.rect.h - text.get_height()) // 2
        surface.blit(text, (tx, ty))


class HUDBottom:
    """
    盤面右の縦パネル HUD
      - 上: タイトル & 選択中の駒情報
      - 下: スキルボタン（A1/A2/A3/キャンセル）
    """
    def __init__(self, game, font: pygame.font.Font, screen_w: int, screen_h: int, board_w: int):
        self.game = game
        self.font = font

        # 右サイドバー領域（盤面の右隣を全高で専有）
        self.area = pygame.Rect(board_w, 0, SIDEBAR_W, screen_h)

        # ボタン配置
        pad = 12
        bw = self.area.w - pad * 2
        bh = 44
        gap = 10
        # 下詰めで「4ボタン」を縦に並べる
        y0 = self.area.bottom - pad - (bh * 4 + gap * 3)

        self.btn_a1 = _Button(
            pygame.Rect(self.area.x + pad, y0 + (bh + gap) * 0, bw, bh),
            "A1: 斜め移動(1回)",
            self._click_a1,
        )
        self.btn_a2 = _Button(
            pygame.Rect(self.area.x + pad, y0 + (bh + gap) * 1, bw, bh),
            "A2: 2マスジャンプ 準備",
            self._click_a2,
        )
        self.btn_a3 = _Button(
            pygame.Rect(self.area.x + pad, y0 + (bh + gap) * 2, bw, bh),
            "A3: 味方と入れ替え(1回)",
            self._click_a3,
        )
        self.btn_cancel = _Button(
            pygame.Rect(self.area.x + pad, y0 + (bh + gap) * 3, bw, bh),
            "キャンセル",
            self._click_cancel,
        )

        self.buttons = [self.btn_a1, self.btn_a2, self.btn_a3, self.btn_cancel]

    # --- ボタン押下時 ---
    def _click_a1(self):
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.side == self.game.current and p.kind == PieceKind.A1 and not self.game.a1_diag_used[p.side]:
            self.game.activate_skill()  # A1 を armed

    def _click_a2(self):
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.side == self.game.current and p.kind == PieceKind.A2 and not self.game.a2_jump_used[p.side]:
            self.game.activate_skill()  # A2 を armed

    def _click_a3(self):
        """A3: 味方と位置を1回だけ入れ替える（準備式）"""
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.side == self.game.current and p.kind == PieceKind.A3 and not self.game.a3_swap_used[p.side]:
            self.game.activate_skill()  # A3 を armed

    def _click_cancel(self):
        self.game.cancel_arming()

    # --- 有効/無効切替 ---
    def _update_enabled(self):
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.side == self.game.current:
            # getattr で安全に参照（キー未初期化クラッシュ回避）
            a1_used = getattr(self.game, "a1_diag_used", {}).get(p.side, False)
            a2_used = getattr(self.game, "a2_jump_used", {}).get(p.side, False)
            a3_used = getattr(self.game, "a3_swap_used", {}).get(p.side, False)
            self.btn_a1.enabled = (p.kind == PieceKind.A1) and (not a1_used)
            self.btn_a2.enabled = (p.kind == PieceKind.A2) and (not a2_used)
            self.btn_a3.enabled = (p.kind == PieceKind.A3) and (not a3_used)
        else:
            self.btn_a1.enabled = False
            self.btn_a2.enabled = False
            self.btn_a3.enabled = False

        self.btn_cancel.enabled = True  # キャンセルは常に押せる

    # --- HUDイベント（サイドバー内のみヒット判定） ---
    def handle_event(self, e: pygame.event.Event):
        # サイドバー外クリックは無視
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            if hasattr(e, "pos") and not self.area.collidepoint(e.pos):
                return
        for b in self.buttons:
            b.handle_event(e)

    # --- HUD描画 ---
    def draw(self, surface: pygame.Surface):
        # 背景帯
        pygame.draw.rect(surface, (18, 22, 28), self.area)
        # 左境界線
        pygame.draw.line(surface, (70, 70, 80),
                         (self.area.left, self.area.top),
                         (self.area.left, self.area.bottom), 2)

        # タイトル
        title = self.font.render("Actions", True, (240, 240, 240))
        surface.blit(title, (self.area.x + 12, self.area.y + 10))

        # 選択情報と説明
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None

        y_info = self.area.y + 40
        if p:
            side_name = "P1" if p.side == Side.P1 else "P2"
            if p.kind == PieceKind.A1:
                desc = "A1: 斜め移動を1回だけ使える"
            elif p.kind == PieceKind.A2:
                desc = "A2: 直線2マスジャンプを1回だけ使える（準備式）"
            elif p.kind == PieceKind.A3:
                desc = "A3: 味方のいるマスを選ぶと1回だけ位置を入れ替える（準備式）"
            elif p.kind == PieceKind.G1:
                desc = "G1: 取られると相手の次ターンを凍結"
            elif p.kind == PieceKind.G2:
                desc = "G2: 取られると相手の駒1つを公開できる"
            else:
                desc = p.kind.name

            s1 = f"選択: {p.kind.name} ({side_name})"
            s2 = desc
        else:
            s1 = "選択: なし"
            s2 = "駒をクリックすると説明とスキルが活性化します"

        surface.blit(self.font.render(s1, True, (220, 220, 220)), (self.area.x + 12, y_info))
        surface.blit(self.font.render(s2, True, (180, 180, 180)), (self.area.x + 12, y_info + 22))

        # 発動中インジケータ（任意）
        if p and p.side == self.game.current:
            armed_text = None
            if getattr(self.game, "a1_diag_armed", {}).get(p.side, False) and p.kind == PieceKind.A1:
                armed_text = "A1: READY"
            if getattr(self.game, "a2_jump_armed", {}).get(p.side, False) and p.kind == PieceKind.A2:
                armed_text = "A2: READY"
            if getattr(self.game, "a3_swap_armed", {}).get(p.side, False) and p.kind == PieceKind.A3:
                armed_text = "A3: READY"
            if armed_text:
                badge = self.font.render(armed_text, True, (255, 210, 60))
                surface.blit(badge, (self.area.x + 12, y_info + 48))

        # ボタン群
        self._update_enabled()
        for b in self.buttons:
            b.draw(surface, self.font)
