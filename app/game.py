# ==================================================================
# game.py — работа с окном игры STALCRAFT (фокус, клики, клавиши)
# ==================================================================
import ctypes
import time
import win32api
import win32con


# ==================================================================
# Game
# ==================================================================
class Game:
    """Управление игровым окном: фокус, эмуляция ввода."""

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self):
        self._hwnd = None

    # ------------------------------------------------------------------
    # Поиск и фокус окна
    # ------------------------------------------------------------------
    def find_window(self) -> bool:
        """Найти окно STALCRAFT и запомнить его дескриптор."""
        self._hwnd = ctypes.windll.user32.FindWindowW(None, "STALCRAFT")
        return self._hwnd != 0

    def focus(self) -> bool:
        """Вывести окно игры на передний план, при необходимости восстановить."""
        if not self._hwnd and not self.find_window():
            return False

        if ctypes.windll.user32.IsIconic(self._hwnd):
            ctypes.windll.user32.ShowWindow(self._hwnd, 9)  # SW_RESTORE

        ctypes.windll.user32.SetForegroundWindow(self._hwnd)
        time.sleep(0.1)
        return True

    # ------------------------------------------------------------------
    # Мышь
    # ------------------------------------------------------------------
    def click(self, x, y, template_width=None, click_pos='center'):
        """
        Клик левой кнопкой по координатам.
        click_pos: 'center', 'left', 'right' (коррекция относительно template_width).
        """
        if template_width and click_pos != 'center':
            if click_pos == 'left':
                x = x - template_width // 2
            elif click_pos == 'right':
                x = x + template_width // 2

        win32api.SetCursorPos((x, y))
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.05)

    def shift_click(self, x, y):
        """Shift + ЛКМ (перенос предмета)."""
        win32api.keybd_event(win32con.VK_SHIFT, 0, 0, 0)
        time.sleep(0.05)

        win32api.SetCursorPos((x, y))
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.05)

        win32api.keybd_event(win32con.VK_SHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.05)

    # ------------------------------------------------------------------
    # Клавиатура
    # ------------------------------------------------------------------
    def press_key(self, key: str):
        """Нажать и отпустить клавишу по символу."""
        vk = ord(key.upper())
        win32api.keybd_event(vk, 0, 0, 0)
        time.sleep(0.05)
        win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.05)

    def ctrl_a_and_type(self, text: str):
        """Выделить всё (Ctrl+A) и ввести текст посимвольно."""
        # Ctrl+A
        win32api.keybd_event(win32con.VK_CONTROL, 0, 0, 0)
        time.sleep(0.05)
        win32api.keybd_event(ord('A'), 0, 0, 0)
        time.sleep(0.05)
        win32api.keybd_event(ord('A'), 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.05)
        win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.1)

        # Посимвольный ввод
        for ch in text:
            vk = ord(ch.upper())
            if ch.isupper() or ch in '!@#$%^&*()_+{}|:"<>?':
                win32api.keybd_event(win32con.VK_SHIFT, 0, 0, 0)
            win32api.keybd_event(vk, 0, 0, 0)
            time.sleep(0.02)
            win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)
            time.sleep(0.02)
            if ch.isupper() or ch in '!@#$%^&*()_+{}|:"<>?':
                win32api.keybd_event(win32con.VK_SHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)

        # Гарантированно отпускаем модификаторы
        win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)
        win32api.keybd_event(win32con.VK_SHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)