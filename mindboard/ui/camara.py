# -*- coding: utf-8 -*-
from __future__ import annotations
from ..core.types import Side

class Camera:
    def __init__(self) -> None:
        self.viewer: Side = Side.P1

    def set_viewer(self, side: Side) -> None:
        self.viewer = side

    def toggle(self) -> None:
        self.viewer = Side.P2 if self.viewer == Side.P1 else Side.P1
