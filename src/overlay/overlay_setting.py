from src.interface.components import Button,Slider
import pygame as pg
from src.utils import GameSettings
from src.core.services import sound_manager,scene_manager
from src.core.managers.game_manager import GameManager
class Overlay_setting:
    def __init__(self,toggle,game_scene):

        self.off_button=Button("UI/raw/UI_Flat_ToggleOff01a.png",
                          "UI/raw/UI_Flat_ToggleOff02a.png",
                          440,290,
                          40,40,self.switch)
        self.on_button=Button("UI/raw/UI_Flat_ToggleOn01a.png",
                          "UI/raw/UI_Flat_ToggleOn02a.png",
                          440,290,
                          40,40,self.switch)
        self.back_button=Button("UI/button_back.png",
                                "UI/button_back_hover.png",
                                520,500,
                                100,100,toggle)
        self.mute_button=self.off_button
        self.is_mute=0

        self.mask=pg.image.load("assets/images/backgrounds/gray_mask.png")
        self.mask=pg.transform.scale(self.mask,(GameSettings.SCREEN_WIDTH,GameSettings.SCREEN_HEIGHT))
        self.mask.set_alpha(128)
        self.Broad=pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png")
        self.Broad=pg.transform.scale(self.Broad,(96*9,64*9))
        
        self.setting_text=pg.font.Font("assets/fonts/Minecraft.ttf",35).render("SETTING",True,(0,0,0))
        self.volume_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Volume:50%",True,(0,0,0))
        self.mute_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Mute:Off",True,(0,0,0))
        self.bar=pg.image.load("assets/images/UI/raw/music_bar.png")
        self.bar_slide=Slider("UI/raw/UI_Flat_Handle02a.png",(265+989)/2,225,35,35,265,989)
        self.cross_button=Button("UI/button_x.png","UI/button_x_hover.png",1000,100,40,40,toggle)
        self.save_button=Button('UI/button_save.png',"UI/button_save_hover.png",300,500,100,100,lambda :game_scene.game_manager.save('saves/game0.json'))
        self.load_button=Button("UI/button_load.png","UI/button_load_hover.png",410,500,100,100,lambda :self.load(game_scene))
    def load(self,gamescene):
        print("Loading Save File...")
        new_manager = GameManager.load('saves/game0.json')
        
        if new_manager:
            # 1. [關鍵] 更新全域變數 (這才是真正的同步)
            scene_manager.game_manager = new_manager
            gamescene.game_manager=new_manager
            # 2. [關鍵] 強制重啟 GameScene
            # 這會做幾件事：
            # A. 銷毀當前的 GameScene
            # B. 建立新的 GameScene (這時會讀到上面的 new_manager)
            # C. 因為 new_manager 裡的 player 座標是讀檔來的，所以玩家會「瞬間傳送」回存檔點
            scene_manager.change_scene("game") 
            
            print("Game Reloaded and Synced!")
        else:
            print("Failed to load save file.")
    def switch(self):
        #print("SWITCH")
        if self.is_mute:
            self.mute_button=self.off_button
            self.is_mute^=1
            sound_manager.resume_all()
            self.mute_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Mute:Off",True,(0,0,0))
        else :
            self.mute_button=self.on_button
            self.is_mute^=1
            sound_manager.pause_all()
            self.mute_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Mute:On",True,(0,0,0))
        
    def update(self,dt):
        self.bar_slide.update(dt)
        self.cross_button.update(dt)
        self.back_button.update(dt)
        self.mute_button.update(dt)
        self.volume_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render(f"Volume:{int(self.bar_slide.get_percent()*100)}%",True,(0,0,0))
        sound_manager.set_volume(self.bar_slide.get_percent())
        self.save_button.update(dt)
        self.load_button.update(dt)
    def draw(self,screen:pg.Surface):
        screen.blit(self.mask,(0,0))
        screen.blit(self.Broad,(GameSettings.SCREEN_WIDTH/2-96*9/2,GameSettings.SCREEN_HEIGHT/2-64*9/2))
            
        screen.blit(self.setting_text,(250,100))    
        screen.blit(self.volume_text,(250,175))    
        screen.blit(self.mute_text,(250,300))    
        screen.blit(self.bar,(250,225))
        self.cross_button.draw(screen)
        self.mute_button.draw(screen)
        self.back_button.draw(screen)
        self.bar_slide.draw(screen)
        self.save_button.draw(screen)
        self.load_button.draw(screen)