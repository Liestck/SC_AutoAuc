# ==================================================================
# screen.py — захват скриншотов через dxcam с fallback на pyautogui
# ==================================================================
import time
import cv2
import numpy as np
import dxcam


# ==================================================================
# ScreenGrabber
# ==================================================================
class ScreenGrabber:
    """Управление захватом скриншотов (dxcam, при отказе — pyautogui)."""

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self):
        self._camera = None

    def _init_camera(self):
        """Однократная инициализация dxcam."""
        if self._camera is None:
            try:
                self._camera = dxcam.create(output_color="BGR")
                print("  [INFO] dxcam инициализирован (Windows Graphics Capture)")
            except Exception as e:
                print(f"  [WARN] dxcam недоступен, будет использован pyautogui: {e}")
                self._camera = False

    # ------------------------------------------------------------------
    # Захват кадра
    # ------------------------------------------------------------------
    def grab(self) -> np.ndarray:
        """
        Получить скриншот всего экрана в BGR.
        При неудаче dxcam делает до двух попыток, затем fallback на pyautogui.
        """
        self._init_camera()

        if self._camera and self._camera is not False:
            # Попытка 1
            frame = self._camera.grab()
            if frame is not None:
                return frame
            time.sleep(0.05)
            # Попытка 2
            frame = self._camera.grab()
            if frame is not None:
                return frame

        # Fallback
        import pyautogui
        screenshot = pyautogui.screenshot()
        return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)