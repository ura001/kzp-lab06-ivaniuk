"""Читання CSV-файлу товарів і перетворення рядків на типізовані записи.

Модуль не аналізує дані й не формує звіт: він лише читає та перевіряє вхід.
"""

import csv
import math
from collections.abc import Iterable, Sequence
from pathlib import Path

from .errors import DataError

REQUIRED_FIELDS = ("name", "category", "price", "warranty", "stock")


def load_records(path: Path) -> list[dict[str, object]]:
    """Читає CSV-файл (UTF-8) і повертає перевірені записи товарів."""
    try:
        # newline="" передає керування роздільниками рядків модулю csv.
        with path.open("r", encoding="utf-8", newline="") as source:
            return parse_records(source)
    except UnicodeDecodeError as error:
        raise DataError(f"Файл не є коректним UTF-8: {path}") from error
    except OSError as error:
        raise DataError(f"Не вдалося прочитати файл: {path}") from error


def parse_records(source: Iterable[str]) -> list[dict[str, object]]:
    """Розбирає рядки CSV (файл або StringIO) і перетворює поля на типізовані значення.

    Заголовок має містити рівно поля REQUIRED_FIELDS. Файл лише із заголовком
    дає порожній список, а повністю порожній вхід вважається помилкою.
    """
    reader = csv.DictReader(source)
    records: list[dict[str, object]] = []
    try:
        _check_header(reader.fieldnames)
        # Рядок заголовка має номер 1, тому записи нумеруються з 2.
        for row_number, row in enumerate(reader, start=2):
            records.append(_parse_row(row, row_number))
    except csv.Error as error:
        raise DataError(f"Некоректний формат CSV: {error}") from error
    return records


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


def _parse_row(row: dict[str, str], row_number: int) -> dict[str, object]:
    """Перетворює один рядок CSV на запис і перевіряє значення."""
    if None in row:
        # Зайві значення без заголовка DictReader збирає під ключем None.
        raise DataError(f"Рядок {row_number}: забагато значень, очікується {len(REQUIRED_FIELDS)}")
    return {
        "name": _text(row, "name", row_number),
        "category": _text(row, "category", row_number),
        "price": _price(row, row_number),
        "warranty": _non_negative_int(row, "warranty", row_number),
        "stock": _non_negative_int(row, "stock", row_number),
    }


def _text(row: dict[str, str], field: str, row_number: int) -> str:
    """Повертає непорожнє текстове поле без зайвих пробілів."""
    value = row.get(field)
    if value is None:
        raise DataError(f"Рядок {row_number}: поле {field} відсутнє")
    value = value.strip()
    if not value:
        raise DataError(f"Рядок {row_number}: поле {field} порожнє")
    return value


def _price(row: dict[str, str], row_number: int) -> float:
    """Перетворює поле price на скінченне невід'ємне число."""
    text = _text(row, "price", row_number)
    try:
        # Перетворення виконується на межі входу, щоб analysis працював із числами.
        price = float(text)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле price має бути числом") from error
    if not math.isfinite(price):
        raise DataError(f"Рядок {row_number}: поле price має бути скінченним числом")
    if price < 0:
        raise DataError(f"Рядок {row_number}: поле price не може бути від'ємним")
    return price


def _non_negative_int(row: dict[str, str], field: str, row_number: int) -> int:
    """Перетворює поле на невід'ємне ціле число."""
    text = _text(row, field, row_number)
    try:
        number = int(text)
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: поле {field} має бути цілим числом") from error
    if number < 0:
        raise DataError(f"Рядок {row_number}: поле {field} не може бути від'ємним")
    return number
