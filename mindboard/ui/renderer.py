# mindboard/ui/renderer.py
# -*- coding: utf-8 -*-
import os
import pygame
from typing import Tuple

from ..config import SCALE, BOARD_N, CELL_BASE, MARGIN_BASE
from ..constants import *
from ..core.types import Side, Cell, PieceKind
from ..core.rules import legal_moves
from ..core.game import Game

CELL = int(CELL_BASE * SCALE)
MARGIN = int(MARGIN_BASE * SCALE)
W = H = MARGIN * 2 + CELL * BOARD_N


def rc_to_xy(r: int, c: int) -> Tuple[int, int]:
    return MARGIN + c * CELL, MARGIN + r * CELL


def load_font(size: int) -> pygame.font.Font:
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return pygame.font.Font(p, size)
            except Exception:
                pass
        ap = os.path.join(os.path.dirname(__file__), "assets", "fonts", p)
        if os.path.exists(ap):
            try:
                return pygame.font.Font(ap, size)
            except Exception:
                pass
    return pygame.font.SysFont(None, size)


def load_sprite(name: str, size: int) -> pygame.Surface:
    path = os.path.join(os.path.dirname(__file__), "assets", "sprites", name)
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(img, (size, size))


def make_fallback_unknown(size: int) -> pygame.Surface:
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surf, (90, 90, 100, 180), (size // 2, size // 2), size // 2 - 4)
    font = pygame.font.SysFont(None, max(16, size // 2))
    q = font.render("?", True, (250, 250, 255))
    surf.blit(q, q.get_rect(center=(size // 2, size // 2)))
    return surf


class Renderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font = load_font(int(24 * SCALE))
        self.bigfont = load_font(int(36 * SCALE))
        self.small = load_font(int(18 * SCALE))

        # 駒スプライト（A1/A2/G1/G2 x 2色）
        def sp(n: str) -> pygame.Surface:
            return load_sprite(n, CELL - 10)

        self.sprites = {
            (1, "A1"): sp("attacker1_blue.png"),
            (1, "A2"): sp("attacker2_blue.png"),
            (2, "A1"): sp("attacker1_red.png"),
            (2, "A2"): sp("attacker2_red.png"),
            (1, "G1"): sp("guardian1_blue.png"),
            (1, "G2"): sp("guardian2_blue.png"),
            (2, "G1"): sp("guardian1_red.png"),
            (2, "G2"): sp("guardian2_red.png"),
        }
        unknown_path = os.path.join(os.path.dirname(__file__), "assets", "sprites", "unknown.png")
        self.unknown_sprite = (
            load_sprite("unknown.png", CELL - 14)
            if os.path.exists(unknown_path)
            else make_fallback_unknown(CELL - 14)
        )

    def draw_grid(self) -> None:
        for i in range(BOARD_N + 1):
            x = MARGIN + i * CELL
            y = MARGIN + i * CELL
            pygame.draw.line(self.screen, GRID_COLOR, (x, MARGIN), (x, MARGIN + CELL * BOARD_N), 1)
            pygame.draw.line(self.screen, GRID_COLOR, (MARGIN, y), (MARGIN + CELL * BOARD_N, y), 1)

    def draw_goal_markers(self, goals, color) -> None:
        for (r, c) in goals:
            x, y = rc_to_xy(r, c)
            pad = int(10 * SCALE)
            pygame.draw.rect(self.screen, color, (x + pad, y + pad, CELL - 2 * pad, CELL - 2 * pad), 3)
            cx, cy = x + CELL // 2, y + CELL // 2
            pygame.draw.line(self.screen, color, (cx - 8, cy), (cx + 8, cy), 2)
            pygame.draw.line(self.screen, color, (cx, cy - 8), (cx, cy + 8), 2)

    def draw_pieces(self, game: Game) -> None:
        for (r, c), piece in game.board.grid.items():
            x, y = rc_to_xy(r, c)
            cx, cy = x + CELL // 2, y + CELL // 2

            # 恒久公開なら相手視点でも実体表示
            visible_to_all = piece.uid in game.perma_revealed
            if piece.side == game.viewer or visible_to_all:
                key = (piece.side.value, piece.code)  # ← ここを value / code に
                sprite = self.sprites.get(key, self.unknown_sprite)
            else:
                sprite = self.unknown_sprite

            self.screen.blit(sprite, sprite.get_rect(center=(cx, cy)))

            # 自分の駒はラベル表示
            if piece.side == game.viewer:
                t = self.small.render(piece.code, True, (10, 10, 12))  # name→code
                self.screen.blit(t, t.get_rect(center=(cx + CELL // 3, cy + CELL // 3)))

    def draw_selection_and_moves(self, game: Game) -> None:
        if game.selected is None or game.winner is not None or game.phase.name != "play":
            return
        r, c = game.selected
        x, y = rc_to_xy(r, c)
        pygame.draw.rect(self.screen, SEL_COLOR, (x + 2, y + 2, CELL - 4, CELL - 4), 3)
        for nr, nc in legal_moves(game.board, (r, c), game.current, game):
            x2, y2 = rc_to_xy(nr, nc)
            pygame.draw.rect(self.screen, MOVE_COLOR, (x2 + 6, y2 + 6, CELL - 12, CELL - 12), 2)

    def draw_capture_flash(self, game: Game) -> None:
        if game.capture_flash_frames <= 0 or game.last_captured is None:
            return
        msg = f"Captured: P{game.last_captured.side.value} {game.last_captured.code}"  # value / code
        banner = self.bigfont.render(msg, True, (255, 255, 255))
        pad = int(8 * SCALE)
        bw, bh = banner.get_width() + pad * 2, banner.get_height() + pad * 2
        pygame.draw.rect(self.screen, (30, 30, 40, 200), (MARGIN, MARGIN - bh - 6, bw, bh))
        self.screen.blit(banner, (MARGIN + pad, MARGIN - bh - 6 + pad))

    def draw_ui(self, game: Game) -> None:
        if game.phase.name == "place":
            title = self.bigfont.render(
                f"配置フェーズ  Player {game.current.value}  |  表示視点: P{game.viewer.value}",
                True,
                TURN_COLORS[game.current.value],
            )
            self.screen.blit(title, (MARGIN, 4))
            rem = game.remaining[game.current]
            info = "残り: " + (" ".join(rem) if rem else "なし")
            t = self.font.render(info, True, TEXT_COLOR)
            self.screen.blit(t, (MARGIN, 4 + int(40 * SCALE)))
            if rem:
                name = rem[game.choice_idx[game.current] % len(rem)]
                sel = self.small.render(f"選択中: {name}（1-4で切替）", True, TEXT_COLOR)
                self.screen.blit(sel, (MARGIN, 4 + int(70 * SCALE)))

        elif game.phase.name == "play":
            turn_text = (
                f"ターン {game.move_count+1}/{game.turn_limit_total}  |  "
                f"Player {game.current.value} の番  |  表示視点: P{game.viewer.value}"
            )
            t = self.bigfont.render(turn_text, True, TURN_COLORS[game.current.value])
            self.screen.blit(t, (MARGIN, 4))

            tips = []

            # G2公開ヒント
            if game.reveal_select_pending is not None:
                chooser = game.reveal_select_pending.value
                target_side = game.reveal_target_side.value if game.reveal_target_side is not None else "?"
                tips.append(f"G2効果: Player {chooser} が Player {target_side} の駒を1つクリックして恒久公開")

            hint = self.small.render(" / ".join(tips), True, TEXT_COLOR)
            self.screen.blit(hint, (MARGIN, 4 + int(40 * SCALE)))

        else:
            if game.winner == 0:
                t = self.bigfont.render("引き分け！（ターン上限到達）", True, (240, 240, 240))
                self.screen.blit(t, (MARGIN, 4))
            elif game.winner in (1, 2):
                color = TURN_COLORS[game.winner]  # ← ここで確実に int
                t = self.bigfont.render(f"Player {game.winner} の勝ち！", True, color)
                self.screen.blit(t, (MARGIN, 4))
            else:
                # 念のため None や異常値へのフォールバック
                color = TURN_COLORS[1]
                t = self.bigfont.render("勝敗不明（デバッグ）", True, color)
                self.screen.blit(t, (MARGIN, 4))

        # 画面下ヘルプ
        h = self.font.render(
            "左クリック: 選択/移動 | V:視点 | Space:手番追従 | R:リセット | J:A2ジャンプ | Esc:終了/戻る",
            True,
            TEXT_COLOR,
        )
        self.screen.blit(h, (MARGIN, H - MARGIN + 6))

    def redraw(self, game: Game) -> None:
        self.screen.fill(BG_COLOR)
        self.draw_grid()
        self.draw_pieces(game)
        self.draw_goal_markers(game.goal_p1, GOAL1_COLOR)
        self.draw_goal_markers(game.goal_p2, GOAL2_COLOR)
        self.draw_selection_and_moves(game)
        self.draw_capture_flash(game)
        self.draw_ui(game)
        pygame.display.flip()
