# ==================================================================
# config.py — централизованные настройки и пути проекта
# ==================================================================
from pathlib import Path

# ---------- Базовые директории ----------
BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
ITEMS_DIR = ASSETS_DIR / "items"
GAME_UI_DIR = ASSETS_DIR / "game" / "auc"
FONTS_DIR = ASSETS_DIR / "app" / "fonts"
DEBUG_DIR = BASE_DIR / "debug"
LOG_DIR = Path("logs")                      # относительно рабочего каталога

# ---------- Файлы данных ----------
PRICES_FILE = BASE_DIR / "prices.json"
SETTINGS_FILE = BASE_DIR / "settings.json"

# ---------- Аукцион ----------
DEFAULT_MATCH_THRESHOLD = 0.8
DEFAULT_DEADLINE = 24                       # часов
DEADLINE_OPTIONS = [6, 12, 24, 48]          # допустимые сроки
MAX_AUCTION_ITEMS = 25                      # лимит предметов на аукционе

# ---------- Таймауты и задержки (секунды) ----------
UI_ELEMENT_TIMEOUT = 5.0                    # поиск UI элемента
CONFIRM_TIMEOUT = 10.0                      # ожидание подтверждения
POST_SEND_PAUSE = 0.5                       # после нажатия "отправить"
BETWEEN_ITEMS_DELAY = 6.0                   # между одинаковыми предметами
INTERACTION_DELAY = 0.3                     # после кликов/ввода
FOCUS_DELAY = 0.1                           # после фокусировки окна

# ---------- Имена файлов интерфейса (game_ui) ----------
UI_SET_PRICE = "set_price.png"
UI_DEADLINE_JOIN = "deadline_join.png"
UI_SEND = "send.png"
UI_LIMIT = "limit.png"
UI_CONFIRM = "confirm.png"
DEADLINE_TEMPLATE_PREFIX = "deadline_{}.png"

# ---------- Цветовая схема (для консоли и GUI) ----------
THEME_COLORS = {
    "dark": {
        "bg": "#1A1B1A",
        "bg_accent": "#4CAF50",
        "fg": "#E6FAE4",
        "fg_accent": "#4CAF50",
        "fg_silent": "#526152",
        "accent": "#e43b49",
        "console": {
            "module": "#2196F3",
            "ok": "#4CAF50",
            "warning": "#FFC107",
            "error": "#F44336",
            "info": "#00BCD4",
            "symbols": "#FFFFFF"
        }
    }
}

# ---------- Шрифты ----------
# Названия семейств после регистрации pyglet
FONT_BOLD = "Capture it"
FONT_MEDIUM = "GOST type B"
FONT_LIGHT = "GOST type A"

# Файлы шрифтов
FONT_FILES = [
    FONTS_DIR / "sc_bold.ttf",
    FONTS_DIR / "sc_medium.ttf",
    FONTS_DIR / "sc_light.ttf"
]