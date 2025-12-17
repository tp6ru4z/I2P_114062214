import pygame as pg
from src.interface.components import Button
from src.utils import GameSettings

class Overlay_navigate:
    def __init__(self, callback_navigate, game_scene):
        """
        :param callback_navigate: 當按下地點時執行的函式
        :param game_scene: 用來關閉 overlay
        """
        self.game_scene = game_scene
        self.callback = callback_navigate
        self.is_open = False
        
        # --- 1. 載入與 Bag 相同的背景資源 ---
        # 灰色半透明遮罩
        self.mask = pg.image.load("assets/images/backgrounds/gray_mask.png")
        self.mask = pg.transform.scale(self.mask, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        self.mask.set_alpha(128)
        
        # 主介面外框 (與背包使用相同的圖檔與尺寸)
        self.Broad = pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png")
        self.Broad = pg.transform.scale(self.Broad, (96 * 9, 64 * 9))
        
        # 計算視窗位置 (置中)
        self.frame_w, self.frame_h = self.Broad.get_size()
        self.frame_x = (GameSettings.SCREEN_WIDTH - self.frame_w) // 2
        self.frame_y = (GameSettings.SCREEN_HEIGHT - self.frame_h) // 2

        # --- 2. 關閉按鈕 (右上角 X) ---
        self.cross_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png", 
            self.frame_x + self.frame_w - 60, self.frame_y + 20, 
            40, 40, self.toggle
        )
        
        # --- 3. 地點設定 ---
        self.locations = {
            "Start": (16 * 64, 30 * 64),      
            "Gym": (24 * 64, 23 * 64),        
            "Classroom": (54 * 64, 14 * 64)   
        }
        
        self.buttons = []
        
        # --- 4. 動態生成按鈕 (水平排列於視窗中央) ---
        # 按鈕設定
        btn_w, btn_h = 100, 100  # 加大按鈕尺寸
        gap = 60                 # 按鈕間距
        
        # 計算起始 X 位置以確保整體置中
        total_width = (len(self.locations) * btn_w) + ((len(self.locations) - 1) * gap)
        start_x = self.frame_x + (self.frame_w - total_width) // 2
        # 垂直置中
        start_y = self.frame_y + (self.frame_h - btn_h) // 2

        for i, (name, pos) in enumerate(self.locations.items()):
            btn_x = start_x + i * (btn_w + gap)
            
            # 使用 setting 按鈕圖示 (或者如果你有箭頭圖示 button_arrow.png 也可以換)
            btn = Button(
                "UI/button_play.png", "UI/button_play_hover.png", 
                btn_x, start_y, 
                btn_w, btn_h,
                lambda p=pos: self.on_click_location(p) 
            )
            btn.text = name 
            self.buttons.append(btn)
            
        # 預載字體 (與 Bag 標題一致)
        try:
            self.title_font = pg.font.Font("assets/fonts/Minecraft.ttf", 50)
            self.text_font = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
        except:
            # Fallback
            self.title_font = pg.font.SysFont("Arial", 40, bold=True)
            self.text_font = pg.font.SysFont("Arial", 20, bold=True)

    def on_click_location(self, target_pos):
        self.callback(target_pos)
        self.toggle()

    def toggle(self):
        self.is_open = not self.is_open

    def update(self, dt):
        if not self.is_open: return
        self.cross_button.update(dt)
        for btn in self.buttons:
            btn.update(dt)

    def draw(self, screen):
        if not self.is_open: return
        
        # 1. 畫背景遮罩
        screen.blit(self.mask, (0, 0))
        
        # 2. 畫主視窗框
        screen.blit(self.Broad, (self.frame_x, self.frame_y))
        
        # 3. 畫標題 (左上角，與 Bag 位置一致)
        title_surf = self.title_font.render("Navigate", True, (0, 0, 0)) # 黑色字體
        screen.blit(title_surf, (self.frame_x + 50, self.frame_y + 40))

        # 4. 畫關閉按鈕
        self.cross_button.draw(screen)
        
        # 5. 畫地點按鈕與文字
        for btn in self.buttons:
            btn.draw(screen)
            # 文字顯示在按鈕下方
            txt_surf = self.text_font.render(btn.text, True, (60, 40, 20)) # 深褐色文字
            # 文字置中於按鈕
            txt_x = btn.hitbox.centerx - txt_surf.get_width() // 2
            txt_y = btn.hitbox.bottom + 10
            screen.blit(txt_surf, (txt_x, txt_y))