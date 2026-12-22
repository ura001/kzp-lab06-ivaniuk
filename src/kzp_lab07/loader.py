"""Читання CSV-файлу товарів і перетворення рядків на об'єкти Laptop та Peripheral.

Модуль не аналізує дані й не формує звіт. Значення діапазонів перевіряють властивості моделі,
а loader додає до помилки номер рядка.
"""

import csv
from collections.abc import Iterable, Sequence
from pathlib import Path

from .errors import DataError
from .models import Laptop, Peripheral, Product

REQUIRED_FIELDS = ("name", "category", "price", "warranty", "stock")
LAPTOP_CATEGORIES = frozenset({"комп'ютери", "мобільні пристрої"})


def load_products(path: Path) -> list[Product]:
    """Читає CSV-файл (UTF-8) і повертає товари відповідних підтипів."""
    try:
        # newline="" передає керування роздільниками рядків модулю csv.
        with path.open("r", encoding="utf-8", newline="") as source:
            return parse_products(source)
    except UnicodeDecodeError as error:
        raise DataError(f"Файл не є коректним UTF-8: {path}") from error
    except OSError as error:
        raise DataError(f"Не вдалося прочитати файл: {path}") from error


def parse_products(source: Iterable[str]) -> list[Product]:
    """Розбирає рядки CSV (файл або StringIO) і створює об'єкти товарів.

    Заголовок має містити рівно поля REQUIRED_FIELDS. Файл лише із заголовком дає порожній
    список, а повністю порожній вхід вважається помилкою.
    """
    reader = csv.DictReader(source)
    products: list[Product] = []
    try:
        _check_header(reader.fieldnames)
        # Рядок заголовка має номер 1, тому записи нумеруються з 2.
        for row_number, row in enumerate(reader, start=2):
            products.append(build_product(row, row_number))
    except csv.Error as error:
        raise DataError(f"Некоректний формат CSV: {error}") from error
    return products


def build_product(row: dict[str, str], row_number: int) -> Product:
    """Перетворює CSV-рядок на Laptop або Peripheral за категорією товару."""
    if None in row:
        # Зайві значення без заголовка DictReader збирає під ключем None.
        raise DataError(f"Рядок {row_number}: забагато значень, очікується {len(REQUIRED_FIELDS)}")
    name = _text(row, "name", row_number)
    category = _text(row, "category", row_number)
    price = _float(row, "price", row_number)
    warranty = _integer(row, "warranty", row_number)
    stock = _integer(row, "stock", row_number)
    # Підтип обирається один раз, на межі завантаження; далі код працює через спільний протокол.
    factory: type[Product] = Laptop if _normalize(category) in LAPTOP_CATEGORIES else Peripheral
    try:
        return factory(name, category, price, warranty, stock)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: {error}") from error


def _normalize(text: str) -> str:
    """Приводить категорію до порівнюваного вигляду без урахування регістру й виду апострофа."""
    return text.strip().replace("\u2019", "'").replace("\u02bc", "'").casefold()


def _check_header(fieldnames: Sequence[str] | None) -> None:
    """Перевіряє, що заголовок містить усі обов'язкові поля й не містить зайвих."""
    if fieldnames is None:
        raise DataError("Файл порожній: немає рядка заголовка")
    missing = [field for field in REQUIRED_FIELDS if field not in fieldnames]
    extra = [field for field in fieldnames if field not in REQUIRED_FIELDS]
    if missing or extra or len(set(fieldnames)) != len(fieldnames):
        raise DataError(
            "Некоректний заголовок CSV: "
            f"бракує [{', '.join(missing)}], зайві або повторені [{', '.join(extra)}]"
        )


def _text(row: dict[str, str], field: str, row_number: int) -> str:
    """Повертає текстове поле або повідомляє про його відсутність."""
    value = row.get(field)
    if value is None:
        raise DataError(f"Рядок {row_number}: поле {field} відсутнє")
    return value


def _float(row: dict[str, str], field: str, row_number: int) -> float:
    """Перетворює поле на дробове число."""
    text = _text(row, field, row_number)
    try:
        return float(text)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле {field} має бути числом") from error


def _integer(row: dict[str, str], field: str, row_number: int) -> int:
    """Перетворює поле на ціле число."""
    text = _text(row, field, row_number)
    try:
        return int(text)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле {field} має бути цілим числом") from error
