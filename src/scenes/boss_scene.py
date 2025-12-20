import pygame as pg
import os
from typing import override
from src.scenes.scene import Scene
from src.core.services import scene_manager
from src.utils import GameSettings
from src.interface.components import Button
from src.scenes.boss_interact import Boss_interact

class BossScene(Scene):
    def __init__(self):
        super().__init__()
        self.back_ground = pg.image.load('assets/images/backgrounds/background1.png')
        self.back_ground = pg.transform.scale(self.back_ground, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        
        self.interact = None
        
        # UI 按鈕
        MENU_START_X = 820
        BTN_BASE_Y = 560
        self.btn_attack = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                                 MENU_START_X, BTN_BASE_Y, 180, 60, 
                                 lambda: self.interact.on_attack_click())
        
        self.btn_run = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                              MENU_START_X + 190, BTN_BASE_Y + 70, 180, 60, 
                              lambda: self.interact.on_run())

        self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
        self.txt_attack = self.font.render("Fight", True, (0,0,0))
        self.txt_run = self.font.render("Run", True, (0,0,0))

    @override
    def enter(self) -> None:
        self.bag = scene_manager.game_manager.bag
        
        # 1. 取得玩家怪獸
        if not self.bag._monsters_data:
            scene_manager.change_scene('game')
            return
        my_mon = self.bag._monsters_data[0]
        
        # 2. 定義 Boss 資料
        boss_data = {
            "name": "Professor",
            "level": 99,
            "max_hp": 9999,
            "hp": 9999,
            "atk": 999,
            "id": 999,
            "sprite_path": "boss/professor.png"
        }

        # 3. 初始化互動邏輯
        self.interact = Boss_interact(my_mon, boss_data, self.bag, self)
        
        # 4. 載入圖片
        try:
            p_img_path = f"assets/images/{my_mon.get('sprite_path', '')}"
            if os.path.exists(p_img_path):
                p_img = pg.image.load(p_img_path)
                self.my_sprite = pg.transform.scale(p_img, (250, 250))
            else:
                self.my_sprite = pg.Surface((250, 250))

            b_img_path = f"assets/images/{boss_data['sprite_path']}"
            if os.path.exists(b_img_path):
                b_img = pg.image.load(b_img_path)
                self.boss_sprite = pg.transform.scale(b_img, (300, 300))
            else:
                self.boss_sprite = pg.Surface((300, 300))
                self.boss_sprite.fill((200, 50, 50))
        except Exception as e:
            print(f"Error loading sprites: {e}")
            self.my_sprite = pg.Surface((250, 250))
            self.boss_sprite = pg.Surface((300, 300))

    @override
    def update(self, dt: float):
        if self.interact:
            self.interact.update(dt)
        
        # [修改] 這裡改成檢查 stage == 'menu'
        if self.interact and self.interact.stage == 'menu':
            self.btn_attack.update(dt)
            self.btn_run.update(dt)

    @override
    def draw(self, screen: pg.Surface):  
        screen.blit(self.back_ground, (0, 0))
        
        screen.blit(self.boss_sprite, (800, 100))
        screen.blit(self.my_sprite, (200, 300))
        
        if self.interact:
            self.interact.draw(screen)
            # [修改] 這裡也改成檢查 stage == 'menu'
            if self.interact.stage == 'menu':
                self.btn_attack.draw(screen)
                screen.blit(self.txt_attack, (self.btn_attack.hitbox.x + 60, self.btn_attack.hitbox.y + 15))
                self.btn_run.draw(screen)
                screen.blit(self.txt_run, (self.btn_run.hitbox.x + 65, self.btn_run.hitbox.y + 15))