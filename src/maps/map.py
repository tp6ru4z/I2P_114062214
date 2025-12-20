import pygame as pg
import pytmx

from src.utils import load_tmx, Position, GameSettings, PositionCamera, Teleport

class SnorlaxEntity:
    def __init__(self, data: dict):
        self.x = data["x"] * GameSettings.TILE_SIZE
        self.y = data["y"] * GameSettings.TILE_SIZE
        # 讀取 activate，預設為 1 (顯示)
        self.activate = data.get("activate", 1) 
        self.image = pg.image.load(f"assets/images/character/{data['sprite_path']}")
        self.image = pg.transform.scale(self.image, (GameSettings.TILE_SIZE, GameSettings.TILE_SIZE))
        self.rect = pg.Rect(self.x, self.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)

    def draw(self, screen, camera):
        # 只有 activate 為 1 時才繪製
        if self.activate == 1:
            screen.blit(self.image, camera.transform_rect(self.rect))

class Map:
    # Map Properties
    path_name: str
    tmxdata: pytmx.TiledMap
    # Position Argument
    spawn: Position
    teleporters: list[Teleport]
    # Rendering Properties
    _surface: pg.Surface
    _collision_map: list[pg.Rect]
    _boss_triggers: list[pg.Rect]
    # [新增] 用來存卡比獸物件
    snorlax: SnorlaxEntity | None = None 

    def __init__(self, path: str, tp: list[Teleport], spawn: Position, snorlax_data: dict = None):
        self.path_name = path
        self.tmxdata = load_tmx(path)
        self.spawn = spawn
        self.teleporters = tp

        pixel_w = self.tmxdata.width * GameSettings.TILE_SIZE
        pixel_h = self.tmxdata.height * GameSettings.TILE_SIZE
        
        # Prebake the map
        self._surface = pg.Surface((pixel_w, pixel_h), pg.SRCALPHA)
        self._render_all_layers(self._surface)
        
        # Prebake the collision map
        self._collision_map = self._create_collision_map()
        self._bush_pokemon_map = self._create_pokemon_bush_map()
        
        self._quiz_triggers = self._create_quiz_triggers()
        self._boss_triggers = self._create_boss_triggers()
        # [新增] 初始化卡比獸
        if snorlax_data:
            self.snorlax = SnorlaxEntity(snorlax_data)
        else:
            self.snorlax = None

    def update(self, dt: float):
        return

    def draw(self, screen: pg.Surface, camera: PositionCamera):
        screen.blit(self._surface, camera.transform_position(Position(0, 0)))
        
        # [新增] 如果卡比獸存在且 activate=1，SnorlaxEntity.draw 會負責判斷並繪製
        if self.snorlax:
            self.snorlax.draw(screen, camera)

        # Draw the hitboxes collision map
        if GameSettings.DRAW_HITBOXES:
            for rect in self._collision_map:
                pg.draw.rect(screen, (255, 0, 0), camera.transform_rect(rect), 1)
            # 也可以畫出卡比獸的碰撞框方便除錯
            if self.snorlax and self.snorlax.activate == 1:
                 pg.draw.rect(screen, (0, 0, 255), camera.transform_rect(self.snorlax.rect), 1)

    def _create_boss_triggers(self) -> list[pg.Rect]:
        triggers = []
        for group in self.tmxdata.objectgroups:
            if "boss" in group.name.lower(): # 只要圖層名字有 boss 就抓
                for obj in group:
                    # 座標轉換 (依照你的 Tiled 設定調整)
                    scale_x = GameSettings.TILE_SIZE / self.tmxdata.tilewidth
                    scale_y = GameSettings.TILE_SIZE / self.tmxdata.tileheight
                    
                    rect = pg.Rect(obj.x * scale_x, obj.y * scale_y, 
                                   obj.width * scale_x, obj.height * scale_y)
                    triggers.append(rect)
        return triggers

    def check_boss_trigger(self, player_rect: pg.Rect) -> bool:
        for rect in self._boss_triggers:
            if player_rect.colliderect(rect):
                return True
        return False

    def _create_quiz_triggers(self) -> list[dict]:
        triggers = []
        # 遍歷 Tiled 的所有 Object Group
        for group in self.tmxdata.objectgroups:
            if "quiz" in group.name.lower(): # 在 Tiled 裡把圖層命名為 "Quiz"
                for obj in group:
                    # 讀取矩形位置與大小
                    rect = pg.Rect(obj.x * GameSettings.TILE_SIZE / self.tmxdata.tilewidth, 
                                   obj.y * GameSettings.TILE_SIZE / self.tmxdata.tileheight, 
                                   obj.width * GameSettings.TILE_SIZE / self.tmxdata.tilewidth, 
                                   obj.height * GameSettings.TILE_SIZE / self.tmxdata.tileheight)
                    
                    # 讀取自定義屬性 qid (如果沒設就預設 1)
                    qid = obj.properties.get("qid", 1)
                    
                    triggers.append({
                        "rect": rect,
                        "qid": qid,
                        "active": True # 標記是否還存在 (答對後會變成 False)
                    })
        return triggers

    def check_quiz_trigger(self, player_rect: pg.Rect) -> dict | None:
        for trigger in self._quiz_triggers:
            if trigger["active"] and player_rect.colliderect(trigger["rect"]):
                return trigger
        return None

    def disable_trigger(self, trigger_ref):
        target_qid = trigger_ref.get('qid')
        
        # 遍歷整個清單，把所有 ID 一樣的都關掉
        for trigger in self._quiz_triggers:
            if trigger.get('qid') == target_qid:
                trigger["active"] = False

    def check_bush(self, rect: pg.Rect) -> bool:
        return any(rect.colliderect(r) for r in self._bush_pokemon_map)

    def check_collision(self, rect: pg.Rect) -> bool:
        '''
        Return True if collide if rect param collide with self._collision_map
        '''
        # [新增] 卡比獸碰撞檢查
        # 必須存在 且 activate == 1 才算障礙物
        if self.snorlax and self.snorlax.activate == 1 and rect.colliderect(self.snorlax.rect):
            return True

        return any(rect.colliderect(r) for r in self._collision_map)

    @staticmethod
    def snap(value: float):
        return round(value / GameSettings.TILE_SIZE) * GameSettings.TILE_SIZE

    def check_teleport(self, pos: Position) -> Teleport | None:
        for tele in self.teleporters:
            if self.snap(tele.pos.x) == self.snap(pos.x) and self.snap(tele.pos.y) == self.snap(pos.y):
                return tele 
        return None

    def _render_all_layers(self, target: pg.Surface) -> None:
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                self._render_tile_layer(target, layer)
 
    def _render_tile_layer(self, target: pg.Surface, layer: pytmx.TiledTileLayer) -> None:
        for x, y, gid in layer:
            if gid == 0:
                continue
            image = self.tmxdata.get_tile_image_by_gid(gid)
            if image is None:
                continue

            image = pg.transform.scale(image, (GameSettings.TILE_SIZE, GameSettings.TILE_SIZE))
            target.blit(image, (x * GameSettings.TILE_SIZE, y * GameSettings.TILE_SIZE))

    def _create_pokemon_bush_map(self) -> list[pg.Rect]:
        rects = []
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and ('pokemonbush' in layer.name.lower()):
                for x, y, gid in layer:
                    if gid == 81:
                        rects.append(pg.Rect(x * GameSettings.TILE_SIZE, y * GameSettings.TILE_SIZE, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE))
        return rects

    def _create_collision_map(self) -> list[pg.Rect]:
        rects = []
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and ("collision" in layer.name.lower() or "house" in layer.name.lower()):
                for x, y, gid in layer:
                    if gid != 0:
                        rects.append(pg.Rect(x * GameSettings.TILE_SIZE - 0.01, y * GameSettings.TILE_SIZE - 0.01, GameSettings.TILE_SIZE - 0.01, GameSettings.TILE_SIZE - 0.01))
        return rects

    @classmethod
    def from_dict(cls, data: dict) -> "Map":
        tp = [Teleport.from_dict(t) for t in data["teleport"]]
        pos = Position(data["player"]["x"] * GameSettings.TILE_SIZE, data["player"]["y"] * GameSettings.TILE_SIZE)
        
        # [新增] 讀取 snorlax 資料
        snorlax_data = data.get("snorlax")
        
        return cls(data["path"], tp, pos, snorlax_data)

    def to_dict(self):
        data = {
            "path": self.path_name,
            "teleport": [t.to_dict() for t in self.teleporters],
            "player": {
                "x": self.spawn.x // GameSettings.TILE_SIZE,
                "y": self.spawn.y // GameSettings.TILE_SIZE,
            }
        }
        
        # [修改] 即使被打敗了 (activate=0)，也要存檔，這樣才能記錄它的狀態
        if self.snorlax:
            data["snorlax"] = {
                "x": self.snorlax.x / GameSettings.TILE_SIZE,
                "y": self.snorlax.y / GameSettings.TILE_SIZE,
                "sprite_path": self.snorlax.sprite_path,
                "activate": self.snorlax.activate # [關鍵] 儲存當前的 activate 狀態
            }
            
        return data