from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from src.core.services import input_manager
from src.utils import Logger
from typing import Callable, override
from .component import UIComponent

class Slider(UIComponent):
    img_slider: Sprite
    hitbox: pg.Rect
    on_click: Callable[[], None] | None

    def __init__(
        self,
        img_path: str,
        x: int, y: int, width: int, height: int,
        left:int,right:int
    ):
        self.img_slider = Sprite(img_path, (width, height))
        self.pos=x
        self.left=left
        self.right=right
        self.y=y
        self.width=width
        self.height=height
        self.hitbox = pg.Rect(x, y, width, height)
        self.mouse_pressed=0
    @override
    def update(self, dt: float) -> None:
        if self.hitbox.collidepoint(input_manager.mouse_pos)and input_manager.mouse_down(1):
            self.mouse_pressed=1
        if input_manager.mouse_released(1):
            self.mouse_pressed=0
        if self.mouse_pressed:
            self.pos=pg.mouse.get_pos()[0]
            if self.pos<self.left:self.pos=self.left
            if self.pos>self.right:self.pos=self.right
        self.hitbox=pg.Rect(self.pos-self.width//2,self.y,self.width,self.height)
       
    def get_percent(self):
        return (self.pos-self.left)/(self.right-self.left)
    @override
    def draw(self, screen: pg.Surface) -> None:
        _ = screen.blit(self.img_slider.image, self.hitbox)
