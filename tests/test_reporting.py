"""Тести формування та запису звіту."""

from pathlib import Path

import pytest

from kzp_lab06.analysis import make_summary
from kzp_lab06.errors import DataError
from kzp_lab06.reporting import format_report, write_report

RECORDS = [
    {"name": "Миша", "category": "Периферія", "price": 10.0, "warranty": 12, "stock": 3},
    {"name": "Ноутбук", "category": "Комп'ютери", "price": 1000.0, "warranty": 24, "stock": 2},
    {"name": "Клавіатура", "category": "Периферія", "price": 20.0, "warranty": 12, "stock": 0},
]

EXPECTED = (
    "Товарів у наявності: 2\n"
    "Категорії: Комп'ютери, Периферія\n"
    "Вартість запасу за категоріями:\n"
    "  Комп'ютери: 2000.00\n"
    "  Периферія: 30.00\n"
    "Найбільша вартість запасу товару: Ноутбук — 2000.00\n"
    "Найбільша вартість запасу категорії: Комп'ютери — 2000.00\n"
    "Показники:\n"
    "  Залишок: 5.00\n"
)


def test_format_report_has_exact_deterministic_text() -> None:
    """Перевіряє повний текст звіту."""
    summary = make_summary(RECORDS, "stock", stock="Залишок")

    assert format_report(summary) == EXPECTED


def test_format_report_does_not_depend_on_input_order() -> None:
    """Перевіряє, що порядок вхідних записів не змінює текст звіту."""
    forward = format_report(make_summary(RECORDS, "stock", stock="Залишок"))
    backward = format_report(make_summary(list(reversed(RECORDS)), "stock", stock="Залишок"))

    assert forward == backward


def test_format_report_of_empty_selection_explains_missing_data() -> None:
    """Перевіряє явний текст для порожнього відбору."""
    text = format_report(make_summary([], "stock", stock="Залишок"))

    assert text == (
        "Товарів у наявності: 0\n"
        "Категорії: немає\n"
        "Вартість запасу за категоріями: немає даних\n"
        "Найбільша вартість запасу товару: немає даних\n"
        "Найбільша вартість запасу категорії: немає даних\n"
        "Показники:\n"
        "  Залишок: 0.00\n"
    )


def test_format_report_ends_with_single_newline() -> None:
    """Перевіряє, що звіт закінчується одним переносом рядка."""
    text = format_report(make_summary(RECORDS))

    assert text.endswith("\n")
    assert not text.endswith("\n\n")


def test_write_report_writes_utf8_with_unix_newlines(tmp_path: Path) -> None:
    """Перевіряє запис UTF-8 звіту з роздільником \\n через тимчасовий каталог."""
    output = tmp_path / "report.txt"

    write_report(output, EXPECTED)

    assert output.read_text(encoding="utf-8") == EXPECTED
    raw = output.read_bytes()
    assert b"\r" not in raw
    assert "Комп'ютери".encode() in raw


def test_write_report_creates_missing_directory(tmp_path: Path) -> None:
    """Перевіряє створення каталогу для вихідного файла."""
    output = tmp_path / "nested" / "reports" / "summary.txt"

    write_report(output, "Готово\n")

    assert output.read_text(encoding="utf-8") == "Готово\n"


def test_write_report_overwrites_existing_file(tmp_path: Path) -> None:
    """Перевіряє, що довший старий звіт повністю замінюється коротшим."""
    output = tmp_path / "report.txt"
    write_report(output, "довгий старий звіт\n")

    write_report(output, "новий\n")

    assert output.read_text(encoding="utf-8") == "новий\n"


def test_write_report_to_directory_is_data_error_with_cause(tmp_path: Path) -> None:
    """Перевіряє помилку запису та збереження першопричини."""
    with pytest.raises(DataError, match="Не вдалося записати") as info:
        write_report(tmp_path, "текст\n")

    assert isinstance(info.value.__cause__, OSError)
