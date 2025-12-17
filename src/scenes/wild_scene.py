import pygame as pg
import json
import os
import random
from typing import override

from src.scenes.scene import Scene
from src.core.services import sound_manager, scene_manager, input_manager
from src.utils import GameSettings
from src.interface.components import Button
from src.data.bag import Bag
from src.scenes.wild_interact import Wild_interact
from src.core.battle_mechanism import BattleMechanism

class WildScene(Scene):
    def __init__(self):
        super().__init__()
        # 載入靜態資料庫
        self.static_monsters = self._load_json("saves/monster.json", "monsters")
        self.static_items = self._load_json("saves/item.json", "items")
        self.monster_lookup = {m['name']: m for m in self.static_monsters}
        
        # UI 背景
        self.back_ground = pg.image.load('assets/images/backgrounds/background1.png')
        self.back_ground = pg.transform.scale(self.back_ground, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        
        # 互動控制器
        self.wild_interact = None
        self.battle_callback = None # [新增] 回調函式
        
        # --- UI 按鈕設定 ---
        MENU_START_X = 820
        BTN_WIDTH = 180
        BTN_HEIGHT = 60
        GAP = 10
        BTN_BASE_Y = 560
        
        self.btn_attack = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                                 MENU_START_X, BTN_BASE_Y, BTN_WIDTH, BTN_HEIGHT, 
                                 lambda: self.wild_interact.on_attack_click())
        
        self.btn_bag = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                              MENU_START_X + BTN_WIDTH + GAP, BTN_BASE_Y, BTN_WIDTH, BTN_HEIGHT, 
                              lambda: self.toggle_menu('bag'))
        
        self.btn_poke = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                               MENU_START_X, BTN_BASE_Y + BTN_HEIGHT + GAP, BTN_WIDTH, BTN_HEIGHT, 
                               lambda: self.toggle_menu('pokemon'))
        
        self.btn_run = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                              MENU_START_X + BTN_WIDTH + GAP, BTN_BASE_Y + BTN_HEIGHT + GAP, BTN_WIDTH, BTN_HEIGHT, 
                              lambda: self.wild_interact.on_run())
        
        # 文字
        self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
        self.txt_attack = self.font.render("Fight", True, (0,0,0))
        self.txt_bag = self.font.render("Bag", True, (0,0,0))
        self.txt_poke = self.font.render("Pokemon", True, (0,0,0))
        self.txt_run = self.font.render("Run", True, (0,0,0))
        
        # 內部選單狀態
        self.menu_state = None 
        self.overlay_items = [] 
        
        # 滾動選單設定
        self.menu_scroll_offset = 0
        self.MENU_ITEMS_PER_PAGE = 5
        
        # 全滅模式標記
        self.no_pokemon_mode = False

    def _load_json(self, path, key):
        if not os.path.exists(path): return []
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get(key, [])

    def _prepare_monster_data(self, dynamic_data):
        static = self.monster_lookup.get(dynamic_data['name'], {})
        merged = static.copy()
        merged.update(dynamic_data)
        
        mh, atk = BattleMechanism.calculate_stats(static, merged.get('level', 1))
        
        if 'atk' not in merged: merged['atk'] = atk 
        if 'max_hp' not in merged: merged['max_hp'] = mh
        if 'hp' not in merged: merged['hp'] = mh
            
        return merged

    def refresh_my_sprite(self):
        data = self._prepare_monster_data(self.wild_interact.my_monster)
        self.wild_interact.my_monster = data 
        
        img_path = f"assets/images/{data['sprite_path']}"
        if not os.path.exists(img_path):
            print(f"[Warning] Sprite not found: {img_path}")
            self.my_sprite = pg.Surface((250, 250))
        else:
            img = pg.image.load(img_path)
            self.my_sprite = pg.transform.scale(img, (250, 250))

    def enter(self) -> None:
        self.bag = scene_manager.game_manager.bag
        self.no_pokemon_mode = False
        self.battle_callback = None # 重置回調
        
        # 1. 檢查背包是否為空
        if not self.bag._monsters_data:
            scene_manager.change_scene('game')
            return
            
        # --- 自動尋找首位存活精靈 ---
        valid_index = -1
        for i, mon in enumerate(self.bag._monsters_data):
            if 'max_hp' not in mon: mon['max_hp'] = 100 
            if 'hp' not in mon: mon['hp'] = 0

            if mon['hp'] > 0:
                valid_index = i
                break
        
        if valid_index == -1:
            self.no_pokemon_mode = True
            self.wild_interact = None 
            return
        
        if valid_index != 0:
            self.bag._monsters_data[0], self.bag._monsters_data[valid_index] = \
            self.bag._monsters_data[valid_index], self.bag._monsters_data[0]
        
        # 2. [核心] 檢查是否為特殊戰鬥 (從 GameManager 讀取)
        config = getattr(scene_manager.game_manager, 'next_battle_config', {})
        fixed_id = config.get('fixed_monster_id')
        self.battle_callback = config.get('on_battle_end') # 記住 callback
        
        # 清空設定，避免下次進來還是一樣
        scene_manager.game_manager.next_battle_config = {}

        if fixed_id:
            # 查找指定 ID 的怪獸 (Snorlax)
            target_static = next((m for m in self.static_monsters if m['id'] == fixed_id), None)
            if target_static:
                # 固定等級 30 (可自行調整)
                enemy_data = {"name": target_static['name'], "level": 30}
                print(f"WildScene: Encounter Fixed {enemy_data['name']}")
            else:
                print(f"WildScene Error: Monster ID {fixed_id} not found!")
                # 防呆
                enemy_data = {"name": self.static_monsters[0]['name'], "level": 1}
        else:
            # 隨機生成 (原本邏輯)
            static_enemy = random.choice(self.static_monsters)
            enemy_data = {"name": static_enemy['name'], "level": random.randint(1, 5)}
        
        self.enemy_complete_data = self._prepare_monster_data(enemy_data)
        
        # 3. 初始化互動邏輯
        self.wild_interact = Wild_interact(self.bag._monsters_data[0], self.enemy_complete_data, self.bag, self)
        
        # 4. 準備圖片
        self.refresh_my_sprite()
        
        e_path = f"assets/images/{self.enemy_complete_data['sprite_path']}"
        if os.path.exists(e_path):
            e_img = pg.image.load(e_path)
            self.enemy_sprite = pg.transform.scale(e_img, (200, 200))
        else:
            self.enemy_sprite = pg.Surface((200, 200))

        self.menu_state = None

    def quit_battle(self, result):
        """
        由 Wild_interact 呼叫來結束戰鬥
        result: 'win', 'caught', 'run', 'lose'
        """
        # 如果有回調 (例如卡比獸戰鬥)，執行它
        if self.battle_callback:
            self.battle_callback(result)
            
        scene_manager.change_scene('game')

    def toggle_menu(self, state):
        if self.no_pokemon_mode: return
        if self.wild_interact.stage != 'menu': return 
        
        if self.menu_state == state:
            self.menu_state = None 
        else:
            self.menu_state = state
            self.menu_scroll_offset = 0 
            self._create_overlay_buttons()

    def _create_overlay_buttons(self):
        self.overlay_items.clear()
        start_x, start_y = 50, 50
        
        full_list = []
        if self.menu_state == 'bag':
            full_list = self.bag._items_data
        elif self.menu_state == 'pokemon':
            full_list = self.bag._monsters_data
            
        current_display_list = full_list[self.menu_scroll_offset : self.menu_scroll_offset + self.MENU_ITEMS_PER_PAGE]
        
        if self.menu_state == 'bag':
            for i, item in enumerate(current_display_list):
                btn = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                             start_x, start_y + i*60, 500, 50, 
                             lambda n=item['name']: self._on_overlay_click(n))
                self.overlay_items.append((btn, f"{item['name']} x{item['count']}"))
                
        elif self.menu_state == 'pokemon':
            for i, mon in enumerate(current_display_list):
                real_index = self.menu_scroll_offset + i
                name = mon['name']
                hp_str = f"{mon['hp']}/{mon.get('max_hp','?')}"
                btn = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                             start_x, start_y + i*60, 500, 50, 
                             lambda idx=real_index: self._on_overlay_click(idx))
                self.overlay_items.append((btn, f"{name} (Lv.{mon.get('level',1)}) {hp_str}"))

    def _on_overlay_click(self, value):
        if self.menu_state == 'bag':
            self.wild_interact.on_use_item(value)
        elif self.menu_state == 'pokemon':
            self.wild_interact.on_switch_pokemon(value)
        self.menu_state = None

    def update(self, dt: float):
        if self.no_pokemon_mode:
            if input_manager.key_released(pg.K_SPACE) or input_manager.key_released(pg.K_RETURN) or pg.mouse.get_pressed()[0]:
                scene_manager.change_scene('game')
            return

        if self.wild_interact:
            self.wild_interact.update(dt)
        
        if self.wild_interact and self.wild_interact.stage == 'menu' and self.menu_state is None:
            self.btn_attack.update(dt)
            self.btn_bag.update(dt)
            self.btn_poke.update(dt)
            self.btn_run.update(dt)
        
        if self.menu_state:
            current_len = len(self.bag._items_data) if self.menu_state == 'bag' else len(self.bag._monsters_data)
            max_scroll = max(0, current_len - self.MENU_ITEMS_PER_PAGE)
            need_refresh = False

            if input_manager.key_released(pg.K_DOWN):
                if self.menu_scroll_offset < max_scroll:
                    self.menu_scroll_offset += 1
                    need_refresh = True
            elif input_manager.key_released(pg.K_UP):
                if self.menu_scroll_offset > 0:
                    self.menu_scroll_offset -= 1
                    need_refresh = True
            
            if need_refresh: self._create_overlay_buttons()

            for btn, _ in self.overlay_items:
                btn.update(dt)
                
            if input_manager.key_released(pg.K_ESCAPE):
                self.menu_state = None

    def draw(self, screen: pg.Surface):  
        screen.blit(self.back_ground, (0, 0))
        
        if self.no_pokemon_mode:
            s = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
            s.fill((0,0,0,180))
            screen.blit(s, (0,0))
            msg = "You have no usable Pokemon!"
            sub_msg = "Press Space to return."
            font_big = pg.font.Font("assets/fonts/Minecraft.ttf", 40)
            font_small = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
            t1 = font_big.render(msg, True, (255, 100, 100))
            t2 = font_small.render(sub_msg, True, (255, 255, 255))
            screen.blit(t1, (GameSettings.SCREEN_WIDTH//2 - t1.get_width()//2, 300))
            screen.blit(t2, (GameSettings.SCREEN_WIDTH//2 - t2.get_width()//2, 360))
            return

        if self.enemy_complete_data:
            screen.blit(self.enemy_sprite, (850, 100))
            screen.blit(Bag.monster_surface(self.enemy_complete_data), (850, 30))
        
        if self.wild_interact and self.wild_interact.my_monster:
            screen.blit(self.my_sprite, (200, 260))
            screen.blit(Bag.monster_surface(self.wild_interact.my_monster), (50, 100))
            self.wild_interact.draw(screen)
        
        if self.wild_interact and self.wild_interact.stage == 'menu' and self.menu_state is None:
            self.btn_attack.draw(screen); screen.blit(self.txt_attack, (self.btn_attack.hitbox.x + 60, self.btn_attack.hitbox.y + 15))
            self.btn_bag.draw(screen);    screen.blit(self.txt_bag, (self.btn_bag.hitbox.x + 65, self.btn_bag.hitbox.y + 15))
            self.btn_poke.draw(screen);   screen.blit(self.txt_poke, (self.btn_poke.hitbox.x + 40, self.btn_poke.hitbox.y + 15))
            self.btn_run.draw(screen);    screen.blit(self.txt_run, (self.btn_run.hitbox.x + 65, self.btn_run.hitbox.y + 15))
        
        if self.menu_state:
            s = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
            s.fill((0,0,0,128))
            screen.blit(s, (0,0))
            font = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
            for btn, text in self.overlay_items:
                btn.draw(screen)
                txt_surf = font.render(text, True, (0,0,0))
                screen.blit(txt_surf, (btn.hitbox.x + 20, btn.hitbox.y + 15))
            
            hint_font = pg.font.Font("assets/fonts/Minecraft.ttf", 18)
            hint_surf = hint_font.render("Use Arrow Keys to Scroll", True, (220, 220, 220))
            screen.blit(hint_surf, (50, 30))