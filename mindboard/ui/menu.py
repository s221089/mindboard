# -*- coding: utf-8 -*-
import pygame, os
from typing import Callable, List, Tuple
from ..config import SCALE, BOARD_N, CELL_BASE, MARGIN_BASE, FPS
from ..constants import BG_COLOR, TEXT_COLOR, TURN_COLORS, FONT_CANDIDATES

CELL = int(CELL_BASE * SCALE)
MARGIN = int(MARGIN_BASE * SCALE)
W = H = MARGIN * 2 + CELL * BOARD_N

def load_font(size: int) -> pygame.font.Font:
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return pygame.font.Font(p, size)
            except:
                pass
        ap = os.path.join(os.path.dirname(__file__), "assets", "fonts", p)
        if os.path.exists(ap):
            try:
                return pygame.font.Font(ap, size)
            except:
                pass
    return pygame.font.SysFont(None, size)

class Button:
    def __init__(self, rect: pygame.Rect, label: str, on_click: Callable[[], None]):
        self.rect = rect
        self.label = label
        self.on_click = on_click
        self.hover = False

    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        base = (40, 45, 60)
        hover = (60, 70, 100)
        color = hover if self.hover else base
        pygame.draw.rect(screen, color, self.rect, border_radius=12)
        pygame.draw.rect(screen, (120, 135, 180), self.rect, width=2, border_radius=12)
        text = font.render(self.label, True, (240, 240, 250))
        screen.blit(text, text.get_rect(center=self.rect.center))

    def handle_mouse(self, pos, pressed):
        self.hover = self.rect.collidepoint(pos)
        if self.hover and pressed[0]:
            self.on_click()

class MenuScene:
    """
    シンプルなメニューシーン。
    state: "menu" / "howto"
    """
    def __init__(self, screen: pygame.Surface, on_start_game: Callable[[], None], on_quit: Callable[[], None]):
        self.screen = screen
        self.state = "menu"
        self.title_font = load_font(int(48 * SCALE))
        self.btn_font   = load_font(int(28 * SCALE))
        self.small      = load_font(int(18 * SCALE))

        cx = W // 2
        btn_w, btn_h = int(360 * SCALE), int(64 * SCALE)
        gap = int(20 * SCALE)
        top = H//2 - btn_h*2 - gap

        self.buttons: List[Button] = [
            Button(pygame.Rect(cx - btn_w//2, top + (btn_h+gap)*0, btn_w, btn_h), "ゲーム開始", on_start_game),
            Button(pygame.Rect(cx - btn_w//2, top + (btn_h+gap)*1, btn_w, btn_h), "遊び方", self._to_howto),
            Button(pygame.Rect(cx - btn_w//2, top + (btn_h+gap)*2, btn_w, btn_h), "終了", on_quit),
        ]

    def _to_howto(self):
        self.state = "howto"

    def _to_menu(self):
        self.state = "menu"

    def draw(self):
        self.screen.fill(BG_COLOR)

        if self.state == "menu":
            title = self.title_font.render("MindBoard", True, TURN_COLORS[1])
            self.screen.blit(title, title.get_rect(center=(W//2, int(MARGIN*1.2))))

            sub = self.small.render("心理戦ボードゲーム - Hidden Info & Freeze MVP", True, TEXT_COLOR)
            self.screen.blit(sub, sub.get_rect(center=(W//2, int(MARGIN*1.2)+int(42*SCALE))))

            for btn in self.buttons:
                btn.draw(self.screen, self.btn_font)

            hint = self.small.render("Enter: ゲーム開始 / Esc: 終了", True, (200,200,210))
            self.screen.blit(hint, hint.get_rect(center=(W//2, H - MARGIN//2)))

        else:  # howto
            title = self.title_font.render("遊び方", True, TURN_COLORS[2])
            self.screen.blit(title, title.get_rect(center=(W//2, int(MARGIN*1.2))))

            lines = [
                "・各プレイヤーは A(攻撃者)×2, G(守護者)×2 を自陣2段に配置",
                "・相手駒は常に不明表示（unknown.png）",
                "・自分のAが相手ゴールに到達で勝ち",
                "・Gを捕獲すると『取った側の次ターンが凍結』",
                "・ターン上限で引き分け",
                "",
                "操作: 1-4駒選択 / クリックで配置と移動 / V視点切替 / Space手番追従 / Rリセット",
                "",
                "Enter: メニューに戻る",
            ]
            y = int(MARGIN*1.8)
            for s in lines:
                t = self.btn_font.render(s, True, TEXT_COLOR)
                self.screen.blit(t, (int(MARGIN*0.8), y))
                y += int(32 * SCALE)

    def handle_event(self, e: pygame.event.Event):
        if self.state == "menu":
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    self.buttons[0].on_click()  # Start
                elif e.key == pygame.K_ESCAPE:
                    self.buttons[2].on_click()  # Quit
            if e.type == pygame.MOUSEMOTION:
                pos = e.pos
                for btn in self.buttons:
                    btn.hover = btn.rect.collidepoint(pos)
            if e.type == pygame.MOUSEBUTTONDOWN:
                pos = e.pos
                pressed = pygame.mouse.get_pressed()
                for btn in self.buttons:
                    btn.handle_mouse(pos, pressed)
        else:
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                    self._to_menu()
