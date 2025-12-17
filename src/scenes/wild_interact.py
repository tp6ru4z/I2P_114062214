import pygame as pg
import random
import math
from src.utils import GameSettings
from src.core.services import input_manager, scene_manager
from src.data.bag import Bag
from src.core.battle_mechanism import BattleMechanism

class Wild_interact:
    def __init__(self, my_monster: dict, enemy_monster: dict, bag: Bag, scene_ref):
        self.bag = bag
        self.scene_ref = scene_ref 
        
        self.my_monster = my_monster
        self.enemy_monster = enemy_monster
        
        # [初始化] 確保攻擊力與經驗值存在
        for monster in [self.my_monster, self.enemy_monster]:
            if 'atk' not in monster:
                base = monster.get('base_atk', 10)
                rate = monster.get('atk_rate', 2.0)
                monster['atk'] = int(base + (monster.get('level', 1) - 1) * rate)

        if 'exp' not in self.my_monster: self.my_monster['exp'] = 0
        if 'max_exp' not in self.my_monster: self.my_monster['max_exp'] = 100 * self.my_monster['level']
        
        self.stage = 'intro'
        self.defense_multiplier = 1.0 
        
        self.dialogue = pg.image.load("assets/images/UI/raw/UI_Flat_FrameMarker01a.png")
        self.dialogue = pg.transform.scale(self.dialogue, (GameSettings.SCREEN_WIDTH, 200))
        self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 30)
        
        self.message = f"Wild {enemy_monster['name']} appeared!"
        self.effect_message = ""
        self.timer = 0
        self.anim_duration = 0.5
        
        self.my_attack_img = pg.image.load('assets/images/attack/attack1.png')
        self.enemy_attack_img = pg.image.load('assets/images/attack/attack2.png')
        self.ball_img = None 
        
        self.my_pos = (500, 350)
        self.enemy_pos = (850, 100)

    def _sync_data_to_bag(self):
        """同步關鍵數據回背包存檔"""
        if self.bag._monsters_data:
            self.bag._monsters_data[0].update(self.my_monster)

    def _find_monster_by_id(self, mon_id):
        for m in self.scene_ref.static_monsters:
            if m['id'] == mon_id: return m
        return None

    def _check_evolution(self):
        next_id = self.my_monster.get('next_evolution_id')
        if next_id is not None:
            evo_level = self.my_monster.get('evolution_level', 100)
            
            if self.my_monster['level'] >= evo_level:
                next_form = self._find_monster_by_id(next_id)
                if next_form:
                    old_name = self.my_monster['name']
                    self.my_monster['id'] = next_form['id']
                    self.my_monster['name'] = next_form['name']
                    self.my_monster['sprite_path'] = next_form['sprite_path']
                    self.my_monster['next_evolution_id'] = next_form.get('next_evolution_id')
                    self.my_monster['evolution_level'] = next_form.get('evolution_level')
                    self.my_monster['element'] = next_form['element']
                    
                    self.my_monster['base_hp'] = next_form['base_hp']
                    self.my_monster['base_atk'] = next_form['base_atk']
                    self.my_monster['hp_rate'] = next_form['hp_rate']
                    self.my_monster['atk_rate'] = next_form['atk_rate']

                    level = self.my_monster['level']
                    new_max_hp = int(next_form['base_hp'] + (level - 1) * next_form['hp_rate'])
                    new_atk = int(next_form['base_atk'] + (level - 1) * next_form['atk_rate'])

                    self.my_monster['max_hp'] = new_max_hp
                    self.my_monster['atk'] = new_atk
                    self.my_monster['hp'] = new_max_hp 
                    
                    self.scene_ref.refresh_my_sprite()
                    self.message = f"What? {old_name} evolved into {self.my_monster['name']}!"

    def on_attack_click(self):
        if self.stage == 'menu':
            dmg, effect = BattleMechanism.calculate_damage(self.my_monster, self.enemy_monster)
            self.damage_deal = dmg
            self.effect_message = effect
            self.message = f"{self.my_monster['name']} attacks!"
            self.stage = 'my_anim'
            self.timer = 0

    def on_use_item(self, item_name):
        if self.stage != 'menu': return
        
        found_item = None
        for item in self.bag._items_data:
            if item['name'] == item_name:
                found_item = item; break
        
        if found_item and found_item['count'] > 0:
            used_turn = True 
            if item_name == "Heal Potion":
                self.my_monster['hp'] = min(self.my_monster['max_hp'], self.my_monster['hp'] + 50)
                self.message = f"Used Heal Potion! HP restored."
                found_item['count'] -= 1
            elif item_name == "Strength Potion":
                self.my_monster['atk'] = int(self.my_monster['atk'] * 1.5)
                self.message = f"Used Strength Potion! Attack rose!"
                found_item['count'] -= 1
            elif item_name == "Defense Potion":
                self.defense_multiplier = 0.5
                self.message = f"Used Defense Potion! Defense rose!"
                found_item['count'] -= 1
            elif item_name == "Pokeball":
                path = f"assets/images/{found_item.get('sprite_path', 'items/ball.png')}"
                if hasattr(pg.image, 'load'):
                   try: self.ball_img = pg.transform.scale(pg.image.load(path), (100, 100))
                   except: pass
                self.message = "Threw a Pokeball!"
                self.stage = 'catch_anim'
                self.timer = 0
                found_item['count'] -= 1
                used_turn = False 
            else:
                self.message = "This item cannot be used here."
                used_turn = False

            if found_item['count'] <= 0:
                self.bag._items_data.remove(found_item)
            
            self._sync_data_to_bag()
            if used_turn:
                self.stage = 'enemy_turn'; self.timer = -1.0

    def on_switch_pokemon(self, new_index):
        if self.stage != 'menu': return
        if new_index == 0: return 
        monsters = self.bag._monsters_data
        if new_index < len(monsters):
            self._sync_data_to_bag()
            monsters[0], monsters[new_index] = monsters[new_index], monsters[0]
            self.my_monster = monsters[0]
            self.scene_ref.refresh_my_sprite()
            self.defense_multiplier = 1.0 
            self.message = f"Go! {self.my_monster['name']}!"
            self.stage = 'enemy_turn'; self.timer = -1.0

    def on_run(self):
        if self.stage == 'menu':
            self._sync_data_to_bag()
            # [修正] 呼叫 scene_ref 的方法
            self.scene_ref.quit_battle('run')

    def update(self, dt):
        if self.stage == 'intro':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'intro_send'; self.message = f"Go! {self.my_monster['name']}!"
            return
        elif self.stage == 'intro_send':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'menu'; self.message = f"What will {self.my_monster['name']} do?"
            return

        if self.timer < 0:
            self.timer += dt
            if self.timer >= 0:
                self.timer = 0
                if self.stage == 'enemy_turn': self._enemy_action()
            return

        if self.stage == 'my_anim':
            self.timer += dt
            if self.timer >= self.anim_duration:
                self.enemy_monster['hp'] -= self.damage_deal
                if self.enemy_monster['hp'] <= 0:
                    self.enemy_monster['hp'] = 0
                    self.stage = 'win'
                    gain_exp = self.enemy_monster['level'] * 50 
                    self.my_monster['exp'] += gain_exp
                    self.message = f"You Won! Gained {gain_exp} XP."
                    
                    needed_exp = 100 * self.my_monster['level']
                    if self.my_monster['exp'] >= needed_exp:
                        self.my_monster['level'] += 1
                        self.my_monster['exp'] -= needed_exp
                        
                        base_hp = self.my_monster.get('base_hp', 10)
                        hp_rate = self.my_monster.get('hp_rate', 5)
                        base_atk = self.my_monster.get('base_atk', 5)
                        atk_rate = self.my_monster.get('atk_rate', 2)
                        
                        self.my_monster['max_hp'] = int(base_hp + (self.my_monster['level'] - 1) * hp_rate)
                        self.my_monster['atk'] = int(base_atk + (self.my_monster['level'] - 1) * atk_rate)
                        self.my_monster['hp'] = self.my_monster['max_hp']
                        
                        self.message = f"Level Up! Now Lv.{self.my_monster['level']}!"
                        self._check_evolution()

                    self._sync_data_to_bag()
                else:
                    self.message = f"{self.enemy_monster['name']} took {self.damage_deal} dmg. {self.effect_message}"
                    self.timer = -1.0; self.stage = 'enemy_turn'

        elif self.stage == 'enemy_turn':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]: self._enemy_action()

        elif self.stage == 'enemy_anim':
            self.timer += dt
            if self.timer >= self.anim_duration:
                self.my_monster['hp'] -= self.damage_deal
                if self.my_monster['hp'] <= 0: self.my_monster['hp'] = 0
                self._sync_data_to_bag()
                if self.my_monster['hp'] <= 0:
                    self.stage = 'lose'
                    self.message = f"{self.my_monster['name']} fainted... You blacked out."
                else:
                    msg_extra = " (Reduced)" if self.defense_multiplier < 1.0 else ""
                    self.message = f"Ouch! Took {self.damage_deal} dmg{msg_extra}. {self.effect_message}"
                    self.stage = 'menu'

        elif self.stage == 'catch_anim':
            self.timer += dt
            if self.timer >= self.anim_duration * 2:
                hp_percent = self.enemy_monster['hp'] / self.enemy_monster['max_hp']
                catch_rate = (1.0 - hp_percent) * 0.8 + 0.2
                if random.random() < catch_rate:
                    self.stage = 'caught'
                    self.message = f"Gotcha! {self.enemy_monster['name']} was caught!"
                    self.bag._monsters_data.append(self.enemy_monster)
                    self._sync_data_to_bag()
                else:
                    self.message = f"Oh no! The Pokemon broke free!"
                    self.stage = 'enemy_turn'; self.timer = -1.0

        if self.stage == 'menu' and self.timer == 0 and not self.message.startswith("What will"):
             self.message = f"What will {self.my_monster['name']} do?"

        elif self.stage in ['win', 'lose', 'caught']:
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self._sync_data_to_bag()
                # [修正] 呼叫 scene_ref 的方法
                self.scene_ref.quit_battle(self.stage)

    def _enemy_action(self):
        dmg, effect = BattleMechanism.calculate_damage(self.enemy_monster, self.my_monster)
        dmg = int(dmg * self.defense_multiplier)
        self.damage_deal = dmg
        self.effect_message = effect
        self.message = f"Wild {self.enemy_monster['name']} attacks!"
        self.stage = 'enemy_anim'
        self.timer = 0

    def draw(self, screen: pg.Surface):
        screen.blit(self.dialogue, (0, GameSettings.SCREEN_HEIGHT - 200))
        text_surf = self.font.render(self.message, True, (0, 0, 0))
        screen.blit(text_surf, (40, GameSettings.SCREEN_HEIGHT - 160))
        if self.stage == 'my_anim':
            progress = self.timer / self.anim_duration
            cur_x = self.my_pos[0] + (self.enemy_pos[0] - self.my_pos[0]) * progress
            cur_y = self.my_pos[1] + (self.enemy_pos[1] - self.my_pos[1]) * progress
            screen.blit(self.my_attack_img, (cur_x, cur_y))
        elif self.stage == 'enemy_anim':
            progress = self.timer / self.anim_duration
            cur_x = self.enemy_pos[0] + (self.my_pos[0] - self.enemy_pos[0]) * progress
            cur_y = self.enemy_pos[1] + (self.my_pos[1] - self.enemy_pos[1]) * progress
            screen.blit(self.enemy_attack_img, (cur_x, cur_y))
        elif self.stage == 'catch_anim' and self.ball_img:
            progress = self.timer / (self.anim_duration * 2)
            cur_x = self.my_pos[0] + (self.enemy_pos[0] - self.my_pos[0]) * progress
            cur_y = self.my_pos[1] + (self.enemy_pos[1] - self.my_pos[1]) * progress - 100 * (0.5 - abs(progress - 0.5))
            screen.blit(self.ball_img, (cur_x, cur_y))