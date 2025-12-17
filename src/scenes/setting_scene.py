import pygame as pg
from src.utils import GameSettings
from src.sprites import BackgroundSprite
from src.scenes.scene import Scene
from src.interface.components import Button
from src.core.services import scene_manager,sound_manager,input_manager
from typing import  override

class SettingScene(Scene):
    Background:BackgroundSprite
    Broad:pg.Surface
    mute_button: Button
    on_button: Button
    off_button: Button
    back_button: Button
    mask:pg.Surface
    setting_text:pg.Surface
    volume_text:pg.Surface
    mute_text:pg.Surface
    bar:pg.Surface
    is_mute:bool
    def __init__(self):
        super().__init__()
        self.Background=BackgroundSprite("backgrounds/background1.png")
        self.off_button=Button("UI/raw/UI_Flat_ToggleOff01a.png",
                          "UI/raw/UI_Flat_ToggleOff02a.png",
                          440,290,
                          40,40,lambda:self.switch())
        self.on_button=Button("UI/raw/UI_Flat_ToggleOn01a.png",
                          "UI/raw/UI_Flat_ToggleOn02a.png",
                          440,290,
                          40,40,lambda:self.switch())
        self.back_button=Button("UI/button_back.png",
                                "UI/button_back_hover.png",
                                250,550,
                                40,40,lambda:scene_manager.change_scene("menu"))
        self.mute_button=self.off_button
        self.is_mute=0
        self.mask=pg.image.load("assets/images/backgrounds/gray_mask.png")
        self.mask=pg.transform.scale(self.mask,(GameSettings.SCREEN_WIDTH,GameSettings.SCREEN_HEIGHT))
        self.mask.set_alpha(128)
        self.Broad=pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png")
        self.Broad=pg.transform.scale(self.Broad,(96*9,64*9))
        
        self.setting_text=pg.font.Font("assets/fonts/Minecraft.ttf",35).render("SETTING",True,(0,0,0))
        self.volume_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Volume",True,(0,0,0))
        self.mute_text=pg.font.Font("assets/fonts/Minecraft.ttf",30).render("Mute:Off",True,(0,0,0))
        self.bar=pg.image.load("assets/images/UI/raw/music_bar.png")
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
           

    @override
    def update(self,dt:float)->None:
        self.mute_button.update(dt)
        self.back_button.update(dt)
    @override
    def draw(self,screen:pg.Surface)->None:
        self.Background.draw(screen)
        screen.blit(self.mask,(0,0))
        screen.blit(self.Broad,(GameSettings.SCREEN_WIDTH/2-96*9/2,GameSettings.SCREEN_HEIGHT/2-64*9/2))
        
        screen.blit(self.setting_text,(250,100))    
        screen.blit(self.volume_text,(250,175))    
        screen.blit(self.mute_text,(250,300))    
        screen.blit(self.bar,(250,225))
        self.mute_button.draw(screen)
        self.back_button.draw(screen)
'''
[TODO HACKATHON 5]
Try to mimic the menu_scene.py or game_scene.py to create this new scene
'''
