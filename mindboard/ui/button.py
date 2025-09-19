# -*- coding: utf-8 -*-
import pygame
from typing import Callable, Tuple

class Button:
    def __init__(self, rect: pygame.Rect, label: str, on_click: Callable[[], None]):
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
        # 背景色：enabled/hover/disabled
        if not self.enabled:
            bg = (120,120,120)
        elif self.hovered:
            bg = (70,120,220)
        else:
            bg = (50,90,180)
        pygame.draw.rect(surface, bg, self.rect, border_radius=8)
        pygame.draw.rect(surface, (20,20,40), self.rect, width=2, border_radius=8)

        text = font.render(self.label, True, (255,255,255))
        tx = self.rect.x + (self.rect.w - text.get_width())//2
        ty = self.rect.y + (self.rect.h - text.get_height())//2
        surface.blit(text, (tx, ty))
