import pygame as pg
import time

from src.scenes.scene import Scene
from src.core import GameManager, OnlineManager
from src.utils import Logger, PositionCamera, GameSettings, Position
from src.core.services import sound_manager, scene_manager, input_manager
from src.interface.components import Button
from src.overlay import Overlay_setting, Overlay_bag, Overlay_shop
from src.scenes.battle_transiton import BattleTransition
from src.entities.enemy_trainer import EnemyTrainerClassification
from src.utils import Direction
from src.overlay.overlay_ta import Overlay_TA
from src.entities.online_player import OnlinePlayer

# 嘗試引入 Minimap
try:
    from src.interface.components.minimap import Minimap
except ImportError:
    class Minimap:
        def __init__(self, *args): pass
        def draw(self, *args): pass

from src.utils.pathfinder import Pathfinder
from src.overlay.overlay_navigate import Overlay_navigate

class GameScene(Scene):
    game_manager: GameManager
    online_manager: OnlineManager | None
    
    # UI Components
    setting_button: Button
    bag_button: Button
    navigate_button: Button
    overlay_navigate: Overlay_navigate
    
    transition: BattleTransition | None = None
    minimap: Minimap

    def __init__(self):
        super().__init__()
        
        # --- [核心修復] ---
        # 檢查 scene_manager 是否已經持有 game_manager
        if hasattr(scene_manager, 'game_manager') and scene_manager.game_manager is not None:
            # 如果有，就直接用現有的 (保留記憶體中的變更，如剛買的道具)
            self.game_manager = scene_manager.game_manager
            print("Loaded GameManager from memory (Synced).")
        else:
            # 如果沒有 (第一次啟動)，才從 JSON 讀取
            manager = GameManager.load("saves/game0.json")
            if manager is None:
                Logger.error("Failed to load game manager")
                exit(1)
            self.game_manager = manager
            scene_manager.game_manager = self.game_manager
            print("Loaded GameManager from JSON (Fresh start).")
        # ------------------

        # Online Manager
        if GameSettings.IS_ONLINE:
            self.online_manager = OnlineManager()
        else:
            self.online_manager = None
        self.online_players = {}
        self.overlay_ta = Overlay_TA(
            self, 
            callback_pass=self._on_ta_pass, 
            callback_fail=self._on_ta_fail
        )
        self.ta_event_active = False
        
        # UI Buttons
        px, py = GameSettings.SCREEN_WIDTH * 11 // 12, GameSettings.SCREEN_HEIGHT // 25
        self.setting_button = Button("UI/button_setting.png", "UI/button_setting_hover.png", px, py, 50, 50, self.toggle_setting)
        self.bag_button = Button("UI/button_backpack.png", "UI/button_backpack_hover.png", px - 60, py, 50, 50, self.toggle_bag)
        self.navigate_button = Button("UI/navigation.png", "UI/navigation_hover.png", px - 120, py, 50, 50, self.toggle_navigate)

        # Overlays
        self.overlay_setting = Overlay_setting(self.toggle_setting, self)
        self.overlay_bag = Overlay_bag(self.toggle_bag, self)
        self.overlay_shop = Overlay_shop(self.toggle_shop, self)
        self.overlay_navigate = Overlay_navigate(self.start_navigation, self)

        # Flags
        self.setting_is_open = False
        self.bag_is_open = False
        self.shop_is_open = False
        
        # Pathfinding
        self.current_path = [] 
        self.pathfinder = None

        # Chat
        if self.online_manager:
            from src.interface.components.chat_overlay import ChatOverlay
            self.chat_overlay = ChatOverlay(self.online_manager.send_chat, self.online_manager.get_recent_chat)
        else:
            self.chat_overlay = None

        # Minimap
        self.minimap = Minimap(self.game_manager.current_map, 15, 15, 220, 160)

        # --- [新增] 對話框系統 ---
        # 載入與 WildScene 相同的對話框背景
        try:
            self.dialogue_bg = pg.image.load("assets/images/UI/raw/UI_Flat_FrameMarker01a.png")
            self.dialogue_bg = pg.transform.scale(self.dialogue_bg, (GameSettings.SCREEN_WIDTH, 200))
        except Exception:
            self.dialogue_bg = pg.Surface((GameSettings.SCREEN_WIDTH, 200))
            self.dialogue_bg.fill((50, 50, 50)) # 備用灰色背景

        try:
            self.font = pg.font.Font("assets/fonts/Minecraft.ttf", 30)
        except Exception:
            self.font = pg.font.SysFont("Arial", 30)

        self.dialogue_text = None  # 當前顯示的文字，None 代表沒對話
        self.dialogue_callback = None # 對話結束後要執行的函式

    def _on_ta_pass(self, trigger_ref):
        self.ta_event_active = False
        
        # 1. 移除地圖上的判定框
        self.game_manager.current_map.disable_trigger(trigger_ref)
        
        # 2. 給錢 100,000
        coins_found = False
        for item in self.game_manager.bag._items_data:
            if item["name"] == "Coins":
                item["count"] += 100000
                coins_found = True
                break
        if not coins_found:
            self.game_manager.bag._items_data.append(
                {"name": "Coins", "sprite_path": "ingame_ui/coin.png", "price": 1, "count": 100000}
            )
            
        self.show_dialogue("TA: 'Fine, you passed.' (Received $100,000)")

    # [Callback] 答錯/作弊：傳送出去
    def _on_ta_fail(self):
        self.ta_event_active = False
        # 設定傳送點 (例如教室門口或垃圾場)
        # 這裡假設傳送到地圖座標 (5, 5)
        target_x = 2 * GameSettings.TILE_SIZE
        target_y = 18 * GameSettings.TILE_SIZE
        self.game_manager.player.position=Position(target_x, target_y)
        self.game_manager.player.animation.update_pos(self.game_manager.player.position)
        self.show_dialogue("You were kicked out of the classroom!")
    # --- Dialogue System ---
    def show_dialogue(self, text, callback=None):
        """顯示對話框，暫停其他操作"""
        self.dialogue_text = text
        self.dialogue_callback = callback

    def close_dialogue(self):
        """關閉對話框並執行回調"""
        callback = self.dialogue_callback
        self.dialogue_text = None
        self.dialogue_callback = None
        
        # 如果有指定下一步動作，就執行它
        if callback:
            callback()

    # --- Toggle Functions ---
    def toggle_shop(self): self.shop_is_open ^= 1
    def toggle_setting(self): self.setting_is_open ^= 1
    def toggle_bag(self): self.bag_is_open ^= 1
    def toggle_navigate(self): self.overlay_navigate.toggle()

    # --- Navigation ---
    def start_navigation(self, target_pos):
        if not self.game_manager.player: return
        if self.pathfinder is None or self.pathfinder.map != self.game_manager.current_map:
            self.pathfinder = Pathfinder(self.game_manager.current_map)
        self.current_path = self.pathfinder.bfs(self.game_manager.player.position, target_pos)

    # --- Battle ---
    def start_battle(self):
        current = pg.display.get_surface()
        sound_manager.play_bgm("RBY 107 Battle! (Trainer).ogg")
        self.transition = BattleTransition(current, lambda: scene_manager.change_scene("battle"))

    def check_bush(self):
        if input_manager.key_released(pg.K_SPACE):
            bush_id = self.game_manager.check_bush(self.game_manager.player.animation.rect)
            if bush_id != -1:
                current = pg.display.get_surface()
                sound_manager.play_bgm("RBY 107 Battle! (Trainer).ogg")
                self.transition = BattleTransition(current, lambda: scene_manager.change_scene("wild_pokemon"))

    # --- Interaction ---
    def check_interaction(self):
        player = self.game_manager.player
        if not player: return

        # 計算檢查區域
        offset = 10 
        check_rect = pg.Rect(0, 0, 32, 32)
        if player.direction == Direction.UP: check_rect.topleft = (player.position.x, player.position.y - offset)
        elif player.direction == Direction.DOWN: check_rect.topleft = (player.position.x, player.position.y + 48)
        elif player.direction == Direction.LEFT: check_rect.topleft = (player.position.x - offset, player.position.y)
        elif player.direction == Direction.RIGHT: check_rect.topleft = (player.position.x + 32, player.position.y)
        
        # 檢查卡比獸
        current_map = self.game_manager.current_map
        if hasattr(current_map, 'snorlax') and current_map.snorlax and current_map.snorlax.activate == 1:
            if check_rect.colliderect(current_map.snorlax.rect.inflate(20, 20)):
                self.interact_with_snorlax()
                return 

    def interact_with_snorlax(self):
        # 檢查背包是否有笛子
        has_flute = False
        for item in self.game_manager.bag._items_data:
            if item.get("name") == "Flute": 
                has_flute = True
                break
        
        if not has_flute:
            # [修改] 使用 show_dialogue 代替 print
            self.show_dialogue("A Snorlax blocks the way... It's sleeping deeply.")
            return

        # [修改] 使用 show_dialogue，並在回調中觸發戰鬥
        self.show_dialogue("Used Poke Flute! Snorlax woke up and attacked!", self._trigger_snorlax_battle)

    def _trigger_snorlax_battle(self):
        """對話結束後真正觸發戰鬥"""
        current = pg.display.get_surface()
        sound_manager.play_bgm("RBY 107 Battle! (Trainer).ogg")
        
        self.game_manager.next_battle_config = {
            "fixed_monster_id": 17,
            "on_battle_end": self.on_snorlax_defeated
        }
        
        self.transition = BattleTransition(
            current, 
            lambda: scene_manager.change_scene("wild_pokemon")
        )

    def on_snorlax_defeated(self, result):
        if result == 'win' or result == 'caught' or result == True:
            # 戰鬥勝利後的對話
            # 因為這裡是在 BattleScene 切回來後呼叫，我們可以直接修改資料
            # 也可以選擇在這裡再顯示一次對話 "Snorlax returned to the mountains."
            if hasattr(self.game_manager.current_map, 'snorlax') and self.game_manager.current_map.snorlax:
                self.game_manager.current_map.snorlax.activate = 0
            
            # 選用：顯示勝利訊息
            self.show_dialogue("Snorlax calmed down and left.")
        else:
            self.show_dialogue("Snorlax went back to sleep.")

    # --- Scene Lifecycle ---
    def enter(self) -> None:
        sound_manager.play_bgm("RBY 103 Pallet Town.ogg")
        self.transition = None
        if self.online_manager: self.online_manager.enter()
    def exit(self) -> None: pass

    def dir2str(self, dir: Direction):
        return {Direction.LEFT: 'left', Direction.RIGHT: 'right', Direction.UP: 'up', Direction.DOWN: 'down'}[dir]

    def update(self, dt: float):
        # 1. 對話框模式 (暫停其他邏輯)
        if self.dialogue_text:
            if input_manager.key_pressed(pg.K_SPACE) or input_manager.key_pressed(pg.K_RETURN):
                self.close_dialogue()
            return # [重要] 對話時不執行移動、戰鬥等更新

        # 2. 聊天室
        if self.chat_overlay:
            if input_manager.key_pressed(pg.K_RETURN):
                if not self.chat_overlay.is_open: self.chat_overlay.open()
            self.chat_overlay.update(dt)
            if self.chat_overlay.is_open: return

        if self.transition: self.transition.update(dt); return 
        if self.ta_event_active:
            self.overlay_ta.update(dt)
            return
        # 3. UI 狀態
        if self.setting_is_open: self.overlay_setting.update(dt); 
        elif self.bag_is_open: self.overlay_bag.update(dt); 
        elif self.shop_is_open: self.overlay_shop.update(dt); 
        elif self.overlay_navigate.is_open: self.overlay_navigate.update(dt); 
        
        if not (self.setting_is_open or self.bag_is_open or self.shop_is_open or self.overlay_navigate.is_open):
            
            # 1. 檢查 TA Quiz (原本的邏輯)
            trigger = self.game_manager.current_map.check_quiz_trigger(self.game_manager.player.animation.rect)
            if trigger:
                self.ta_event_active = True
                self.overlay_ta.start_event(trigger)

            # 2. [新增] 檢查 Boss 觸發
            if self.game_manager.current_map.check_boss_trigger(self.game_manager.player.animation.rect):
                print("BOSS ENCOUNTERED!")
                # 切換到 boss 場景
                scene_manager.change_scene("boss")
                return
            

        if input_manager.key_down(pg.K_ESCAPE):
            if self.setting_is_open: self.toggle_setting()
            elif self.bag_is_open: self.toggle_bag()
            elif self.shop_is_open: self.toggle_shop()
            elif self.overlay_navigate.is_open: self.toggle_navigate()
            
        # 4. 正常遊戲邏輯
        if not (self.setting_is_open or self.bag_is_open or self.shop_is_open or self.overlay_navigate.is_open):
            self.game_manager.try_switch_map()
            
            if hasattr(self.minimap, 'map_instance') and self.minimap.map_instance != self.game_manager.current_map:
                self.minimap = Minimap(self.game_manager.current_map, 15, 15, 220, 160)
                self.pathfinder = None; self.current_path = []

            self.setting_button.update(dt); self.bag_button.update(dt); self.navigate_button.update(dt)
            
            if input_manager.key_pressed(pg.K_SPACE): self.check_interaction()

            if self.game_manager.player:
                self.game_manager.player.update(dt)
                if self.current_path:
                    target = self.current_path[0]
                    target_rect = pg.Rect(0, 0, 64, 64); target_rect.center = target
                    player_rect = getattr(self.game_manager.player.animation, 'rect', pg.Rect(0,0,32,32))
                    if player_rect.colliderect(target_rect.inflate(10, 10)): self.current_path.pop(0)

            for enemy in self.game_manager.current_enemy_trainers:
                if enemy.update(dt):
                    if enemy.classification == EnemyTrainerClassification.NPC: self.toggle_shop()
                    elif enemy.classification == EnemyTrainerClassification.STATIONARY: self.start_battle()
            
            self.check_bush()
            self.game_manager.bag.update(dt)
            
            if self.game_manager.player and self.online_manager:
                self.online_manager.update(self.game_manager.player.position.x, self.game_manager.player.position.y, self.game_manager.current_map.path_name, self.dir2str(self.game_manager.player.direction), True)
                others_data = self.online_manager.get_list_players()
                current_server_ids = set()

                for p_data in others_data:
                    pid = p_data['id']
                    current_server_ids.add(pid)

                    # 判斷是否在同一張地圖，如果在不同地圖就不顯示
                    if p_data.get('map') != self.game_manager.current_map.path_name:
                        if pid in self.online_players:
                            del self.online_players[pid]
                        continue

                    # 如果是新玩家，建立 OnlinePlayer 物件
                    if pid not in self.online_players:
                        new_player = OnlinePlayer(p_data['x'], p_data['y'], self.game_manager)
                        self.online_players[pid] = new_player

                    # 更新該玩家的位置與動畫
                    self.online_players[pid].update_from_server(
                        p_data['x'],
                        p_data['y'],
                        p_data.get('dir', 'down'),
                        p_data.get('moving', False),
                        dt
                    )
                    # 更新氣泡文字計時器
                    self.online_players[pid].update(dt)

                # 3. [新增] 移除已經離線或不在列表中的玩家
                # (這能解決玩家斷線後殘影還留著的問題)
                for pid in list(self.online_players.keys()):
                    if pid not in current_server_ids:
                        del self.online_players[pid]
    def draw(self, screen: pg.Surface):      
        if self.transition: self.transition.draw(screen); return  
        
        camera = self.game_manager.player.camera if self.game_manager.player else PositionCamera(0,0)
        
        # Draw World
        self.game_manager.current_map.draw(screen, camera)
        
        if self.current_path:
            pts = [camera.transform_position(self.game_manager.player.position)] + [camera.transform_position(Position(x,y)) for x,y in self.current_path]
            if len(pts) >= 2:
                pg.draw.lines(screen, (0, 80, 150), False, pts, 6)
                pg.draw.lines(screen, (0, 220, 255), False, pts, 3)
                pg.draw.circle(screen, (255, 50, 50), pts[-1], 5)

        if self.game_manager.player: self.game_manager.player.draw(screen, camera)
        for enemy in self.game_manager.current_enemy_trainers: enemy.draw(screen, camera)
        for _, op in self.online_players.items(): op.draw(screen, camera)
        if self.game_manager.player: self.minimap.draw(screen, self.game_manager.player, camera)

        
        # Draw UI
        self.setting_button.draw(screen); self.bag_button.draw(screen); self.navigate_button.draw(screen)
        
        if self.bag_is_open: self.overlay_bag.draw(screen) 
        elif self.setting_is_open: self.overlay_setting.draw(screen)
        elif self.shop_is_open: self.overlay_shop.draw(screen)
        elif self.overlay_navigate.is_open: self.overlay_navigate.draw(screen)
        if self.chat_overlay: self.chat_overlay.draw(screen)

        if self.ta_event_active:
            self.overlay_ta.draw(screen)

        # [新增] 繪製對話框 (最上層)
        if self.dialogue_text:
            # 畫背景
            screen.blit(self.dialogue_bg, (0, GameSettings.SCREEN_HEIGHT - 200))
            # 畫文字
            text_surf = self.font.render(self.dialogue_text, True, (0, 0, 0))
            screen.blit(text_surf, (40, GameSettings.SCREEN_HEIGHT - 160))
            # 畫提示
            hint_surf = self.font.render("▼", True, (200, 0, 0))
            screen.blit(hint_surf, (GameSettings.SCREEN_WIDTH - 60, GameSettings.SCREEN_HEIGHT - 50))