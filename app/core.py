# ==================================================================
# core.py — компьютерное зрение и основная логика аукциона
# ==================================================================
import time
import json
from pathlib import Path

import cv2
import numpy as np

from .config import (
    DEFAULT_MATCH_THRESHOLD,
    ITEMS_DIR,
    GAME_UI_DIR,
    PRICES_FILE,
    DEFAULT_DEADLINE,
    DEADLINE_TEMPLATE_PREFIX,
    UI_ELEMENT_TIMEOUT,
    CONFIRM_TIMEOUT,
    POST_SEND_PAUSE,
    BETWEEN_ITEMS_DELAY,
    INTERACTION_DELAY,
    DEBUG_DIR,
    SETTINGS_FILE,
    UI_SET_PRICE,
    UI_DEADLINE_JOIN,
    UI_SEND,
    UI_LIMIT,
    UI_CONFIRM,
)
from .logger import Logger


# ==================================================================
# Исключения
# ==================================================================
class AuctionLimitError(Exception):
    """Превышен лимит предметов на аукционе."""

class GameNotFoundError(Exception):
    """Окно игры STALCRAFT не найдено."""

class ItemsNotFoundError(Exception):
    """Не найдено ни одного предмета в инвентаре."""


# ==================================================================
# ItemFinder — поиск шаблонов на экране
# ==================================================================
class ItemFinder:
    """Компьютерное зрение для поиска предметов и элементов интерфейса.
       Выводит информацию через print, как в оригинале."""

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self, grabber, threshold: float = DEFAULT_MATCH_THRESHOLD):
        self.grabber = grabber
        self.threshold = threshold
        self._template_cache = {}
        self._prices = self._load_prices()
        DEBUG_DIR.mkdir(exist_ok=True)

    # ------------------------------------------------------------------
    # Загрузка цен
    # ------------------------------------------------------------------
    def _load_prices(self):
        try:
            with open(PRICES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Файл с ценами не найден: {PRICES_FILE}")
            return {}
        except json.JSONDecodeError:
            print(f"Ошибка чтения JSON файла: {PRICES_FILE}")
            return {}

    # ------------------------------------------------------------------
    # Загрузка шаблонов
    # ------------------------------------------------------------------
    def _load_template(self, path: Path):
        key = str(path)
        if key not in self._template_cache:
            template = cv2.imread(key, cv2.IMREAD_COLOR)
            if template is None:
                print(f"  Ошибка загрузки шаблона: {path.name}")
            else:
                print(f"  [DEBUG] Загружен шаблон {path.name}: {template.shape[1]}x{template.shape[0]} пикселей")
            self._template_cache[key] = template
        return self._template_cache[key]

    # ------------------------------------------------------------------
    # Захват экрана
    # ------------------------------------------------------------------
    def _capture(self) -> np.ndarray:
        return self.grabber.grab()

    # ------------------------------------------------------------------
    # Поиск одного совпадения (UI элементы)
    # ------------------------------------------------------------------
    def find_template(self, template_path: Path, debug: bool = False):
        """
        Поиск одного наилучшего совпадения.
        Возвращает (found: bool, location: tuple, confidence: float).
        """
        template_img = self._load_template(template_path)
        if template_img is None:
            return False, None, 0.0

        screen = self._capture()
        if template_img.shape[0] > screen.shape[0] or template_img.shape[1] > screen.shape[1]:
            print(f"  Шаблон {template_path.name} больше скриншота!")
            return False, None, 0.0

        if debug:
            timestamp = int(time.time() * 1000)
            cv2.imwrite(str(DEBUG_DIR / f"screen_{template_path.stem}_{timestamp}.png"), screen)
            print(f"  [DEBUG] СВЕЖИЙ скриншот сохранен: {DEBUG_DIR / f'screen_{template_path.stem}_{timestamp}.png'}")

        result = cv2.matchTemplate(screen, template_img, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val < self.threshold:
            return False, None, max_val

        h, w = template_img.shape[:2]
        center = (max_loc[0] + w // 2, max_loc[1] + h // 2)

        if debug:
            debug_img = screen.copy()
            cv2.rectangle(debug_img, max_loc, (max_loc[0] + w, max_loc[1] + h), (0, 255, 0), 2)
            cv2.circle(debug_img, center, 5, (0, 0, 255), -1)
            cv2.putText(debug_img, f"Match: {max_val:.2%}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imwrite(str(DEBUG_DIR / f"found_{template_path.stem}_{timestamp}.png"), debug_img)
            print(f"  [DEBUG] Результат сохранен: {DEBUG_DIR / f'found_{template_path.stem}_{timestamp}.png'}")

        return True, center, max_val

    # ------------------------------------------------------------------
    # Поиск всех совпадений (предметы)
    # ------------------------------------------------------------------
    def find_all_templates(self, template_path: Path, debug: bool = False):
        """
        Поиск ВСЕХ совпадений шаблона на экране.
        Возвращает (found: bool, locations: list of (x,y), confidence: float).
        """
        template_img = self._load_template(template_path)
        if template_img is None:
            return False, [], 0.0

        screen = self._capture()
        h, w = template_img.shape[:2]
        if h > screen.shape[0] or w > screen.shape[1]:
            print(f"  Шаблон {template_path.name} больше скриншота!")
            return False, [], 0.0

        if debug:
            timestamp = int(time.time() * 1000)
            cv2.imwrite(str(DEBUG_DIR / f"screen_{template_path.stem}_{timestamp}.png"), screen)
            print(f"  [DEBUG] СВЕЖИЙ скриншот сохранен: {DEBUG_DIR / f'screen_{template_path.stem}_{timestamp}.png'}")

        result = cv2.matchTemplate(screen, template_img, cv2.TM_CCOEFF_NORMED)
        locations = []
        mask = np.ones(result.shape, dtype=np.uint8)

        while True:
            _, max_val, _, max_loc = cv2.minMaxLoc(result, mask)
            if max_val < self.threshold:
                break
            center = (max_loc[0] + w // 2, max_loc[1] + h // 2)
            locations.append(center)

            x1 = max(0, max_loc[0] - w // 2)
            y1 = max(0, max_loc[1] - h // 2)
            x2 = min(mask.shape[1], max_loc[0] + w // 2)
            y2 = min(mask.shape[0], max_loc[1] + h // 2)
            mask[y1:y2, x1:x2] = 0

            if len(locations) > 100:
                break

        if not locations:
            return False, [], 0.0

        if debug:
            dbg = screen.copy()
            for loc in locations:
                cv2.rectangle(dbg, (loc[0] - w//2, loc[1] - h//2),
                              (loc[0] + w//2, loc[1] + h//2), (0, 255, 0), 2)
                cv2.circle(dbg, loc, 5, (0, 0, 255), -1)
            cv2.putText(dbg, f"Found: {len(locations)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imwrite(str(DEBUG_DIR / f"found_all_{template_path.stem}_{timestamp}.png"), dbg)
            print(f"  [DEBUG] Найдено {len(locations)} предметов, сохранено: {DEBUG_DIR / f'found_all_{template_path.stem}_{timestamp}.png'}")

        return True, locations, max_val

    # ------------------------------------------------------------------
    # Поиск предметов в инвентаре
    # ------------------------------------------------------------------
    def find_items(self):
        """Сканирует экран, находит все предметы, возвращает список записей."""
        found_items = []
        templates = list(ITEMS_DIR.glob("*.png"))
        if not templates:
            print("Папка с шаблонами не найдена или пуста.")
            return found_items

        print("=" * 50)
        print("ПОИСК ВСЕХ ПРЕДМЕТОВ В ИНВЕНТАРЕ (dxcam)")
        print("=" * 50)
        print(f"Загружено шаблонов: {len(templates)}")
        print(f"Порог совпадения: {self.threshold}")
        print("-" * 50)

        for tmpl in templates:
            print(f"  Поиск: {tmpl.name}...", end=" ")
            found, locs, conf = self.find_all_templates(tmpl)
            if found:
                count = len(locs)
                print(f"НАЙДЕНО: {count} шт. (лучшее совпадение: {conf:.2%})")
                info = self._get_item_info(tmpl)
                for i, loc in enumerate(locs, 1):
                    item_entry = {**info, 'location': loc}
                    found_items.append(item_entry)
                    print(f"    #{i} {info['name']} - координаты: {loc}")
            else:
                print("не найдено")

        print("-" * 50)
        if found_items:
            from collections import Counter
            item_counts = Counter(item['name'] for item in found_items)
            print(f"РЕЗУЛЬТАТ: Найдено {len(found_items)} предметов:")
            for name, count in item_counts.items():
                price = self._prices.get(name, "?")
                print(f"  • {name}: {count} шт. по {price} RUB")
        else:
            print("РЕЗУЛЬТАТ: Предметы не найдены")
        print("=" * 50)
        return found_items

    # ------------------------------------------------------------------
    # Поиск / ожидание UI элементов
    # ------------------------------------------------------------------
    def find_ui_element(self, element_name: str, debug: bool = False):
        """Поиск одного UI элемента (обёртка над find_template)."""
        path = GAME_UI_DIR / element_name
        return self.find_template(path, debug=debug)

    def wait_for_ui_element(self, element_name: str, timeout: float = UI_ELEMENT_TIMEOUT, debug: bool = True):
        """Ожидание появления UI элемента с заданным таймаутом."""
        print(f"  ⏳ Ожидание {element_name} (таймаут: {timeout} сек.)...")
        print(f"  [INFO] Каждая проверка — НОВЫЙ скриншот через dxcam")
        print(f"  [INFO] Порог совпадения: {self.threshold}")

        start = time.time()
        attempt = 0
        best = 0.0
        while time.time() - start < timeout:
            attempt += 1
            elapsed = time.time() - start
            use_debug = debug and (attempt == 1 or elapsed >= timeout - 0.3 or attempt % 3 == 0)
            found, loc, conf = self.find_ui_element(element_name, debug=use_debug)
            if conf > best:
                best = conf
            if found:
                print(f"  ✓ {element_name} НАЙДЕН через {elapsed:.2f} сек. (попытка {attempt})")
                print(f"  ✓ Совпадение: {conf:.2%}, координаты: {loc}")
                return True, loc
            if attempt % 3 == 0:
                print(f"  ...поиск {element_name}: попытка {attempt}, {elapsed:.1f} сек., лучшее: {best:.2%}")
            time.sleep(0.2)

        raise TimeoutError(
            f"  ✗ Таймаут: {element_name} не найден за {timeout} сек.\n"
            f"  Лучшее совпадение: {best:.2%}\n"
            f"  Всего попыток: {attempt}\n"
            f"  Проверьте скриншоты в папке debug/"
        )

    # ------------------------------------------------------------------
    # Информация о предмете
    # ------------------------------------------------------------------
    def _get_item_info(self, template_path: Path):
        name = template_path.stem
        return {
            'name': name,
            'template': str(template_path),
            'template_name': template_path.name,
            'price': self._prices.get(name, "цена не указана")
        }


# ==================================================================
# Put — управление выставлением предметов на аукцион
# ==================================================================
class Put:
    """Бизнес-логика выставления лотов на аукцион."""

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    def __init__(self, game, finder: ItemFinder, logger: Logger, settings_file: Path = None):
        self.game = game
        self.finder = finder
        self.logger = logger
        self.settings_file = settings_file or SETTINGS_FILE
        self.settings = self._load_settings()

    # ------------------------------------------------------------------
    # Настройки
    # ------------------------------------------------------------------
    def _load_settings(self):
        defaults = {"deadline": DEFAULT_DEADLINE}
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    return {**defaults, **loaded}
        except Exception:
            pass
        return defaults

    def _save_settings(self):
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get_deadline(self):
        return self.settings.get("deadline", DEFAULT_DEADLINE)

    def set_deadline_setting(self, hours: int):
        self.settings["deadline"] = hours
        self._save_settings()

    # ------------------------------------------------------------------
    # Группировка предметов
    # ------------------------------------------------------------------
    def _group_items(self, items):
        grouped = {}
        for item in items:
            name = item['name']
            if name not in grouped:
                grouped[name] = {
                    'count': 0,
                    'price': item['price'],
                    'locations': []
                }
            grouped[name]['count'] += 1
            grouped[name]['locations'].append(item['location'])
        return grouped

    # ------------------------------------------------------------------
    # Элементарные действия
    # ------------------------------------------------------------------
    def transfer_item(self, x, y):
        print(f"  Перенос предмета (Shift + ЛКМ): ({x}, {y})...")
        self.game.shift_click(x, y)
        time.sleep(INTERACTION_DELAY)
        print(f"  ✓ Предмет перенесен")

    def set_price(self, price):
        print(f"  Установка цены: {price} RUB...")
        found, location, confidence = self.finder.find_ui_element(UI_SET_PRICE)
        if not found:
            print(f"  ✗ Кнопка цены не найдена ({confidence:.2%})")
            return False

        print(f"  ✓ Кнопка цены: {location} ({confidence:.2%})")
        template_path = GAME_UI_DIR / UI_SET_PRICE
        template_img = self.finder._load_template(template_path)
        if template_img is None:
            return False
        w = template_img.shape[1]
        self.game.click(location[0], location[1], template_width=w, click_pos='right')
        print(f"  Нажата кнопка цены (правый край)")
        time.sleep(0.5)
        self.game.ctrl_a_and_type(str(price))
        print(f"  ✓ Цена {price} RUB введена")
        return True

    def set_deadline(self):
        deadline_hours = self.get_deadline()
        print(f"  Установка срока ({deadline_hours} часа)...")
        found, location, confidence = self.finder.find_ui_element(UI_DEADLINE_JOIN)
        if not found:
            print(f"  ✗ Кнопка срока не найдена ({confidence:.2%})")
            return False

        print(f"  ✓ Кнопка срока: {location} ({confidence:.2%})")
        self.game.click(location[0], location[1])
        print(f"  Нажата кнопка срока")

        deadline_file = DEADLINE_TEMPLATE_PREFIX.format(deadline_hours)
        try:
            found_deadline, location_deadline = self.finder.wait_for_ui_element(
                deadline_file, timeout=UI_ELEMENT_TIMEOUT, debug=True
            )
            if found_deadline:
                print(f"  ✓ Кнопка {deadline_hours}ч: {location_deadline}")
                self.game.click(location_deadline[0], location_deadline[1])
                time.sleep(INTERACTION_DELAY)
                print(f"  ✓ Срок: {deadline_hours} часа")
                return True
        except TimeoutError as e:
            print(f"  {e}")
            return False
        return False

    def send_lot(self):
        print(f"  Отправка лота на аукцион...")
        found, location, confidence = self.finder.find_ui_element(UI_SEND)
        if not found:
            print(f"  ✗ Кнопка отправки не найдена ({confidence:.2%})")
            return False

        print(f"  ✓ Кнопка отправки: {location} ({confidence:.2%})")
        self.game.click(location[0], location[1])
        print(f"  Нажата кнопка отправки")
        time.sleep(POST_SEND_PAUSE)

        # Проверка лимита
        print(f"  Проверка на лимит...")
        limit_found, limit_location, limit_confidence = self.finder.find_ui_element(UI_LIMIT)
        if limit_found:
            print(f"\n  {'!' * 50}")
            print(f"  ⚠ ОБНАРУЖЕНО ОГРАНИЧЕНИЕ!")
            print(f"  ⚠ Превышен лимит в 25 предметов на аукционе")
            print(f"  ⚠ Дальнейшая работа невозможна")
            print(f"  {'!' * 50}")
            self.game.click(limit_location[0], limit_location[1])
            time.sleep(INTERACTION_DELAY)
            raise AuctionLimitError("Превышен лимит предметов на аукционе (максимум 25)")
        print(f"  ✓ Лимит не превышен")

        # Подтверждение
        print(f"  Ожидание уведомления об успешной отправке...")
        try:
            found_confirm, location_confirm = self.finder.wait_for_ui_element(
                UI_CONFIRM, timeout=CONFIRM_TIMEOUT, debug=True
            )
            if found_confirm:
                print(f"  ✓ Уведомление найдено: {location_confirm}")
                self.game.click(location_confirm[0], location_confirm[1])
                time.sleep(INTERACTION_DELAY)
                print(f"  ✓ Уведомление подтверждено (ОК)")
                return True
        except TimeoutError as e:
            print(f"  {e}")
            print(f"  ⚠ Уведомление не появилось, возможно лот уже отправлен")
            return False
        return False

    # ------------------------------------------------------------------
    # Обработка одного лота (1 предмет)
    # ------------------------------------------------------------------
    def _process_single_item(self, name, data):
        loc = data['locations'][0]
        price = data['price']
        print(f"\n  📦 {name} (1 шт.)")
        print(f"  Режим: одиночная продажа")

        if not self.set_price(price):
            print(f"  ⚠ Ошибка цены")
            return False
        if not self.set_deadline():
            print(f"  ⚠ Ошибка срока")
            return False
        self.transfer_item(loc[0], loc[1])
        if not self.send_lot():
            print(f"  ⚠ Ошибка отправки")
            return False

        # Задержка после успешной отправки (кулдаун аукциона)
        print(f"  ⏳ Ожидание {BETWEEN_ITEMS_DELAY} сек. (кулдаун аукциона)...")
        time.sleep(BETWEEN_ITEMS_DELAY)

        print(f"  ✅ {name} успешно выставлен")
        self.logger.auc_put.ok(f"{name} выставлен")
        return True

    # ------------------------------------------------------------------
    # Обработка нескольких одинаковых предметов
    # ------------------------------------------------------------------
    def _process_multiple_items(self, name, data):
        count = data['count']
        locations = data['locations']
        price = data['price']
        print(f"\n  📦 {name} ({count} шт.)")
        print(f"  Режим: массовая продажа")

        if not self.set_price(price):
            print(f"  ⚠ Ошибка цены")
            return False
        if not self.set_deadline():
            print(f"  ⚠ Ошибка срока")
            return False

        for i, loc in enumerate(locations, 1):
            self.logger.auc_put.info(f"{i}/{count}")
            self.transfer_item(loc[0], loc[1])
            if not self.send_lot():
                print(f"  ⚠ Ошибка отправки предмета {i}")
                return False
            self.logger.auc_put.ok(f"{i}/{count} выставлен")

            # Задержка после каждого предмета (включая последний) – кулдаун аукциона
            print(f"  ⏳ Ожидание {BETWEEN_ITEMS_DELAY} сек. (кулдаун аукциона)...")
            time.sleep(BETWEEN_ITEMS_DELAY)

        print(f"\n  ✅ Все {count} предметов {name} выставлены")
        self.logger.auc_put.ok(f"Все {count} предметов лота {name} выставлены")
        return True

    # ------------------------------------------------------------------
    # Главный метод запуска
    # ------------------------------------------------------------------
    def __call__(self):
        print("\n" + "■" * 50)
        print("ЗАПУСК АУКЦИОНА")
        print("■" * 50)
        print(f"  Срок аукциона: {self.get_deadline()} ч.")

        self.logger.auc_put.info("1 | Фокус клиента игры...")
        if not self.game.focus():
            raise GameNotFoundError("Клиент игры не найден.\nЗапустите игру и попробуйте снова")
        self.logger.auc_put.ok("Клиент игры обнаружен")

        self.logger.auc_put.info("2 | Поиск предметов из списка...")
        items = self.finder.find_items()
        if not items:
            raise ItemsNotFoundError("Предметы не найдены.\nОтсутствуют в инвентаре или списке")
        self.logger.auc_put.ok(f"Предметов найдено: {len(items)}")

        grouped = self._group_items(items)
        self.logger.auc_put.info("3 | Группировка предметов...")
        for name, data in grouped.items():
            self.logger.auc_put.ok(f"{name} - {data['count']} шт. по {data['price']} RUB")

        self.logger.auc_put.info("4 | Выставление на аукцион...")
        total = len(grouped)
        processed = 0
        try:
            for idx, (name, data) in enumerate(grouped.items(), 1):
                self.logger.auc_put.info(
                    f"\nЛот >> {idx}/{total} | {name} ({data['count']} шт.)\nРежим >> "
                    f"{'Single item' if data['count'] == 1 else 'Multiple item'}"
                )
                if data['count'] == 1:
                    ok = self._process_single_item(name, data)
                else:
                    ok = self._process_multiple_items(name, data)
                if ok:
                    processed += 1
                # Дополнительная крошечная пауза между лотами уже необязательна,
                # т.к. внутри методов уже есть задержка после последнего предмета,
                # но оставим для страховки (не нарушает логику).
                if idx < total:
                    time.sleep(0.5)
        except AuctionLimitError as e:
            print(f"\n{'!' * 50}")
            print(f"  РАБОТА ПРОГРАММЫ ОСТАНОВЛЕНА")
            print(f"  {e}")
            print(f"  Обработано лотов до остановки: {processed}/{total}")
            print(f"{'!' * 50}")
            raise

        print(f"\n{'═' * 50}")
        print(f"✓ Обработано лотов: {processed}/{total}")
        print("\n" + "■" * 50)
        print("ГОТОВО")
        print("■" * 50 + "\n")