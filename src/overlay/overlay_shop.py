from src.interface.components import Button
import pygame as pg
import json
import os
import random 
from src.utils import GameSettings
from src.core.managers import game_manager
from src.core.services import input_manager # 確保引用 input_manager

class Overlay_shop:
    def __init__(self, toggle, scene):
        # --- UI 初始化 ---
        self.mask = pg.image.load("assets/images/backgrounds/gray_mask.png")
        self.mask = pg.transform.scale(self.mask, (GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT))
        self.mask.set_alpha(128)
        
        self.Broad = pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png")
        self.Broad = pg.transform.scale(self.Broad, (96 * 9, 64 * 9))
        
        self.frame_w, self.frame_h = self.Broad.get_size()
        self.frame_x = (GameSettings.SCREEN_WIDTH - self.frame_w) // 2
        self.frame_y = (GameSettings.SCREEN_HEIGHT - self.frame_h) // 2
        
        self.scene = scene
        self.mode = "buy"

        self.notification_text = ""
        self.notification_timer = 0
        self.notification_font = pg.font.Font("assets/fonts/Minecraft.ttf", 24)
        self.notify_bg = pg.Surface((300, 50), pg.SRCALPHA)
        self.notify_bg.fill((50, 50, 50, 180))

        # --- [新增] 捲動與分頁設定 ---
        self.scroll_offset = 0
        self.ITEMS_PER_PAGE = 4 # 一頁顯示 4 個項目

        # --- 按鈕初始化 ---
        # 1. 關閉按鈕
        self.cross_button = Button(
            img_path="UI/button_x.png", 
            img_hovered_path="UI/button_x_hover.png",
            x=self.frame_x + self.frame_w - 60, 
            y=self.frame_y + 20, 
            width=40, height=40,
            on_click=toggle
        )
        
        # 2. Buy 按鈕
        self.btn_buy = Button(
            img_path="UI/raw/UI_Flat_Button02a_2.png", 
            img_hovered_path="UI/raw/UI_Flat_Button02a_1.png", 
            x=self.frame_x + 80, 
            y=self.frame_y + 80, 
            width=100, height=50, 
            on_click=lambda: self._set_mode("buy")
        )

        # 3. Sell 按鈕
        self.btn_sell = Button(
            img_path="UI/raw/UI_Flat_Button02a_2.png", 
            img_hovered_path="UI/raw/UI_Flat_Button02a_1.png", 
            x=self.frame_x + 200, 
            y=self.frame_y + 80, 
            width=100, height=50, 
            on_click=lambda: self._set_mode("sell")
        )

        # 4. Refresh 按鈕
        self.btn_refresh = Button(
            img_path="UI/raw/UI_Flat_Button02a_2.png", 
            img_hovered_path="UI/raw/UI_Flat_Button02a_1.png", 
            x=self.frame_x + 320, 
            y=self.frame_y + 80, 
            width=100, height=50, 
            on_click=self._refresh_shop_logic
        )

        # --- 字體設定 ---
        self.font_title = pg.font.Font("assets/fonts/Minecraft.ttf", 40)
        self.font_btn = pg.font.Font("assets/fonts/Minecraft.ttf", 25)
        self.font_small = pg.font.Font("assets/fonts/Minecraft.ttf", 20)
        self.font_hint = pg.font.Font("assets/fonts/Minecraft.ttf", 18) # 提示文字字體
        
        self.text_buy = self.font_btn.render("BUY", True, (0, 0, 0))
        self.text_sell = self.font_btn.render("SELL", True, (0, 0, 0))
        self.font_refresh = pg.font.Font("assets/fonts/Minecraft.ttf", 20) 
        self.text_refresh = self.font_refresh.render("REFRESH", True, (0, 0, 0))

        # --- 資料載入 ---
        self.shop_items = self._load_json("saves/item.json", "items")
        self.shop_monsters = self._load_json("saves/monster.json", "monsters")
        
        self.item_lookup = {item['name']: item for item in self.shop_items}
        self.monster_lookup = {mon['name']: mon for mon in self.shop_monsters}

        self.item_buttons = [] 
        
        # 初始處理
        self._randomize_shop_monsters()
        self._refresh_item_buttons() 

    def _randomize_shop_monsters(self):
        """打亂順序並給予每隻商店怪獸隨機等級 1~5"""
        if not self.shop_monsters:
            return
        random.shuffle(self.shop_monsters)
        for mon in self.shop_monsters:
            mon['level'] = random.randint(1, 5)

    def _refresh_shop_logic(self):
        if self.mode != "buy":
            self._show_notification("Can only refresh in BUY mode!")
            return

        # 重新讀取 JSON (補貨)
        self.shop_monsters = self._load_json("saves/monster.json", "monsters")
        self._randomize_shop_monsters()
        
        # 重置捲動
        self.scroll_offset = 0
        self._refresh_item_buttons()
        
        self._show_notification("Shop Refreshed!")

    def _refresh_item_buttons(self):
        self.item_buttons.clear()
        
        # 1. 決定資料來源
        if self.mode == "buy":
            monsters = self.shop_monsters
            items = self.shop_items
        else:
            monsters = self.scene.game_manager.bag._monsters_data
            items = self.scene.game_manager.bag._items_data
        
        # 2. [核心修改] 計算分頁切片 (Slicing)
        # 根據 scroll_offset 只取出一部分的資料來生成按鈕
        visible_monsters = monsters[self.scroll_offset : self.scroll_offset + self.ITEMS_PER_PAGE]
        visible_items = items[self.scroll_offset : self.scroll_offset + self.ITEMS_PER_PAGE]

        dy = 100 
        
        # 3. 生成可見範圍內的怪物按鈕
        for i, mon in enumerate(visible_monsters):
            btn_x = self.frame_x + 400
            btn_y = self.frame_y + 170 + dy * i + 10
            
            btn = Button(
                img_path="UI/button_shop.png",
                img_hovered_path="UI/button_shop_hover.png",
                x=btn_x, y=btn_y,
                width=40, height=40,
                # 注意 lambda 的 capture 問題，這裡 mon 是正確的參考
                on_click=lambda m=mon: self._process_transaction(m, is_monster=True)
            )
            self.item_buttons.append(btn)

        # 4. 生成可見範圍內的道具按鈕
        for i, item in enumerate(visible_items):
            btn_x = self.frame_x + 790
            btn_y = self.frame_y + 170 + dy * i + 10
            
            btn = Button(
                img_path="UI/button_shop.png",
                img_hovered_path="UI/button_shop_hover.png",
                x=btn_x, y=btn_y,
                width=40, height=40,
                on_click=lambda it=item: self._process_transaction(it, is_monster=False)
            )
            self.item_buttons.append(btn)

    def _calculate_monster_stats(self, static_monster_data, target_level):
        base_hp = static_monster_data.get("base_hp", 10)
        hp_rate = static_monster_data.get("hp_rate", 2)
        base_atk = static_monster_data.get("base_atk", 5)
        atk_rate = static_monster_data.get("atk_rate", 1)
        
        final_hp = int(base_hp + (target_level - 1) * hp_rate)
        final_atk = int(base_atk + (target_level - 1) * atk_rate)
        
        return final_hp, final_atk

    def _calculate_price(self, item_name: str, is_monster: bool, level: int = 1) -> int:
        base_price = 0
        if is_monster:
            data = self.monster_lookup.get(item_name)
            base_price = data.get('base_price', 0) if data else 0
        else:
            data = self.item_lookup.get(item_name)
            base_price = data.get('base_price', 300) if data else 300 

        if self.mode == "buy":
            if is_monster:
                multiplier = 1 + (level - 1) * 0.2
                return int(base_price * multiplier)
            return base_price 
        else:
            if is_monster:
                price = (base_price * level) // 2
            else:
                price = base_price // 2
            return max(1, price)

    def _show_notification(self, text: str):
        self.notification_text = text
        self.notification_timer = 2.0

    def _set_mode(self, mode: str):
        self.mode = mode
        self.notification_text = ""
        # 切換模式時，重置捲動位置
        self.scroll_offset = 0
        self._refresh_item_buttons()

    def _load_json(self, path: str, key: str) -> list:
        if not os.path.exists(path): return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get(key, [])
        except Exception: return []

    def _get_player_money(self) -> int:
        bag = self.scene.game_manager.bag
        for item in bag._items_data:
            if item["name"] == "Coins":
                return item.get("count", 0)
        return 0

    def _update_player_money(self, amount: int):
        bag = self.scene.game_manager.bag
        found = False
        for item in bag._items_data:
            if item["name"] == "Coins":
                item["count"] += amount
                if item["count"] < 0: item["count"] = 0
                found = True
                break
        
        if not found and amount > 0:
            new_coin = {"name": "Coins", "sprite_path": "ingame_ui/coin.png", "price": 1, "count": amount}
            bag._items_data.append(new_coin)

    def _process_transaction(self, item_data: dict, is_monster: bool):
        bag = self.scene.game_manager.bag
        current_money = self._get_player_money()
        transaction_success = False

        item_level = item_data.get('level', 1)
        price = self._calculate_price(item_data['name'], is_monster, item_level)

        if self.mode == "buy":
            if current_money >= price:
                self._update_player_money(-price)
                if is_monster:
                    static_data = self.monster_lookup.get(item_data['name'])
                    buy_level = item_level
                    max_hp, atk = self._calculate_monster_stats(static_data, buy_level)
                    
                    new_mon = {
                        "name": item_data['name'],
                        "level": buy_level,
                        "hp": max_hp,
                        "max_hp": max_hp,
                        "atk": atk, # 確保 atk 被寫入
                        "exp": 0,
                        "next_level_exp": 100 * buy_level
                    }
                    bag._monsters_data.append(new_mon)
                    
                    if item_data in self.shop_monsters:
                        self.shop_monsters.remove(item_data)
                else:
                    found = False
                    for bag_item in bag._items_data:
                        if bag_item["name"] == item_data["name"]:
                            bag_item["count"] += 1
                            found = True
                            break
                    if not found:
                        new_item = {"name": item_data["name"], "count": 1}
                        bag._items_data.append(new_item)
                
                msg = f"Bought {item_data['name']}"
                if is_monster: msg += f" (Lv.{buy_level})!"
                self._show_notification(msg)
                transaction_success = True
            else:
                self._show_notification("Not enough money!")

        elif self.mode == "sell":
            if item_data["name"] == "Coins":
                self._show_notification("Cannot sell money!")
                return

            self._update_player_money(price)

            if is_monster:
                if item_data in bag._monsters_data:
                    bag._monsters_data.remove(item_data)
            else:
                if item_data["count"] > 1:
                    item_data["count"] -= 1
                else:
                    if item_data in bag._items_data:
                        bag._items_data.remove(item_data)
            
            self._show_notification(f"Sold {item_data['name']} for ${price}")
            transaction_success = True
        
        if transaction_success:
            # 交易成功後，可能導致列表變短，需要檢查 offset 是否越界
            self._refresh_item_buttons()

    def update(self, dt):
        self.cross_button.update(dt)
        self.btn_buy.update(dt)
        self.btn_sell.update(dt)
        self.btn_refresh.update(dt)

        # --- [新增] 捲動輸入監聽 ---
        if self.mode == "buy":
            monsters = self.shop_monsters
            items = self.shop_items
        else:
            monsters = self.scene.game_manager.bag._monsters_data
            items = self.scene.game_manager.bag._items_data
            
        # 找出較長的那個列表來決定最大捲動範圍
        max_len = max(len(monsters), len(items))
        max_scroll = max(0, max_len - self.ITEMS_PER_PAGE)
        
        need_refresh = False
        
        if input_manager.key_released(pg.K_DOWN):
            if self.scroll_offset < max_scroll:
                self.scroll_offset += 1
                need_refresh = True
        
        elif input_manager.key_released(pg.K_UP):
            if self.scroll_offset > 0:
                self.scroll_offset -= 1
                need_refresh = True
                
        if need_refresh:
            self._refresh_item_buttons()

        # 更新按鈕
        for btn in self.item_buttons:
            btn.update(dt)

        if self.notification_timer > 0:
            self.notification_timer -= dt

    def draw(self, screen):
        screen.blit(self.mask, (0, 0))
        screen.blit(self.Broad, (self.frame_x, self.frame_y))
        
        title_text = f"SHOP - {self.mode.upper()}"
        money_text = f"Coins: {self._get_player_money()}"
        
        screen.blit(self.font_title.render(title_text, True, (0, 0, 0)), 
                    (self.frame_x + 50, self.frame_y + 40))
        screen.blit(self.font_title.render(money_text, True, (255, 215, 0)), 
                    (self.frame_x + 450, self.frame_y + 40))

        # 提示文字
        hint_surf = self.font_hint.render("Use Arrow Keys to Scroll", True, (100, 100, 100))
        screen.blit(hint_surf, (self.frame_x + 600, self.frame_y + 95))

        # 功能按鈕
        self.cross_button.draw(screen)
        
        self.btn_buy.draw(screen)
        screen.blit(self.text_buy, (self.frame_x + 105, self.frame_y + 92)) 
        
        self.btn_sell.draw(screen)
        screen.blit(self.text_sell, (self.frame_x + 220, self.frame_y + 92))
        
        self.btn_refresh.draw(screen)
        screen.blit(self.text_refresh, (self.frame_x + 325, self.frame_y + 95))

        bag_renderer = self.scene.game_manager.bag
        
        # 決定資料來源
        if self.mode == "buy":
            raw_monsters_list = self.shop_monsters
            raw_items_list = self.shop_items
        else:
            raw_monsters_list = bag_renderer._monsters_data
            raw_items_list = bag_renderer._items_data

        # --- [核心修改] 只繪製可見範圍的項目 ---
        visible_monsters = raw_monsters_list[self.scroll_offset : self.scroll_offset + self.ITEMS_PER_PAGE]
        visible_items = raw_items_list[self.scroll_offset : self.scroll_offset + self.ITEMS_PER_PAGE]

        dy = 100
        
        # --- 繪製怪物 ---
        for i, monster in enumerate(visible_monsters):
            static_data = self.monster_lookup.get(monster['name'], {})
            draw_data = static_data.copy()
            draw_data.update(monster)
            
            if self.mode == "buy":
                preview_level = monster.get("level", 1)
                p_max_hp, p_atk = self._calculate_monster_stats(static_data, preview_level)
                draw_data.update({
                    "hp": p_max_hp, 
                    "max_hp": p_max_hp, 
                    "level": preview_level,
                    "atk": p_atk
                })
            else:
                current_level = monster.get("level", 1)
                _, p_atk = self._calculate_monster_stats(static_data, current_level)
                draw_data["atk"] = p_atk
            
            base_x = self.frame_x + 50
            base_y = self.frame_y + 170 + dy * i 
            
            surf = bag_renderer.monster_surface(draw_data)
            screen.blit(surf, (base_x, base_y))
            
            # 價格
            price = self._calculate_price(monster['name'], is_monster=True, level=draw_data.get('level', 1))
            price_color = (200, 0, 0) if self.mode == "buy" else (0, 150, 0)
            price_surf = self.font_small.render(f"${price}", True, price_color)
            screen.blit(price_surf, (base_x + 340 + 10, base_y + 10 - 25))

        # --- 繪製道具 ---
        for i, item in enumerate(visible_items):
            static_item_data = self.item_lookup.get(item['name'], {})
            draw_data = static_item_data.copy()
            draw_data.update(item)
            
            if self.mode == "buy": draw_data["count"] = "Inf" 
            
            base_x = self.frame_x + 520
            base_y = self.frame_y + 170 + dy * i
            surf = bag_renderer.item_surface(draw_data)
            screen.blit(surf, (base_x, base_y))
            
            price = self._calculate_price(item['name'], is_monster=False)
            price_color = (200, 0, 0) if self.mode == "buy" else (0, 150, 0)
            price_surf = self.font_small.render(f"${price}", True, price_color)
            screen.blit(price_surf, (base_x + 260 + 10, base_y + 10 - 25))

        # 繪製按鈕
        for btn in self.item_buttons:
            btn.draw(screen)

        # 繪製通知
        if self.notification_timer > 0:
            target_x = 20
            target_y = GameSettings.SCREEN_HEIGHT - 70
            screen.blit(self.notify_bg, (target_x, target_y))
            text_surf = self.notification_font.render(self.notification_text, True, (255, 255, 255))
            text_rect = text_surf.get_rect(midleft=(target_x + 20, target_y + 25))
            screen.blit(text_surf, text_rect)