# -*- coding: utf-8 -*-
import pygame
from .config import FPS
from .ui.renderer import Renderer, W, H
from .core.game import Game
from .input.controller import Controller
from .ui.menu import MenuScene
from .ui.hud_bottom import HUDBottom, SIDEBAR_W
from .config import BOARD_N, CELL_BASE, MARGIN_BASE, SCALE
from .config import BOARD_N, CELL_BASE, MARGIN_BASE, SCALE  # 盤面幅を自前計算

def main():
    pygame.init()
    pygame.display.set_caption("MindBoard")
    clock = pygame.time.Clock()
    CELL = int(CELL_BASE * SCALE)
    MARGIN = int(MARGIN_BASE * SCALE)
    board_w = MARGIN * 2 + CELL * BOARD_N
    board_h = MARGIN * 2 + CELL * BOARD_N
    screen = pygame.display.set_mode(
        (board_w + SIDEBAR_W, board_h),
        pygame.DOUBLEBUF | pygame.SCALED,
        vsync=1  # SDL2/環境が対応していれば有効
        )

    # --- シーン管理 ---
    scene = "menu"  # "menu" / "game"
    game = None
    renderer = Renderer(screen)
    controller = None
    hud = None
    menu = MenuScene(
        screen,
        on_start_game=lambda: switch_to_game(),
        on_quit=lambda: quit_game()
    )

    def switch_to_game():
        nonlocal scene, game, controller, hud
        game = Game()
        controller = Controller(game)

    # --- 盤面幅を自前で計算 ---
        from .config import BOARD_N, CELL_BASE, MARGIN_BASE, SCALE
        CELL = int(CELL_BASE * SCALE)
        MARGIN = int(MARGIN_BASE * SCALE)
        board_w = MARGIN * 2 + CELL * BOARD_N

    # --- フォントは renderer に無ければ fallback ---
        font = getattr(renderer, "font", pygame.font.SysFont(None, 18))

    # --- HUD 初期化 ---
        hud = HUDBottom(game, font, screen.get_width(), screen.get_height(), board_w)

        scene = "game"

    def switch_to_menu():
        nonlocal scene
        scene = "menu"

    def quit_game():
        pygame.quit(); raise SystemExit

    # ループ
    while True:
        if scene == "menu":
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    quit_game()
                menu.handle_event(e)
            menu.draw()
            pygame.display.flip()
            clock.tick(FPS)

        elif scene == "game":
            # 先頭処理（凍結・フラッシュ寿命）
            game.tick()
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    quit_game()
                # Esc長押しで即終了ではなく、Escでメニューに戻る挙動にするならここで捕捉しても良い
                if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and game.winner is None:
                    # メニューへ戻す（任意）
                    switch_to_menu()
                    break
                if hud:
                    hud.handle_event(e)
                controller.handle_event(e, pygame.display.set_mode)
            renderer.redraw(game)
            if hud:
                hud.draw(screen)
            pygame.display.flip()


            clock.tick(FPS)
