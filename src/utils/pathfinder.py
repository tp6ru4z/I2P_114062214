import pygame as pg
from collections import deque
from src.utils import GameSettings

class Pathfinder:
    def __init__(self, map_instance):
        self.map = map_instance
        self.tile_size = GameSettings.TILE_SIZE
        self.width = map_instance.tmxdata.width
        self.height = map_instance.tmxdata.height
        
        # 建立碰撞網格緩存 (set of tuples for O(1) lookup)
        # 我們把所有碰撞矩形的中心點所在的格子座標存起來
        self.walls = set()
        for rect in map_instance._collision_map:
            # 將像素座標轉換為網格座標
            gx = int(rect.centerx // self.tile_size)
            gy = int(rect.centery // self.tile_size)
            self.walls.add((gx, gy))

    def bfs(self, start_pos, end_pos):
        """
        計算從 start_pos 到 end_pos 的路徑
        :param start_pos: (pixel_x, pixel_y)
        :param end_pos: (pixel_x, pixel_y)
        :return: List of (pixel_x, pixel_y) representing the path
        """
        start_node = (int(start_pos.x // self.tile_size), int(start_pos.y // self.tile_size))
        end_node = (int(end_pos[0] // self.tile_size), int(end_pos[1] // self.tile_size))
        
        # 如果終點在牆壁內，嘗試找最近的可行走鄰居
        if end_node in self.walls:
            return []

        queue = deque([start_node])
        visited = {start_node: None} # 記錄路徑來源: current -> parent
        
        found = False
        
        while queue:
            current = queue.popleft()
            if current == end_node:
                found = True
                break
            
            # 上下左右
            neighbors = [
                (current[0], current[1] - 1),
                (current[0], current[1] + 1),
                (current[0] - 1, current[1]),
                (current[0] + 1, current[1])
            ]
            
            for neighbor in neighbors:
                nx, ny = neighbor
                # 邊界檢查
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    # 碰撞與重複檢查
                    if neighbor not in visited and neighbor not in self.walls:
                        visited[neighbor] = current
                        queue.append(neighbor)
        
        if found:
            # 回溯路徑
            path = []
            curr = end_node
            while curr is not None:
                # 轉換回像素座標 (中心點)
                px = curr[0] * self.tile_size + self.tile_size // 2
                py = curr[1] * self.tile_size + self.tile_size // 2
                path.append((px, py))
                curr = visited[curr]
            return path[::-1] # 反轉列表，從起點到終點
        else:
            return []