import pygame as pg  # 記得 import pygame
from src.entities.entity import Entity
from src.core import GameManager
from src.utils import Position, Direction, GameSettings, PositionCamera
from typing import override

class OnlinePlayer(Entity):
    def __init__(self, x: float, y: float, game_manager: GameManager) -> None:
        super().__init__(x, y, game_manager)
        
        # --- [新增] 聊天氣泡相關屬性 ---
        self.chat_text: str | None = None
        self.chat_timer: float = 0.0
        self.chat_font = pg.font.Font("assets/fonts/Minecraft.ttf", 14) # 載入字體
        
    def set_chat_bubble(self, text: str, duration: float = 5.0):
        """
        外部呼叫此函式來設定頭頂文字
        """
        self.chat_text = text
        self.chat_timer = duration

    def update_from_server(self, x: float, y: float, direction_str: str, is_moving: bool, dt: float): # 注意這裡我移除了 dt, 因為 dt 應該在 update 用
        """
        這個函式專門給 GameScene 用來灌入資料
        """
        # 1. 更新位置
        self.position = Position(x, y)
        self.animation.update_pos(self.position)

        # 2. 更新方向
        if direction_str:
            dir_lower = direction_str.lower()
            
            if self.direction.name.lower() != dir_lower:
                if dir_lower == "left": self.direction = Direction.LEFT
                elif dir_lower == "right": self.direction = Direction.RIGHT
                elif dir_lower == "up": self.direction = Direction.UP
                elif dir_lower == "down": self.direction = Direction.DOWN
                
                self.animation.switch(dir_lower)

        # 3. 如果正在移動，才播放動畫 (這裡只是切換 frame，實際 update 建議放下面)
        if is_moving:
            self.animation.update(dt) 
        else:
            # 重置到站立幀 (可選)
            self.animation.index = 0

    @override
    def update(self, dt: float) -> None:
        # --- [新增] 更新氣泡計時器 ---
        if self.chat_timer > 0:
            self.chat_timer -= dt
            if self.chat_timer <= 0:
                self.chat_text = None # 時間到，清除文字

    @override
    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        # 1. 先畫人物 (呼叫父類別的 draw 或是直接用 animation draw)
        self.animation.draw(screen, camera)
        
        # 2. [新增] 畫頭頂氣泡
        if self.chat_text:
            # 轉換座標 (從世界座標轉螢幕座標)
            screen_pos = camera.transform_position_as_position(self.position)
            
            # 渲染文字
            text_surf = self.chat_font.render(self.chat_text, True, (0, 0, 0)) # 黑字
            
            # 計算氣泡位置 (在頭頂上方)
            # 假設角色高 32px (GameSettings.TILE_SIZE * 2 或是根據圖片調整)
            # 這裡微調 y - 10 讓它浮在頭上
            bubble_rect = text_surf.get_rect(midbottom=(screen_pos.x + 16, screen_pos.y - 10))
            bubble_rect.inflate_ip(10, 6) # 讓背景框比文字大一點
            
            # 畫白底
            pg.draw.rect(screen, (255, 255, 255), bubble_rect, border_radius=5)
            # 畫黑框
            pg.draw.rect(screen, (0, 0, 0), bubble_rect, 1, border_radius=5)
            # 畫文字
            screen.blit(text_surf, text_surf.get_rect(center=bubble_rect.center))