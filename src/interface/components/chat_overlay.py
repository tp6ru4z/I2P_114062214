from __future__ import annotations
import pygame as pg
from typing import Optional, Callable, List, Dict
from .component import UIComponent
from src.core.services import input_manager
from src.utils import Logger


class ChatOverlay(UIComponent):
    """Lightweight chat UI similar to Minecraft: toggle with a key, type, press Enter to send."""
    is_open: bool
    _input_text: str
    _cursor_timer: float
    _cursor_visible: bool
    _just_opened: bool
    _send_callback: Callable[[str], bool] | None    #  NOTE: This is a callable function, you need to give it a function that sends the message
    _get_messages: Callable[[int], list[dict]] | None # NOTE: This is a callable function, you need to give it a function that gets the messages
    _font_msg: pg.font.Font
    _font_input: pg.font.Font

    def __init__(
        self,
        send_callback: Callable[[str], bool] | None = None,
        get_messages: Callable[[int], list[dict]] | None = None,
        *,
        font_path: str = "assets/fonts/Minecraft.ttf"
    ) -> None:
        self.is_open = False
        self._input_text = ""
        self._cursor_timer = 0.0
        self._cursor_visible = True
        self._just_opened = False
        self._send_callback = send_callback
        self._get_messages = get_messages

        """
        # TODO
        # try:
        #     self._font_msg = pg.font.Font(..., ...)
        #     self._font_input = pg.font.Font(..., ...)
        # except Exception:
        #     self._font_msg = pg.font.SysFont(..., ...)
        #     self._font_input = pg.font.SysFont(..., ...)
        """
        try:
            self._font_msg=pg.font.Font(font_path,20)
            self._font_input=pg.font.Font(font_path,20)
        except Exception:
            self._font_msg=pg.font.SysFont("arial",20)
            self._font_input=pg.font.SysFont("arial",20)


    def open(self) -> None:
        if not self.is_open:
            self.is_open = True
            self._cursor_timer = 0.0
            self._cursor_visible = True
            self._just_opened = True

    def close(self) -> None:
        self.is_open = False

    def _handle_typing(self) -> None:
        """
        # TODO TEXT INPUT HANDLING
        
        The goal of this section is simple:
        # Turn keyboard keys into characters that appear inside the chat box.

        ex: 
        # Letters
        shift = input_manager.key_down(pg.K_LSHIFT) or input_manager.key_down(pg.K_RSHIFT)
        for k in range(pg.K_a, pg.K_z + 1):
            if input_manager.key_pressed(k):
                ch = chr(ord('a') + (k - pg.K_a))
                self._input_text += (ch.upper() if shift else ch)

        # TODO
        # Enter to send. You can use the below code, just fill in the blanks.
        if input_manager.key_pressed(...) or input_manager.key_pressed(...):
            txt = self._input_text.strip()
            if txt and self._____:
                ok = False
                try:
                    ok = self.______(...) <- over here we need to send chat message, what function should we call?
                except Exception:
                    ok = False
                if ok:
                    self._input_text = ""
        """
        if input_manager.key_pressed(pg.K_BACKSPACE):
            self._input_text = self._input_text[:-1]    
        if input_manager.key_pressed(pg.K_SPACE):
            self._input_text+=" "
        shift=input_manager.key_down(pg.K_LSHIFT) or input_manager.key_down(pg.K_RSHIFT)
        for k in range(pg.K_a,pg.K_z+1):
            if input_manager.key_pressed(k):
                ch=chr(k)
                self._input_text+=(ch.upper() if shift else ch)
        for k in range(pg.K_0,pg.K_9+1):
            if input_manager.key_pressed(k):
                self._input_text+=str(k-pg.K_0)
        if input_manager.key_pressed(pg.K_RETURN) or input_manager.key_pressed(pg.K_KP_ENTER):
            txt=self._input_text.strip()
            if txt and self._send_callback:
                ok=False
                try:
                    ok=self._send_callback(txt)
                except Exception as e:
                    Logger.error(f"ChatOverlay send error:{e}")
                    ok=False
                if ok:
                    self._input_text=""
                    self.close()

    def update(self, dt: float) -> None:
        if not self.is_open:
            return
        """
        # TODO
        # Close on Escape
        # if input_manager.key_pressed(...):
        #     self.close()
        #     return
        """
        if input_manager.key_pressed(pg.K_ESCAPE):
            self.close()
            return 
        # Typing
        if self._just_opened:
            self._just_opened = False
        else:
            self._handle_typing()
        # Cursor blink
        self._cursor_timer += dt
        if self._cursor_timer >= 0.5:
            self._cursor_timer = 0.0
            self._cursor_visible = not self._cursor_visible

    def draw(self, screen: pg.Surface) -> None:
        sw, sh = screen.get_size()
        
        # 1. 設定版面參數
        x = 20
        # 設定訊息顯示的 "底部基準線" (在輸入框上方一點點)
        chat_bottom_y = sh - 50 
        
        # 獲取訊息
        msgs = self._get_messages(10) if self._get_messages else []
        
        # [關鍵修正]：我們要把訊息 "反轉" (Reverse)，讓最新的排在第一個
        # 這樣我們就可以從底部開始往上畫
        reversed_msgs = list(reversed(msgs)) 

        # 2. 繪製訊息背景 (動態高度)
        if reversed_msgs:
            # 估算背景高度：行數 * (字體高 + 間距)
            # 這裡假設一行約 25px
            total_h = len(reversed_msgs) * 25 + 10 
            
            # 背景框的位置
            bg_rect = pg.Rect(x - 5, chat_bottom_y - total_h, 450, total_h)
            
            # 畫半透明黑底
            bg_surf = pg.Surface(bg_rect.size, pg.SRCALPHA)
            bg_surf.fill((0, 0, 0, 90 if self.is_open else 60))
            screen.blit(bg_surf, bg_rect.topleft)

            # 3. 開始從下往上畫文字
            current_y = chat_bottom_y
            
            for m in reversed_msgs:
                sender = str(m.get("from", ""))
                text = str(m.get("text", ""))
                
                # 渲染文字
                # 為了區分自己和別人，可以加個顏色判斷 (選做)
                color = (255, 255, 100) if sender == "You" else (255, 255, 255)
                surf = self._font_msg.render(f"{sender}: {text}", True, color)
                
                # [關鍵修正] 座標 "減" 去高度 (往上移動)
                current_y -= (surf.get_height() + 4)
                
                # 畫出文字
                screen.blit(surf, (x, current_y))

        # 4. 如果聊天室沒開，就不畫輸入框，直接結束
        if not self.is_open:
            return

        # --- 以下是輸入框繪製 (保持原本邏輯，微調位置) ---
        box_h = 32
        box_w = 450
        box_y = sh - box_h - 10 # 固定在螢幕底部
        
        # 輸入框背景
        bg2 = pg.Surface((box_w, box_h), pg.SRCALPHA)
        bg2.fill((0, 0, 0, 180)) # 深一點的黑底
        screen.blit(bg2, (x, box_y))
        
        # 輸入框邊框
        pg.draw.rect(screen, (150, 150, 150), (x, box_y, box_w, box_h), 1)

        # 顯示目前輸入的文字
        text_surf = self._font_input.render(self._input_text, True, (255, 255, 255))
        screen.blit(text_surf, (x + 8, box_y + 6))
        
        # 閃爍游標
        if self._cursor_visible:
            cx = x + 8 + text_surf.get_width() + 2
            cy = box_y + 6
            pg.draw.rect(screen, (255, 255, 255), pg.Rect(cx, cy, 2, box_h - 12))