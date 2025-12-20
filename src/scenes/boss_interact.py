import pygame as pg
import random
from src.utils import GameSettings
from src.core.services import input_manager, scene_manager
from src.data.bag import Bag
from src.sprites.sprite import Position
class Boss_interact:
    def __init__(self, my_monster: dict, boss_data: dict, bag: Bag, scene_ref):
        self.bag = bag
        self.scene_ref = scene_ref
        self.my_monster = my_monster
        self.boss_data = boss_data
        
        # 確保血量 (給玩家一點優勢)
        if 'max_hp' not in self.my_monster: self.my_monster['max_hp'] = 100
        if 'hp' not in self.my_monster: self.my_monster['hp'] = self.my_monster['max_hp']

        # UI資源
        try:
            self.dialogue = pg.image.load("assets/images/UI/raw/UI_Flat_FrameMarker01a.png")
            self.dialogue = pg.transform.scale(self.dialogue, (GameSettings.SCREEN_WIDTH, 200))
        except:
            self.dialogue = pg.Surface((GameSettings.SCREEN_WIDTH, 200))

        self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 30)

        # 載入攻擊素材
        try:
            self.sheep_img = pg.image.load("assets/images/attack/sheep.png")
            self.sheep_img = pg.transform.scale(self.sheep_img, (80, 80))
            self.slide_img = pg.image.load("assets/images/attack/slide.png")
            self.slide_img = pg.transform.scale(self.slide_img, (500, 350))
        except:
            self.sheep_img = pg.Surface((80, 80)); self.sheep_img.fill((255, 255, 255))
            self.slide_img = pg.Surface((500, 350)); self.slide_img.fill((0, 0, 255))

        self.stage = 'intro' 
        self.message = "The Professor sits on the throne..."
        self.timer = 0
        self.turn_count = 0
        
        self.sheeps = [] 
        self.slides = [] 

    # --- 傳送玩家到安全區域 ---
    def _teleport_player_out(self):
        # 取得玩家實體
        player = scene_manager.game_manager.player
        if player:
            # 設定傳送座標 (請根據你的地圖調整這裡!)
            # 這裡假設傳送到 (10, 10) 的格子，遠離王座
            target_x = 2 * GameSettings.TILE_SIZE
            target_y = 18 * GameSettings.TILE_SIZE
            player.position=Position(target_x,target_y)
            player.animation.update_pos(Position(target_x, target_y))
            print(f"Teleported player to safety: {target_x}, {target_y}")

    # --- 按鈕事件 ---
    def on_attack_click(self):
        if self.stage == 'menu':
            self.turn_count += 1
            if self.turn_count >= 5:
                self.stage = 'pre_win'
                self.message = "Professor: '...Wait.'"
                self.timer = 0
            else:
                self.message = f"Professor: 'It's MY turn! (Round {self.turn_count}/5)'"
                if self.turn_count % 2 != 0:
                    self.stage = 'shuffle_sheep'
                else:
                    self.stage = 'shuffle_void'
                self.timer = 0

    def on_run(self):
        self.message = "You cannot drop this course!"
    def on_use_item(self, item):
        self.message = "No items in Final Exam!"
    def on_switch_pokemon(self, idx):
        self.message = "Attendance is mandatory! No leaving!"

    def update(self, dt):
        if self.stage == 'intro':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'menu'
                self.message = "What will you do?"

        # --- 攻擊模式 ---
        elif self.stage == 'shuffle_sheep':
            self.timer += dt
            if self.timer > 1.0:
                self.stage = 'sheep_run'
                self.message = "Professor used 'Hundred Sheep'!"
                self.timer = 0
                self.sheeps = []
                for i in range(20): 
                    self.sheeps.append({
                        'x': GameSettings.SCREEN_WIDTH + random.randint(0, 800),
                        'y': random.randint(300, 600),
                        'speed': random.randint(600, 1000)
                    })

        elif self.stage == 'sheep_run':
            self.timer += dt
            all_passed = True
            for sheep in self.sheeps:
                sheep['x'] -= sheep['speed'] * dt
                if sheep['x'] > -100: all_passed = False
            
            if self.timer > 3.0 or all_passed:
                dmg = 50
                if self.my_monster['hp'] > dmg:
                    self.my_monster['hp'] -= dmg
                else:
                    self.my_monster['hp'] = 1 
                
                self.message = f"Trampled by sheep! Took {dmg} dmg."
                self.stage = 'post_attack'

        elif self.stage == 'shuffle_void':
            self.timer += dt
            if self.timer > 1.0:
                self.stage = 'void_run'
                self.message = "Professor used 'MuRyou KuuSho'!"
                self.timer = 0

        elif self.stage == 'void_run':
            self.timer += dt
            if random.random() < 0.2: 
                self.slides.append({
                    'x': random.randint(0, GameSettings.SCREEN_WIDTH - 400),
                    'y': random.randint(0, GameSettings.SCREEN_HEIGHT - 300),
                    'life': 0.5
                })
            for s in self.slides: s['life'] -= dt
            self.slides = [s for s in self.slides if s['life'] > 0]

            if self.timer > 3.0:
                dmg = 80
                if self.my_monster['hp'] > dmg:
                    self.my_monster['hp'] -= dmg
                else:
                    self.my_monster['hp'] = 1
                
                self.message = "Information Overload! Took heavy damage."
                self.stage = 'post_attack'

        elif self.stage == 'post_attack':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                if self.my_monster['hp'] <= 0:
                    self.stage = 'lose'
                    self.message = "You failed... See you next semester."
                else:
                    self.stage = 'menu'
                    self.message = "You are still standing... Attack again?"

        # --- 勝利劇情 ---
        elif self.stage == 'pre_win':
            self.timer += dt
            if self.timer > 1.5:
                self.stage = 'win_dialogue_1'
                self.message = "Professor: 'You survived 5 rounds...'"

        elif self.stage == 'win_dialogue_1':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'win_dialogue_2'
                self.message = "Professor: 'You have DETERMINATION.'"

        elif self.stage == 'win_dialogue_2':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'win_dialogue_3'
                self.message = "Professor: 'I'll give you an A+. Get out.'"
                
                self.my_monster['exp'] += 99999 
                coins = next((i for i in self.bag._items_data if i['name'] == 'Coins'), None)
                if coins: coins['count'] += 50000
                else: self.bag._items_data.append({"name": "Coins", "count": 50000, "sprite_path": "ingame_ui/coin.png"})

        elif self.stage == 'win_dialogue_3':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                # [關鍵修正] 離開前先把玩家傳送走
                self._teleport_player_out()
                scene_manager.change_scene('game')

        # --- 失敗 ---
        elif self.stage == 'lose':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                # [關鍵修正] 失敗也要傳送走，不然會無限挑戰
                self._teleport_player_out()
                scene_manager.change_scene('game')

    def draw(self, screen):
        screen.blit(self.dialogue, (0, GameSettings.SCREEN_HEIGHT - 200))
        text_surf = self.font.render(self.message, True, (0, 0, 0))
        screen.blit(text_surf, (40, GameSettings.SCREEN_HEIGHT - 160))

        if self.stage == 'sheep_run':
            for sheep in self.sheeps:
                screen.blit(self.sheep_img, (sheep['x'], sheep['y']))
        
        if self.stage == 'void_run':
            s = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
            s.fill((0,0,0,100))
            screen.blit(s, (0,0))
            for sl in self.slides:
                screen.blit(self.slide_img, (sl['x'], sl['y']))