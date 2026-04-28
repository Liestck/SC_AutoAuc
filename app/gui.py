# ==================================================================
# gui.py — графический интерфейс (MainWindow)
# ==================================================================
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from PIL import Image, ImageTk
from pathlib import Path
import json
import pyglet

from .core import Put, AuctionLimitError, GameNotFoundError, ItemsNotFoundError
from .game import Game
from .screen import ScreenGrabber
from .logger import Logger
from .config import (
    THEME_COLORS,
    FONT_FILES,
    FONT_BOLD,
    FONT_MEDIUM,
    FONT_LIGHT,
    SETTINGS_FILE,
    DEFAULT_DEADLINE,
    LOG_DIR,
    ASSETS_DIR,
    DEADLINE_OPTIONS,
)


# ==================================================================
# MainWindow
# ==================================================================
class MainWindow:
    """Основное окно приложения. Визуально полностью оригинален."""

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("SC AutoAuc @rasvet")
        self.root.geometry("600x270")
        self.root.resizable(False, False)
        self.root.iconbitmap(str(ASSETS_DIR / "app" / "favicon.ico"))
        self.root.configure(bg=THEME_COLORS["dark"]["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        # Шрифты
        pyglet.options['win32_gdi_font'] = True
        for font_file in FONT_FILES:
            pyglet.font.add_file(str(font_file))

        # Конфиг
        self._config = self._load_config()

        # Логгер
        self.logger = Logger(log_dir=str(LOG_DIR))

        # Сервисы (модель)
        self.grabber = ScreenGrabber()
        self.game = Game()
        self.finder = None
        self.auc_put = None
        self._init_model()

        # Иконки (ссылки храним в self)
        self._icons = {}

        # Построить интерфейс
        self._build_ui()

        self.logger.main.ok("Программа готова к работе")

    # ---------- Закрытие ----------
    def _on_closing(self):
        self.logger.main.ok("Программа закрыта")
        self.root.destroy()

    # ---------- Работа с конфигом ----------
    def _load_config(self):
        try:
            if SETTINGS_FILE.exists():
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            pass
        return {"deadline": DEFAULT_DEADLINE}

    def _save_config(self):
        try:
            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.config.error(f"Не удалось сохранить конфиг: {e}")

    # ---------- Инициализация модели ----------
    def _init_model(self):
        from .core import ItemFinder          # локальный импорт для избежания циклов
        self.finder = ItemFinder(
            grabber=self.grabber,
        )
        self.auc_put = Put(
            game=self.game,
            finder=self.finder,
            logger=self.logger,
            settings_file=SETTINGS_FILE,
        )
        self.auc_put.set_deadline_setting(self._config.get("deadline", DEFAULT_DEADLINE))

    # ---------- Сборка интерфейса (строго как в оригинале) ----------
    def _build_ui(self):
        bg = THEME_COLORS["dark"]["bg"]
        bg_accent = THEME_COLORS["dark"]["bg_accent"]
        fg = THEME_COLORS["dark"]["fg"]
        fg_accent = THEME_COLORS["dark"]["fg_accent"]
        fg_silent = THEME_COLORS["dark"]["fg_silent"]
        console_colors = THEME_COLORS["dark"]["console"]

        # Главная сетка
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1, uniform="panel")
        self.root.grid_columnconfigure(1, weight=1, uniform="panel")

        left_frame = tk.Frame(self.root, bg=bg)
        left_frame.grid(row=0, column=0, sticky="nsew")

        right_frame = tk.Frame(self.root, bg=bg)
        right_frame.grid(row=0, column=1, sticky="nsew")

        # ========== ЛЕВАЯ ПАНЕЛЬ ==========
        # Заголовок
        title_frame = tk.Frame(left_frame, bg=bg_accent)
        title_frame.pack(fill="x")

        inner_frame = tk.Frame(title_frame, bg=bg_accent)
        inner_frame.pack(anchor="center", pady=2)

        # title_icon (пропорционально, высота 22)
        title_icon_path = ASSETS_DIR / "app" / "title_icon.png"
        original = Image.open(str(title_icon_path))
        font_height = 22
        ratio = font_height / original.height
        icon_width = int(original.width * ratio)
        resized = original.resize((icon_width, font_height), Image.Resampling.LANCZOS)
        self._icons['title'] = ImageTk.PhotoImage(resized)
        tk.Label(inner_frame, image=self._icons['title'], bg=bg_accent).pack(side="left", padx=(0, 5))

        tk.Label(inner_frame, text="STALCRAFT Auto-Auction Bot",
                 font=(FONT_BOLD, 12), bg=bg_accent, fg=THEME_COLORS["dark"]["bg"]).pack(side="left")

        # Настройки (LabelFrame)
        config_frame = tk.LabelFrame(left_frame, text="Настройки",
                                     font=(FONT_MEDIUM, 12),
                                     padx=10, pady=10,
                                     bg=bg, fg=fg_accent, relief="raised")
        config_frame.pack(fill="x", padx=20, pady=10)

        # Иконка срока (с паддингом)
        deadline_icon_path = ASSETS_DIR / "app" / "deadline_icon.png"
        deadline_icon_raw = Image.open(str(deadline_icon_path))
        deadline_icon_raw = deadline_icon_raw.resize((14, 14), Image.Resampling.LANCZOS)
        padded = Image.new('RGBA', (20, 14), (0, 0, 0, 0))
        padded.paste(deadline_icon_raw, (0, 0))
        self._icons['deadline'] = ImageTk.PhotoImage(padded)

        tk.Label(config_frame, text="Срок аукциона:",
                 image=self._icons['deadline'], compound="left",
                 font=(FONT_MEDIUM, 11),
                 bg=bg, fg=fg).grid(row=0, column=0, sticky="w", pady=5)

        self.deadline_var = tk.StringVar(value=f"{self._config.get('deadline', DEFAULT_DEADLINE)} ч.")
        deadline_options_str = [f"{h} ч." for h in DEADLINE_OPTIONS]
        self.deadline_combo = ttk.Combobox(config_frame, textvariable=self.deadline_var,
                                           values=deadline_options_str, state="readonly",
                                           width=10, font=(FONT_MEDIUM, 11))
        self.deadline_combo.grid(row=0, column=1, sticky="e", pady=5)
        self.deadline_combo.bind("<<ComboboxSelected>>", self._on_deadline_changed)

        config_frame.columnconfigure(0, weight=1)
        config_frame.columnconfigure(1, weight=1)

        self.info_label = tk.Label(config_frame,
                                   text=f"Текущий срок: {self._config.get('deadline', DEFAULT_DEADLINE)} ч.",
                                   font=(FONT_MEDIUM, 10),
                                   bg=bg, fg=fg_silent)
        self.info_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

        # Разделитель
        tk.Frame(left_frame, height=1, bg="gray").pack(fill="x", padx=20, pady=10)

        # Кнопки
        buttons_frame = tk.Frame(left_frame, bg=bg)
        buttons_frame.pack(fill="x", padx=20, pady=10)
        buttons_frame.grid_columnconfigure(0, weight=1, uniform="btns")
        buttons_frame.grid_columnconfigure(1, weight=1, uniform="btns")

        # Предметы
        items_icon_path = ASSETS_DIR / "app" / "items_icon.png"
        items_img = Image.open(str(items_icon_path)).resize((20, 20), Image.Resampling.LANCZOS)
        self._icons['items'] = ImageTk.PhotoImage(items_img)
        items_btn = tk.Button(buttons_frame, text="Предметы",
                              image=self._icons['items'], compound="left",
                              font=(FONT_MEDIUM, 11),
                              bg="#2196F3", fg="white", cursor="hand2", padx=5, pady=5)
        items_btn.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        # Запуск / процесс
        start_path = ASSETS_DIR / "app" / "start_icon.png"
        process_path = ASSETS_DIR / "app" / "process_icon.png"
        start_img = Image.open(str(start_path)).resize((20, 20), Image.Resampling.LANCZOS)
        process_img = Image.open(str(process_path)).resize((20, 20), Image.Resampling.LANCZOS)
        self._icons['start'] = ImageTk.PhotoImage(start_img)
        self._icons['process'] = ImageTk.PhotoImage(process_img)

        self.start_button = tk.Button(buttons_frame, text="Запустить",
                                      image=self._icons['start'], compound="left",
                                      bg="#4CAF50", fg="white",
                                      font=(FONT_BOLD, 10), cursor="hand2", padx=5, pady=5,
                                      command=self._start_process)
        self.start_button.grid(row=0, column=1, sticky="nsew")

        # Статусные иконки
        self._load_status_icons()

        self.status_label = tk.Label(left_frame, text="Готов к работе",
                                     image=self._icons['status_green'], compound="left",
                                     font=(FONT_MEDIUM, 10),
                                     bg=bg, fg=fg_silent)
        self.status_label.pack(pady=2)

        # ========== ПРАВАЯ ПАНЕЛЬ (консоль) ==========
        self.console_text = ScrolledText(
            right_frame,
            wrap=tk.WORD,
            width=30,
            height=12,
            bg="#2B2B2B",
            fg="#E6E6E6",
            insertbackground="white",
            font=(FONT_LIGHT, 10),
            relief=tk.SUNKEN,
            borderwidth=2
        )
        self.console_text.pack(fill=tk.BOTH, expand=True)
        self.logger.set_console_widget(self.console_text, colors=console_colors)

        # Заголовок консоли
        self.console_text.config(state=tk.NORMAL)
        self.console_text.tag_configure("header", foreground=fg_silent)
        self.console_text.insert(tk.END, "# Логирование процессов\n", "header")
        self.console_text.see(tk.END)
        self.console_text.config(state=tk.DISABLED)

    def _load_status_icons(self):
        """Загрузка иконок статуса с паддингом, как в оригинале."""
        def _load_one(filename):
            path = ASSETS_DIR / "app" / filename
            icon = Image.open(str(path))
            icon = icon.resize((12, 12), Image.Resampling.LANCZOS)
            padded = Image.new('RGBA', (18, 12), (0, 0, 0, 0))
            padded.paste(icon, (0, 0))
            return ImageTk.PhotoImage(padded)

        self._icons['status_green'] = _load_one("status_green_icon.png")
        self._icons['status_red'] = _load_one("status_red_icon.png")
        self._icons['status_success'] = _load_one("status_success_icon.png")
        self._icons['status_yellow'] = _load_one("status_yellow_icon.png")

    # ---------- Обработчики ----------
    def _on_deadline_changed(self, event=None):
        selected = self.deadline_var.get()
        hours = int(selected.split()[0])
        self._config["deadline"] = hours
        self._save_config()
        self.auc_put.set_deadline_setting(hours)
        self.info_label.config(text=f"Текущий срок: {hours} ч.")

        self.status_label.config(
            text=f"Срок изменен на {hours} ч.",
            image=self._icons['status_success'],
            compound="left",
            fg=THEME_COLORS["dark"]["bg_accent"]
        )
        self.logger.config.ok(f"Срок аукциона изменён на {hours} ч.")
        self.root.focus()
        self.root.after(2000, lambda: self.status_label.config(
            text="Готов к работе",
            image=self._icons['status_green'],
            compound="left",
            fg=THEME_COLORS["dark"]["fg_silent"]
        ))

    def _start_process(self):
        self.start_button.config(
            text="Выполняется...",
            state="disabled",
            bg="#FF9800",
            image=self._icons['process'],
            compound="left"
        )
        self.deadline_combo.config(state="disabled")
        self.status_label.config(
            text="Идет процесс...",
            image=self._icons['status_yellow'],
            compound="left",
            fg="#FF9800"
        )
        self.logger.auc_put.info("Запуск процесса выставления лотов")
        self.root.update()

        try:
            self.auc_put()
            self.status_label.config(
                text="Процесс заверешен",
                image=self._icons['status_success'],
                compound="left",
                fg=THEME_COLORS["dark"]["bg_accent"]
            )
            self.logger.auc_put.ok("Все лоты выставлены на аукцион")
        except GameNotFoundError as e:
            self.status_label.config(
                text="Клиент игры не найден",
                image=self._icons['status_red'],
                compound="left",
                fg=THEME_COLORS["dark"]["accent"]
            )
            self.logger.auc_put.error(str(e))
        except ItemsNotFoundError as e:
            self.status_label.config(
                text="Предметы не найдены",
                image=self._icons['status_red'],
                compound="left",
                fg=THEME_COLORS["dark"]["accent"]
            )
            self.logger.auc_put.error(str(e))
        except AuctionLimitError as e:
            self.status_label.config(
                text="Превышен лимит аукциона",
                image=self._icons['status_red'],
                compound="left",
                fg=THEME_COLORS["dark"]["accent"]
            )
            self.logger.auc_put.error(str(e))
        except Exception as e:
            self.status_label.config(
                text=f"✗ Ошибка: {str(e)[:50]}",
                image=self._icons['status_red'],
                compound="left",
                fg=THEME_COLORS["dark"]["accent"]
            )
            self.logger.auc_put.error(f"Ошибка выполнения: {e}")
        finally:
            self.start_button.config(
                text="Запустить",
                state="normal",
                bg="#4CAF50",
                image=self._icons['start'],
                compound="left"
            )
            self.deadline_combo.config(state="readonly")
            self.root.focus_force()
            self.root.after(3000, lambda: self.status_label.config(
                text="Готов к работе",
                image=self._icons['status_green'],
                compound="left",
                fg=THEME_COLORS["dark"]["fg_silent"]
            ))


# ==================================================================
# Точка входа
# ==================================================================
def main():
    root = tk.Tk()
    MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()