# Звіт про залишки товарів магазину техніки — Лабораторна робота №7 (Варіант 10)

Об'єктна версія Python-застосунку з лабораторної роботи №6: товари з CSV тепер є об'єктами класів `Laptop` і `Peripheral` із перевіреними властивостями, а підсумок — незмінним `dataclass`. Зовнішній звіт ЛР №6 збережено без змін, а в кінець дописано блок «Гарантійна підтримка». Пакет `kzp_lab06` (словники) залишено без змін для порівняння й попередніх тестів.

Потрібен Python 3.11 або новіший.

## Структура проєкту

    kzp-lab06-ivaniuk/
    ├── pyproject.toml            # пакети kzp_lab06 і kzp_lab07, команди kzp-lab06 та kzp-lab07
    ├── data/input.csv            # контрольні дані (7 записів, формат не змінювався)
    ├── reports/
    │   ├── summary.txt           # звіт ЛР №6 (словники)
    │   └── summary-lab07.txt     # звіт ЛР №7 (об'єкти)
    ├── src/kzp_lab06/            # ЛР №6: словники (не змінювався)
    ├── src/kzp_lab07/
    │   ├── models.py             # Product, Laptop, Peripheral, ReportSummary, протокол StockItem
    │   ├── loader.py             # CSV → об'єкти, номер рядка в помилці
    │   ├── analysis.py           # функції над протоколом StockItem (без isinstance)
    │   ├── reporting.py          # звіт і контекстний менеджер open_report
    │   ├── errors.py             # DataError
    │   └── cli.py                # аргументи, коди завершення 0 і 2
    ├── tests/                    # 190 тестів: ЛР №6 (65) і ЛР №7
    └── .github/workflows/ci.yml

## Об'єктна модель

| Елемент | Призначення |
| --- | --- |
| `Product` | базовий клас: властивості `name`, `category`, `price`, `warranty`, `stock` із перевіркою в setter-ах, `__str__`, `__repr__`, `__eq__`, `__lt__` |
| `Laptop(Product)` | портативна техніка (категорії «Комп'ютери», «Мобільні пристрої»); власна властивість `battery_reserve` (типово 250 грн за повний рік гарантії) |
| `Peripheral(Product)` | периферія й решта категорій («Периферія», «Екрани», будь-яка інша); власна властивість `max_share` (типово 0,10 ціни) |
| `StockItem` | `Protocol`: `name`, `category`, `price`, `stock`, `support_cost()`; саме з ним працює `analysis` |
| `ReportSummary` | `@dataclass(frozen=True)`: кількість, залишок, вартість складу, вартість підтримки, найбільші значення (усі колекції — кортежі) |

**Поліморфна операція `support_cost()`** — вартість гарантійної підтримки однієї одиниці за гарантією:

- `Laptop`: `price * 0.03 * (warranty / 12) + battery_reserve * (warranty // 12)`;
- `Peripheral`: `min(price * 0.015 * (warranty / 12), price * max_share)`.

Підтип обирається один раз у `loader.build_product` за категорією, далі `analysis` викликає лише `support_cost()` і не перевіряє клас об'єктів.

**Правила властивостей:** `name` і `category` — непорожній текст (пробіли по краях видаляються); `price` — скінченне невід'ємне число; `warranty` і `stock` — невід'ємні цілі. Неправильний тип дає `TypeError`, неприпустиме значення — `ValueError`; після відхиленого присвоєння стан об'єкта не змінюється.

**Рівність і порядок:** `==` порівнює об'єкти одного конкретного підтипу за повним станом; змінюваний об'єкт із власним `__eq__` не є хешованим. `sorted(...)` впорядковує товари за назвою, потім за категорією (`__lt__`); для інших порядків є функція `rank_by_stock_value`.

## Формат CSV і звіт

Заголовок `name,category,price,warranty,stock` і правила файла (порожній вхід, UTF-8, кома в лапках) такі самі, як у ЛР №6. Приклад звіту `reports/summary-lab07.txt`:

    Товарів у наявності: 6
    Категорії: Екрани, Комп'ютери, Мобільні пристрої, Периферія
    Вартість запасу за категоріями:
      Екрани: 57600.00
      Комп'ютери: 525007.50
      Мобільні пристрої: 474999.75
      Периферія: 59238.00
    Найбільша вартість запасу товару: Ноутбук ASUS — 525007.50
    Найбільша вартість запасу категорії: Комп'ютери — 525007.50
    Показники:
      Загальний залишок, шт.: 209.00
      Загальна вартість запасу, грн: 1116845.25
    
    Гарантійна підтримка:
      Вартість підтримки залишку, грн: 62801.10
      Найдорожча підтримка одиниці: Ноутбук ASUS — 2600.03

Перші 12 рядків збігаються зі звітом ЛР №6 (`reports/summary.txt`), далі йде новий блок. «Вартість підтримки залишку» — сума `support_cost() * stock` для товарів у наявності.

## Помилки та коди завершення

Помилка CSV або значення — `DataError` із номером рядка (заголовок — 1, перший запис — 2) і першопричиною (`raise ... from`), наприклад `Рядок 3: поле stock не може бути від'ємним`; повідомлення з властивості моделі loader доповнює номером рядка. Код `0` — успіх, `2` — очікувана помилка даних (stderr, українською, UTF-8).

## Команди

Середовище та встановлення (Windows PowerShell; за потреби спершу `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`):

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -e ".[dev]"

Перевірки та запуск:

    python -m pytest
    ruff check .
    ruff format --check .
    python -m kzp_lab07.cli data/input.csv reports/summary-lab07.txt
    kzp-lab07 data/input.csv reports/summary-lab07.txt

Wheel і встановлення в окреме чисте середовище (без dev-залежностей):

    python -m build --wheel
    python -m venv .venv-wheel
    .venv-wheel\Scripts\python -m pip install --no-deps dist\kzp_lab07-7.0.0-py3-none-any.whl
    .venv-wheel\Scripts\python -m kzp_lab07.cli data\input.csv reports\wheel-summary-lab07.txt

У macOS та Ubuntu замість `.venv-wheel\Scripts\python` використовується `.venv-wheel/bin/python`.

## Тести

- `test_models.py` — властивості, TypeError і ValueError, формули `support_cost()`, `__str__`, `__repr__`, `__eq__`, `__lt__`, незмінний `dataclass`.
- `test_oop_loader.py` — CSV → об'єкти, вибір підтипу за категорією, помилки з номером рядка й причиною, UTF-8, CRLF.
- `test_oop_analysis.py` — відбір, словник, множина, підсумок; качина типізація (об'єкт поза ієрархією `Product`); відсутність `isinstance`; відсутність мутації.
- `test_oop_reporting.py` — повний текст звіту, порожній вхід, запис UTF-8 з `\n`, `open_report` закриває файл навіть під час винятку.
- `test_oop_cli.py` — коди 0 і 2, повідомлення в stderr, запуск як модуля окремим процесом.
- `test_equivalence.py` — звіт ЛР №7 починається з точного тексту звіту ЛР №6; показники словникової й об'єктної моделей збігаються; обидві відхиляють той самий пошкоджений рядок.
- `test_loader.py`, `test_analysis.py`, `test_reporting.py`, `test_cli.py` — тести ЛР №6 без змін.

## CI

GitHub Actions (`.github/workflows/ci.yml`) на Ubuntu, Windows і macOS запускає `pytest`, `ruff check`, `ruff format --check`, обидва CLI, збирає wheel і завантажує його як артефакт.
