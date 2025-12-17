from __future__ import annotations
import pygame as pg
from .entity import Entity
from src.core.services import input_manager
from src.utils import Position, PositionCamera, GameSettings, Logger
from src.core import GameManager
import math
from typing import override
from src.utils import Direction
class Player(Entity):
    speed: float = 4.0 * GameSettings.TILE_SIZE
    game_manager: GameManager
    teleported:bool
    def __init__(self, x: float, y: float, game_manager: GameManager) -> None:
        super().__init__(x, y, game_manager)
        self.teleported=0
    @override
    def update(self, dt: float) -> None:
        dis = Position(0, 0)
        '''
        [TODO HACKATHON 2]
        Calculate the distance change, and then normalize the distance
        
        [TODO HACKATHON 4]
        Check if there is collision, if so try to make the movement smooth
        Hint #1 : use entity.py _snap_to_grid function or create a similar function
        Hint #2 : Beware of glitchy teleportation, you must do
                    1. Update X
                    2. If collide, snap to grid
                    3. Update Y
                    4. If collide, snap to grid
                  instead of update both x, y, then snap to grid
        
        if input_manager.key_down(pg.K_LEFT) or input_manager.key_down(pg.K_a):
            dis.x -= ...
        if input_manager.key_down(pg.K_RIGHT) or input_manager.key_down(pg.K_d):
            dis.x += ...
        if input_manager.key_down(pg.K_UP) or input_manager.key_down(pg.K_w):
            dis.y -= ...
        if input_manager.key_down(pg.K_DOWN) or input_manager.key_down(pg.K_s):
            dis.y += ...
        
        self.position = ...
        '''
        if input_manager.key_down(pg.K_LEFT) or input_manager.key_down(pg.K_a):
            dis.x-=self.speed
            self.animation.switch("left")
            self.direction=Direction.LEFT
        if input_manager.key_down(pg.K_RIGHT) or input_manager.key_down(pg.K_d):
            dis.x+=self.speed
            self.animation.switch('right')
            self.direction=Direction.RIGHT
        if input_manager.key_down(pg.K_UP) or input_manager.key_down(pg.K_w):
            dis.y-=self.speed
            self.animation.switch("up")
            self.direction=Direction.UP
        if input_manager.key_down(pg.K_DOWN) or input_manager.key_down(pg.K_s):
            dis.y+=self.speed
            self.animation.switch('down')
            self.direction=Direction.DOWN
        


        if dis.distance_to(Position(0,0))>self.speed:
            dis*=self.speed/dis.distance_to(Position(0,0))
        dis*=dt
        self.position.x+=dis.x  
        self.animation.update_pos(self.position)
        if self.game_manager.check_collision(self.animation.rect):
            #print("COLLISION")
            self.position.x-=dis.x
            #self.position.x=Entity._snap_to_grid(self.position.x)
        
        self.position.y+=dis.y
        self.animation.update_pos(self.position)
        if self.game_manager.check_collision(self.animation.rect):
            self.position.y-=dis.y*1.0
            #self.position.y=Entity._snap_to_grid(self.position.y)
        # Check teleportation
        tp = self.game_manager.current_map.check_teleport(self.position)
        if tp :
            if not self.teleported: 
                self.teleported=1
                dest = tp.destination
                self.game_manager.switch_map(dest)
                #self.position+=dis*1000
        else :self.teleported=0
        super().update(dt)

    @override
    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        
    @override
    def to_dict(self) -> dict[str, object]:
        return super().to_dict()
    
    @property
    @override
    def camera(self) -> PositionCamera:
        return PositionCamera(int(self.position.x) - GameSettings.SCREEN_WIDTH // 2, int(self.position.y) - GameSettings.SCREEN_HEIGHT // 2)
            
    @classmethod
    @override
    def from_dict(cls, data: dict[str, object], game_manager: GameManager) -> Player:
        return cls(data["x"] * GameSettings.TILE_SIZE, data["y"] * GameSettings.TILE_SIZE, game_manager)

