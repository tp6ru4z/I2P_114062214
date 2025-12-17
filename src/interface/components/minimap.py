import pygame as pg
from src.utils import GameSettings

class Minimap:
    def __init__(self, map_instance, x, y, width, height):
        """
        :param map_instance: 目前的地圖物件 (src.map.Map)
        :param x, y: 小地圖在螢幕上的位置
        :param width, height: 小地圖的尺寸
        """
        self.rect = pg.Rect(x, y, width, height)
        self.map_instance = map_instance
        
        # 1. 取得地圖真實尺寸 (從 tmxdata)
        if hasattr(map_instance, 'tmxdata'):
            self.real_map_w = map_instance.tmxdata.width * GameSettings.TILE_SIZE
            self.real_map_h = map_instance.tmxdata.height * GameSettings.TILE_SIZE
        else:
            self.real_map_w = 1
            self.real_map_h = 1
        
        # 2. 製作地圖縮圖 (Thumbnail)
        # [關鍵修改] 直接使用 Map 物件中已經 render 好的大圖 (_surface)
        if hasattr(map_instance, '_surface'):
            # 使用 smoothscale 縮放到小地圖的大小，畫質較佳
            # 注意：這一步只在切換地圖時做一次，不會影響每幀的 FPS
            self.thumb_surface = pg.transform.smoothscale(
                map_instance._surface, 
                (width, height)
            )
        else:
            # 防呆：如果地圖讀取失敗，回退到綠色方塊
            self.thumb_surface = pg.Surface((width, height))
            self.thumb_surface.fill((100, 180, 100))

    def draw(self, screen, player, camera):
        # 1. 繪製背景 (現在是真實地圖的縮圖)
        screen.blit(self.thumb_surface, self.rect)
        
        # 2. 繪製邊框
        pg.draw.rect(screen, (30, 60, 150), self.rect, 4) # 深藍外框
        pg.draw.rect(screen, (255, 215, 0), self.rect.inflate(-4, -4), 2) # 黃色內框

        # 計算比例
        if self.real_map_w == 0 or self.real_map_h == 0:
            return
            
        scale_x = self.rect.width / self.real_map_w
        scale_y = self.rect.height / self.real_map_h

        # 3. 繪製視野框 (Viewport)
        view_x_world = camera.x  
        view_y_world = camera.y
        
        view_rect_w = GameSettings.SCREEN_WIDTH * scale_x
        view_rect_h = GameSettings.SCREEN_HEIGHT * scale_y
        view_rect_x = self.rect.x + (view_x_world * scale_x)
        view_rect_y = self.rect.y + (view_y_world * scale_y)
        
        # 繪製白色視野框
        pg.draw.rect(screen, (240, 240, 240), (view_rect_x, view_rect_y, view_rect_w, view_rect_h), 1)

        # 4. 繪製玩家紅點
        if player:
            px, py = player.position.x, player.position.y
            mini_px = self.rect.x + (px * scale_x)
            mini_py = self.rect.y + (py * scale_y)
            
            # 畫紅點
            pg.draw.circle(screen, (255, 50, 50), (int(mini_px), int(mini_py)), 3)
            # 畫個小黑邊
            pg.draw.circle(screen, (0, 0, 0), (int(mini_px), int(mini_py)), 3, 1)