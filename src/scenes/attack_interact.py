import pygame as pg
import random
from src.utils import GameSettings
from src.core.services import input_manager, scene_manager
from src.core.battle_mechanism import BattleMechanism
from src.data.bag import Bag

class Attack_interact:
    def __init__(self, my_monster: dict, enemy_monster: dict, bag: Bag, scene_ref):
        self.bag = bag
        self.scene_ref = scene_ref
        
        self.my_monster = my_monster
        self.enemy_monster = enemy_monster

        # [初始化] 確保攻擊力與經驗值存在 (依照 atk_rate 公式保底)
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
        
        self.message = "Rival challenges you to a battle!"
        self.effect_message = ""
        self.timer = 0
        self.anim_duration = 0.5
        
        self.my_attack_img = pg.image.load('assets/images/attack/attack1.png')
        self.enemy_attack_img = pg.image.load('assets/images/attack/attack2.png')
        
        self.my_pos = (500, 350)
        self.enemy_pos = (850, 100)

    def _sync_data_to_bag(self):
        """將當前戰鬥數據同步回背包真實資料中"""
        if self.bag._monsters_data:
            # 使用 update 確保進化後的名稱、ID、圖片都被同步
            self.bag._monsters_data[0].update(self.my_monster)

    def _find_monster_by_id(self, mon_id):
        """用 ID 查找靜態怪獸資料"""
        for m in self.scene_ref.static_monsters:
            if m['id'] == mon_id:
                return m
        return None

    def _check_evolution(self):
        """檢查是否滿足進化條件並執行進化"""
        next_id = self.my_monster.get('next_evolution_id')
        if next_id is not None:
            # 讀取 evolution_level (如果沒有則預設 100 以防誤觸)
            evo_level = self.my_monster.get('evolution_level', 100)
            
            if self.my_monster['level'] >= evo_level:
                next_form = self._find_monster_by_id(next_id)
                if next_form:
                    old_name = self.my_monster['name']
                    
                    # 1. 更新基本資料
                    self.my_monster['id'] = next_form['id']
                    self.my_monster['name'] = next_form['name']
                    self.my_monster['sprite_path'] = next_form['sprite_path']
                    self.my_monster['next_evolution_id'] = next_form.get('next_evolution_id')
                    self.my_monster['evolution_level'] = next_form.get('evolution_level')
                    
                    # 2. 更新成長基底 (重要：這樣下次升級才會用新的成長率)
                    self.my_monster['base_hp'] = next_form['base_hp']
                    self.my_monster['base_atk'] = next_form['base_atk']
                    self.my_monster['hp_rate'] = next_form['hp_rate']
                    self.my_monster['atk_rate'] = next_form['atk_rate']
                    self.my_monster['element'] = next_form['element']

                    # 3. 進化數值重算 (依據新形態的 Base + Rate * Level)
                    # 這一步確保數值不會錯亂或突破上限
                    level = self.my_monster['level']
                    new_max_hp = int(next_form['base_hp'] + (level - 1) * next_form['hp_rate'])
                    new_atk = int(next_form['base_atk'] + (level - 1) * next_form['atk_rate'])

                    self.my_monster['max_hp'] = new_max_hp
                    self.my_monster['atk'] = new_atk
                    self.my_monster['hp'] = new_max_hp # 進化後回滿血

                    # 4. 刷新畫面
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
        
        if item_name == "Pokeball":
            self.message = "You can't catch another trainer's Pokemon!"
            self.stage = 'enemy_turn' 
            self.timer = -1.0
            return

        found_item = None
        for item in self.bag._items_data:
            if item['name'] == item_name:
                found_item = item
                break
        
        if found_item and found_item['count'] > 0:
            used_turn = True
            if item_name == "Heal Potion":
                heal_amount = 50
                # 這裡確保不會超過 max_hp
                self.my_monster['hp'] = min(self.my_monster['max_hp'], self.my_monster['hp'] + heal_amount)
                self.message = f"Used Heal Potion! {self.my_monster['name']} recovered HP."
                found_item['count'] -= 1
            elif item_name == "Strength Potion":
                current_atk = self.my_monster.get('atk', 10)
                self.my_monster['atk'] = int(current_atk * 1.5)
                self.message = f"Used Strength Potion! Attack rose!"
                found_item['count'] -= 1
            elif item_name == "Defense Potion":
                self.defense_multiplier = 0.5
                self.message = f"Used Defense Potion! Defense rose!"
                found_item['count'] -= 1
            else:
                self.message = "This item cannot be used right now."
                used_turn = False

            if found_item and found_item.get('count', 0) <= 0 and found_item['name'] != "Coins":
                self.bag._items_data.remove(found_item)
            
            self._sync_data_to_bag()
            if used_turn:
                self.stage = 'enemy_turn'
                self.timer = -1.0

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
            self.stage = 'enemy_turn'
            self.timer = -1.0

    def on_run(self):
        if self.stage == 'menu':
            self._sync_data_to_bag()
            scene_manager.change_scene('game')

    def update(self, dt):
        if self.stage == 'intro':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'intro_send'
                self.message = f"Rival sent out {self.enemy_monster['name']}!"
            return
        elif self.stage == 'intro_send':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self.stage = 'menu'
                self.message = f"What will {self.my_monster['name']} do?"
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
                    gain_exp = self.enemy_monster['level'] * 600
                    self.my_monster['exp'] += gain_exp
                    self.message = f"Rival's {self.enemy_monster['name']} fainted! Gained {gain_exp} XP."
                    
                    # --- [升級邏輯修復] ---
                    needed_exp = 100 * self.my_monster['level']
                    if self.my_monster['exp'] >= needed_exp:
                        self.my_monster['level'] += 1
                        self.my_monster['exp'] -= needed_exp
                        
                        # [重點] 重新計算 max_hp，而不是累加，防止數值錯亂
                        # 讀取 static data 來計算是比較安全的，但這裡用當前 monster 資料裡的 rate
                        base_hp = self.my_monster.get('base_hp', 10)
                        hp_rate = self.my_monster.get('hp_rate', 5)
                        base_atk = self.my_monster.get('base_atk', 5)
                        atk_rate = self.my_monster.get('atk_rate', 2)
                        
                        self.my_monster['max_hp'] = int(base_hp + (self.my_monster['level'] - 1) * hp_rate)
                        self.my_monster['atk'] = int(base_atk + (self.my_monster['level'] - 1) * atk_rate)
                        self.my_monster['hp'] = self.my_monster['max_hp'] # 升級回滿血
                        
                        self.message = f"Level Up! Now Lv.{self.my_monster['level']}!"
                        
                        # --- [新增] 檢查進化 ---
                        self._check_evolution()

                    self._sync_data_to_bag()
                else:
                    self.message = f"It took {self.damage_deal} dmg. {self.effect_message}"
                    self.timer = -1.0
                    self.stage = 'enemy_turn'

        elif self.stage == 'enemy_turn':
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self._enemy_action()

        elif self.stage == 'enemy_anim':
            self.timer += dt
            if self.timer >= self.anim_duration:
                self.my_monster['hp'] -= self.damage_deal
                if self.my_monster['hp'] <= 0: self.my_monster['hp'] = 0
                self._sync_data_to_bag()

                if self.my_monster['hp'] <= 0:
                    self.stage = 'lose'
                    self.message = f"{self.my_monster['name']} fainted... You lost."
                else:
                    msg_extra = " (Reduced)" if self.defense_multiplier < 1.0 else ""
                    self.message = f"Ouch! Took {self.damage_deal} dmg{msg_extra}. {self.effect_message}"
                    self.stage = 'menu'

        elif self.stage in ['win', 'lose']:
            if input_manager.key_released(pg.K_SPACE) or pg.mouse.get_pressed()[0]:
                self._sync_data_to_bag()
                scene_manager.change_scene('game')

    def _enemy_action(self):
        dmg, effect = BattleMechanism.calculate_damage(self.enemy_monster, self.my_monster)
        dmg = int(dmg * self.defense_multiplier)
        self.damage_deal = dmg
        self.effect_message = effect
        self.message = f"Rival's {self.enemy_monster['name']} attacks!"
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