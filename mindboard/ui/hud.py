# -*- coding: utf-8 -*-
import pygame
from typing import Optional
from ..core.types import PieceKind, Side, Piece
from .button import Button

SIDEBAR_W = 220

class HUD:
    def __init__(self, game, font: pygame.font.Font, screen_h: int, board_w: int):
        self.game = game
        self.font = font
        self.area = pygame.Rect(board_w, 0, SIDEBAR_W, screen_h)

        # ボタン配置
        pad = 10; bw = SIDEBAR_W - pad*2; bh = 40
        y = 110
        self.btn_a1 = Button(pygame.Rect(self.area.x+pad, y, bw, bh), "A1: 斜め移動(1回)", self.click_a1)
        y += bh + 8
        self.btn_a2 = Button(pygame.Rect(self.area.x+pad, y, bw, bh), "A2: 2マスジャンプ 準備", self.click_a2)
        y += bh + 8
        self.btn_cancel = Button(pygame.Rect(self.area.x+pad, y, bw, bh), "キャンセル", self.click_cancel)

        self.buttons = [self.btn_a1, self.btn_a2, self.btn_cancel]

    # -- ボタンクリック時の処理
    def click_a1(self):
        sel = self.game.selected  # 例: (r,c)
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.kind == PieceKind.A1 and not self.game.a1_diag_used[p.side]:
            self.game.arm_a1_diag(p.side)

    def click_a2(self):
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.kind == PieceKind.A2 and not self.game.a2_jump_used[p.side]:
            self.game.arm_a2_jump(p.side)

    def click_cancel(self):
        # 現在の手番側のアーミングを解除
        self.game.cancel_arming()

    def update_enabled(self):
        # 選択中の駒で活性/非活性を切替
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p and p.side == self.game.current:
            self.btn_a1.enabled = (p.kind == PieceKind.A1) and (not self.game.a1_diag_used[p.side])
            self.btn_a2.enabled = (p.kind == PieceKind.A2) and (not self.game.a2_jump_used[p.side])
        else:
            self.btn_a1.enabled = False
            self.btn_a2.enabled = False
        # キャンセルは常にONでOK（押しても何も起こらないだけ）
        self.btn_cancel.enabled = True

    def handle_event(self, e: pygame.event.Event):
        for b in self.buttons:
            b.handle_event(e)

    def draw(self, surface: pygame.Surface):
        pygame.draw.rect(surface, (18,22,28), self.area)
        # タイトル
        title = self.font.render("Actions", True, (240,240,240))
        surface.blit(title, (self.area.x+10, self.area.y+10))

        # 選択情報
        info_y = 40
        sel = self.game.selected
        p: Optional[Piece] = self.game.board.get(sel) if sel else None
        if p:
            s = f"選択: {p.kind.name} ({'P1' if p.side==Side.P1 else 'P2'})"
        else:
            s = "選択: なし"
        surface.blit(self.font.render(s, True, (200,200,200)), (self.area.x+10, info_y)); info_y += 22

        # 残り回数表示
        for side in (Side.P1, Side.P2):
            a1_left = 0 if self.game.a1_diag_used[side] else 1
            a2_left = 0 if self.game.a2_jump_used[side] else 1
            line = f"{'P1' if side==Side.P1 else 'P2'}  A1:{a1_left}  A2:{a2_left}"
            surface.blit(self.font.render(line, True, (180,180,180)), (self.area.x+10, info_y)); info_y += 18

        # ボタン
        self.update_enabled()
        for b in self.buttons:
            b.draw(surface, self.font)
