# ==================================================================
# logger.py — логирование в файл, консоль и GUI-виджет
# ==================================================================
from datetime import datetime
from pathlib import Path


# ==================================================================
# Logger
# ==================================================================
class Logger:
    """
    Универсальный логгер.
    Пишет в файл (один файл в день), системную консоль и
    опционально в GUI-виджет ScrolledText с цветовой разметкой.
    """

    # ------------------------------------------------------------------
    # Внутренний класс-обёртка для логирования по модулям
    # ------------------------------------------------------------------
    class _ModuleLogger:
        def __init__(self, logger, module_name):
            self.logger = logger
            self.module_name = module_name

        def ok(self, message):
            self.logger.log(self.module_name, "OK", message)

        def warning(self, message):
            self.logger.log(self.module_name, "WARNING", message)

        def error(self, message):
            self.logger.log(self.module_name, "ERROR", message)

        def info(self, message):
            self.logger.log(self.module_name, "INFO", message)

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self, log_dir="logs", console_widget=None, colors=None):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        self.current_date = datetime.now().strftime("%d.%m.%Y")
        self.log_file = self.log_dir / f"{self.current_date}.log"

        self.console_widget = console_widget
        self.colors = colors or {
            "module": "blue",
            "ok": "green",
            "warning": "orange",
            "error": "red",
            "info": "cyan",
            "symbols": "white"
        }

        if self.console_widget:
            self._setup_tags()

        # Подмодули для удобного логирования
        self.config = self._ModuleLogger(self, "CONFIG")
        self.main = self._ModuleLogger(self, "MAIN")
        self.auc_put = self._ModuleLogger(self, "AUC-PUT")

    # ------------------------------------------------------------------
    # Настройка GUI-консоли
    # ------------------------------------------------------------------
    def set_console_widget(self, widget, colors=None):
        self.console_widget = widget
        if colors:
            self.colors = colors
        self._setup_tags()

    def _setup_tags(self):
        for tag, color in self.colors.items():
            self.console_widget.tag_configure(tag, foreground=color)

    # ------------------------------------------------------------------
    # Управление файлом лога (смена дня)
    # ------------------------------------------------------------------
    def _update_log_file_if_new_day(self):
        today = datetime.now().strftime("%d.%m.%Y")
        if today != self.current_date:
            self.current_date = today
            self.log_file = self.log_dir / f"{today}.log"

    # ------------------------------------------------------------------
    # Основной метод записи
    # ------------------------------------------------------------------
    def log(self, module, status, message):
        self._update_log_file_if_new_day()

        # Запись в файл
        timestamp = datetime.now().strftime("%d.%m.%Y_%H.%M.%S")
        file_line = f"[{timestamp}] [{module} - {status}] {message}\n"
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(file_line)
            f.flush()

        # Системная консоль
        console_line = f"[{module} - {status}] {message}"
        print(console_line)

        # GUI-консоль с цветами
        if self.console_widget:
            self.console_widget.configure(state='normal')
            self.console_widget.insert('end', '[', 'symbols')
            self.console_widget.insert('end', module, 'module')
            self.console_widget.insert('end', ' - ', 'symbols')
            self.console_widget.insert('end', status, status.lower())
            self.console_widget.insert('end', '] ', 'symbols')
            self.console_widget.insert('end', message + '\n', status.lower())
            self.console_widget.see('end')
            self.console_widget.configure(state='disabled')