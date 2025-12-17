import pygame as pg
import json
from src.utils import GameSettings
from src.utils.definition import Monster, Item


class Bag:
    _monsters_data: list[Monster]
    _items_data: list[Item]

    def __init__(self, monsters_data: list[Monster] | None = None, items_data: list[Item] | None = None):
        self._monsters_data = monsters_data if monsters_data else []
        self._items_data = items_data if items_data else []

    def update(self, dt: float):
        pass
    @staticmethod
    def monster_surface(monster:dict)->pg.Surface:
        banner=pg.image.load("assets/images/UI/raw/UI_Flat_Banner03a.png")
        banner=pg.transform.scale(banner,(400,80))
        monster_img=pg.image.load(f'assets/images/{monster["sprite_path"]}')
        monster_img=pg.transform.scale(monster_img,(70,70))
        name=pg.font.Font("assets/fonts/Minecraft.ttf",20).render(f"{monster["name"]}",True,(0,0,0))
        level=pg.font.Font("assets/fonts/Minecraft.ttf",20).render(f"lv{monster["level"]}",True,(0,0,0))
        hp_font=pg.font.Font("assets/fonts/Minecraft.ttf",20).render(f"{monster['hp']}/{monster['max_hp']}",True,(0,0,0))
        full_hp=pg.image.load('assets/images/UI/raw/UI_Flat_BarFill01a.png')
        dark_hp=pg.image.load("assets/images/UI/raw/UI_Flat_BarFill01b.png")
        full_hp=pg.transform.scale(full_hp,(150*(monster["hp"]/monster["max_hp"]),10))
        dark_hp=pg.transform.scale(dark_hp,(150,10))
        base=pg.Surface(banner.get_size(),pg.SRCALPHA)
        base.blit(banner,(0,0))
        base.blit(monster_img,(25,-5))
        base.blit(name,(100,10))
        base.blit(level,(300,25))
        base.blit(hp_font,(100,45))
        base.blit(dark_hp,(100,30))
        base.blit(full_hp,(100,30))
        return base
    @staticmethod
    def item_surface(item:dict)->pg.Surface:
        name=pg.font.Font("assets/fonts/Minecraft.ttf",20).render(f"{item["name"]}",True,(0,0,0))
        count=pg.font.Font("assets/fonts/Minecraft.ttf",20).render(f"x{item["count"]}",True,(0,0,0))
        item_img=pg.image.load(f"assets/images/{item['sprite_path']}")
        item_img=pg.transform.scale(item_img,(50,50))
        base=pg.Surface((300,50),pg.SRCALPHA)

        base.blit(name,(60,0))
        base.blit(count,(180,20))
        base.blit(item_img,(0,0))
        return base 
    def draw(self, screen: pg.Surface):
        tmp=self.to_dict()
        dy=70
        cnt=0
        for monster in tmp["monsters"]:
            screen.blit(self.monster_surface(monster),(250,150+dy*cnt))
            cnt+=1
        cnt=0
        for item in tmp["items"]:
            screen.blit(self.item_surface(item),(700,150+dy*cnt))
            cnt+=1
    def to_dict(self) -> dict[str, object]:
        return {
            "monsters": list(self._monsters_data),
            "items": list(self._items_data)
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Bag":
        monsters = data.get("monsters") or []
        items = data.get("items") or []
        bag = cls(monsters, items)
        return bag