# -*- coding: utf-8 -*-
from __future__ import annotations
import pygame
from typing import Optional
from ..core.game import Game
from ..core.types import Side, Cell
from ..config import BOARD_N, CELL_BASE, MARGIN_BASE, SCALE

CELL = int(CELL_BASE * SCALE)
MARGIN = int(MARGIN_BASE * SCALE)

def xy_to_rc(x: int, y: int) -> Optional[Cell]:
    if x < MARGIN or y < MARGIN: return None
    c = (x - MARGIN) // CELL
    r = (y - MARGIN) // CELL
    if 0 <= r < BOARD_N and 0 <= c < BOARD_N: return int(r), int(c)
    return None

class Controller:
    def __init__(self, game: Game):
        self.game = game
        self.is_fullscreen = False

    def handle_event(self, e: pygame.event.Event, screen_set_mode) -> None:
        if e.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit

        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                pygame.quit()
                raise SystemExit
            elif e.key == pygame.K_r:
                self.game.start_placement()
            elif e.key == pygame.K_v:
                self.game.viewer_toggle()
            elif e.key == pygame.K_SPACE:
                self.game.viewer_follow_turn()
            elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.game.on_key({pygame.K_1: 1, pygame.K_2: 2,
                                  pygame.K_3: 3, pygame.K_4: 4}[e.key])
            elif e.key == pygame.K_F11:
                self.is_fullscreen = not self.is_fullscreen
                if self.is_fullscreen:
                    screen_set_mode((0, 0), pygame.FULLSCREEN)
                else:
                    from ..config import BOARD_N, CELL_BASE, MARGIN_BASE, SCALE
                    from ..ui.hud_bottom import SIDEBAR_W
                    CELL = int(CELL_BASE * SCALE)
                    MARGIN = int(MARGIN_BASE * SCALE)
                    board_w = MARGIN * 2 + CELL * BOARD_N
                    board_h = MARGIN * 2 + CELL * BOARD_N
                    screen_set_mode((board_w + SIDEBAR_W, board_h), 0)


        if e.type == pygame.MOUSEBUTTONDOWN:
            pos = e.pos
            rc = xy_to_rc(*pos)
            from ..core.phases import PlayPhase
            if isinstance(self.game.phase, PlayPhase):
                if self.game.freeze_next_turn[self.game.current]:
                    return
            self.game.on_cell_click(rc, e.button)
