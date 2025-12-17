import pygame as pg
import math
from typing import Callable
from src.utils import GameSettings

class BattleTransition:
    def __init__(self, current_screen: pg.Surface, on_finish_callback: Callable[[], None]):

        self.original_image = current_screen.copy()
        self.on_finish = on_finish_callback
        self.active = True
        
  
        self.center = (GameSettings.SCREEN_WIDTH // 2, GameSettings.SCREEN_HEIGHT // 2)
        

        self.radius = math.hypot(GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT) + 50
        
   
        self.global_angle = 0      
        self.blade_width = 0       
        
        self.rotate_speed = 200     
        self.expand_speed = 100     

    def update(self, dt: float):
        if not self.active:
            return

        self.global_angle += self.rotate_speed * dt
        
        self.blade_width += self.expand_speed * dt
        
        if self.blade_width >= 85:
            self.blade_width = 85 
            self.active = False
            self.on_finish()

    def draw(self, screen: pg.Surface):
        screen.blit(self.original_image, (0, 0))
        
        num_blades = 5
        
        for i in range(num_blades):
            start_angle = i * (360 / num_blades) + self.global_angle
            
            end_angle = start_angle + self.blade_width
            
            p1 = self.center
            
            rad_start = math.radians(start_angle)
            p2_x = self.center[0] + math.cos(rad_start) * self.radius
            p2_y = self.center[1] + math.sin(rad_start) * self.radius
            p2 = (p2_x, p2_y)
            
            rad_end = math.radians(end_angle)
            p3_x = self.center[0] + math.cos(rad_end) * self.radius
            p3_y = self.center[1] + math.sin(rad_end) * self.radius
            p3 = (p3_x, p3_y)
            
            pg.draw.polygon(screen, (0, 0, 0), [p1, p2, p3])
            
            pg.draw.line(screen, (0, 0, 0), p1, p2, 2)
            pg.draw.line(screen, (0, 0, 0), p1, p3, 2)