from src.interface.components import Button, Slider
import pygame as pg
import json
import os
from src.utils import GameSettings
from src.core.managers import game_manager
from src.core.services import input_manager  

class Overlay_bag:
    def __init__(self, toggle, scene):
        self.mask = pg.image.load("assets/images/backgrounds/gray_mask.png")
        self.mask = pg.transform.scale(self.mask, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        self.mask.set_alpha(128)
        
        self.Broad = pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png")
        self.Broad = pg.transform.scale(self.Broad, (96 * 9, 64 * 9))
        
        self.frame_w, self.frame_h = self.Broad.get_size()
        self.frame_x = (GameSettings.SCREEN_WIDTH - self.frame_w) // 2
        self.frame_y = (GameSettings.SCREEN_HEIGHT - self.frame_h) // 2

        self.cross_button = Button("UI/button_x.png", "UI/button_x_hover.png", 
                                   self.frame_x + self.frame_w - 60, self.frame_y + 20, 
                                   40, 40, toggle)
        self.scene = scene

        self.scroll_offset = 0
        self.ITEMS_PER_PAGE = 6 

        # --- [新增] 載入靜態資料庫 (為了補回 sprite_path) ---
        self.static_monsters = self._load_json("saves/monster.json", "monsters")
        self.static_items = self._load_json("saves/item.json", "items")
        
        # 建立快速查表 (Lookup Dictionary)
        self.monster_lookup = {m['name']: m for m in self.static_monsters}
        self.item_lookup = {i['name']: i for i in self.static_items}

    def _load_json(self, path: str, key: str) -> list:
        """載入 JSON 的小工具"""
        if not os.path.exists(path): return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get(key, [])
        except Exception: return []

    def update(self, dt):
        self.cross_button.update(dt)
        
        bag = self.scene.game_manager.bag
        max_items = max(len(bag._monsters_data), len(bag._items_data))
        
        max_scroll = max(0, max_items - self.ITEMS_PER_PAGE)

        if input_manager.key_released(pg.K_DOWN):
            if self.scroll_offset < max_scroll:
                self.scroll_offset += 1
                
        elif input_manager.key_released(pg.K_UP):
            if self.scroll_offset > 0:
                self.scroll_offset -= 1

    def draw(self, screen):
        screen.blit(self.mask, (0, 0))
        screen.blit(self.Broad, (self.frame_x, self.frame_y))
        
        screen.blit(pg.font.Font("assets/fonts/Minecraft.ttf", 50).render("BAG", True, (0, 0, 0)), 
                    (self.frame_x + 50, self.frame_y + 40))

        self.cross_button.draw(screen)

        bag = self.scene.game_manager.bag
        monsters = bag._monsters_data
        items = bag._items_data
        
        dy = 70 
        start_y = self.frame_y + 120 

        for i in range(self.ITEMS_PER_PAGE):
            data_index = self.scroll_offset + i
            
            draw_y = start_y + i * dy

            # --- 繪製怪獸 ---
            if data_index < len(monsters):
                # 1. 拿出背包裡的精簡資料 (只有 name, hp, lv)
                raw_data = monsters[data_index]
                
                # 2. 去查表找出靜態資料 (裡面有 sprite_path)
                static_data = self.monster_lookup.get(raw_data['name'], {})
                
                # 3. 合併資料：先用靜態當底，再把背包的動態數值蓋上去
                draw_data = static_data.copy()
                draw_data.update(raw_data)
                
                # 4. 現在 draw_data 有 sprite_path 了，可以安全畫圖
                surf = bag.monster_surface(draw_data)
                screen.blit(surf, (self.frame_x + 50, draw_y))

            # --- 繪製道具 ---
            if data_index < len(items):
                raw_item = items[data_index]
                
                static_item_data = self.item_lookup.get(raw_item['name'], {})
                
                draw_data = static_item_data.copy()
                draw_data.update(raw_item)
                
                surf = bag.item_surface(draw_data)
                screen.blit(surf, (self.frame_x + 500, draw_y))