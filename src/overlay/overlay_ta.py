import pygame as pg
from src.utils import GameSettings
from src.interface.components import Button
from src.data.quiz_data import TA_QUIZ_DATA

class Overlay_TA:
    def __init__(self, scene, callback_pass, callback_fail):
        self.scene = scene
        self.callback_pass = callback_pass 
        self.callback_fail = callback_fail 
        
        # 半透明背景
        self.mask = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        self.mask.fill((0, 0, 0, 180))
        
        # 對話框資源
        try:
            self.dialog_box = pg.image.load("assets/images/UI/raw/UI_Flat_FrameMarker01a.png")
            self.dialog_box = pg.transform.scale(self.dialog_box, (900, 400))
        except:
            self.dialog_box = pg.Surface((900, 400))
            self.dialog_box.fill((50, 50, 50))

        self.box_x = (GameSettings.SCREEN_WIDTH - 900) // 2
        self.box_y = GameSettings.SCREEN_HEIGHT - 450

        self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 28)
        self.font_btn = pg.font.Font("assets/fonts/Minecraft.ttf", 24)

        # 狀態機
        self.state = 'idle' 
        self.current_data = None
        self.q_index = 0
        self.trigger_ref = None
        
        # 圖片顯示計時器
        self.image_timer = 0
        self.fail_image = None

        # 選項按鈕 (最多支援 3 個選項)
        self.buttons = []
        for i in range(3):
            btn = Button("UI/raw/UI_Flat_Button02a_2.png", "UI/raw/UI_Flat_Button02a_1.png", 
                         self.box_x + 600, self.box_y + 50 + i*80, 250, 60, 
                         lambda idx=i: self._on_answer(idx))
            self.buttons.append(btn)

    def start_event(self, trigger):
        self.trigger_ref = trigger
        qid = trigger['qid']
        self.current_data = TA_QUIZ_DATA.get(qid, TA_QUIZ_DATA[1])
        self.q_index = 0
        self.state = 'question'
        
        # 預載失敗圖片 (Midterm Dishonesty)
        img_path = self.current_data.get("cheat_img", "assets/images/UI/midterm_dishonesty.png")
        try:
            self.fail_image = pg.image.load(img_path)
            self.fail_image = pg.transform.scale(self.fail_image, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        except:
            self.fail_image = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
            self.fail_image.fill((255, 50, 50)) # 紅色畫面代表警告

    def _on_answer(self, idx):
        current_q = self.current_data["questions"][self.q_index]
        options = current_q["options"]
        
        # 防呆：如果按鈕索引超出選項範圍
        if idx >= len(options): return

        selected_text = options[idx]

        # 1. 檢查是否選了 "Ask ChatGPT" (觸發特殊懲罰)
        if "ChatGPT" in selected_text:
            print("Cheater detected!")
            self.state = 'show_dishonesty'
            self.image_timer = 3.0 # 顯示 3 秒公告
            return

        # 2. 檢查答案是否正確
        if idx == current_q["answer"]:
            # 答對 -> 下一題 或 通過
            self.q_index += 1
            if self.q_index >= len(self.current_data["questions"]):
                self._pass_quiz()
            else:
                pass # 繼續下一題
        else:
            # 答錯 -> 顯示被嗆對話 -> 傳送
            print("Wrong answer!")
            self.state = 'fail_dialogue'
            self.image_timer = 2.0

    def _pass_quiz(self):
        print("Quiz Passed!")
        self.callback_pass(self.trigger_ref)
        self.state = 'idle'

    def update(self, dt):
        if self.state == 'question':
            # 只更新需要的按鈕數
            current_q = self.current_data["questions"][self.q_index]
            for i in range(len(current_q["options"])):
                self.buttons[i].update(dt)
        
        elif self.state == 'show_dishonesty':
            self.image_timer -= dt
            if self.image_timer <= 0:
                self.callback_fail() # 趕出去
                self.state = 'idle'

        elif self.state == 'fail_dialogue':
            self.image_timer -= dt
            if self.image_timer <= 0:
                self.callback_fail()
                self.state = 'idle'

    def draw(self, screen):
        if self.state == 'idle': return

        # 特殊畫面：顯示作弊公告
        if self.state == 'show_dishonesty':
            screen.blit(self.fail_image, (0, 0))
            return

        # 一般問答畫面
        screen.blit(self.mask, (0, 0))
        screen.blit(self.dialog_box, (self.box_x, self.box_y))
        
        # 顯示名字
        name = self.font.render(f"{self.current_data['name']}:", True, (255, 200, 50))
        screen.blit(name, (self.box_x + 40, self.box_y + 40))

        if self.state == 'question':
            q_data = self.current_data["questions"][self.q_index]
            
            # 顯示題目 (簡單斷行處理)
            q_text = q_data["q"]
            screen.blit(self.font.render(q_text, True, (255, 255, 255)), (self.box_x + 40, self.box_y + 100))
            
            # 顯示選項按鈕
            for i, opt_text in enumerate(q_data["options"]):
                btn = self.buttons[i]
                btn.draw(screen)
                # 選項文字置中於按鈕
                txt_surf = self.font_btn.render(opt_text, True, (0,0,0))
                screen.blit(txt_surf, (btn.hitbox.x + 20, btn.hitbox.y + 15))

        elif self.state == 'fail_dialogue':
            # 顯示被嗆的文字
            msg = self.current_data.get("fail_dialogue", "Wrong! Get out!")
            screen.blit(self.font.render(msg, True, (255, 100, 100)), (self.box_x + 40, self.box_y + 150))