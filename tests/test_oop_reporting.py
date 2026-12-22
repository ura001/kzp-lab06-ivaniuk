"""Тести формування звіту та контекстного менеджера запису."""

from pathlib import Path

import pytest

from kzp_lab07.analysis import make_summary
from kzp_lab07.errors import DataError
from kzp_lab07.models import Laptop, Peripheral
from kzp_lab07.reporting import format_report, open_report, write_report

SAMPLE = [
    Laptop("Ноутбук", "Комп'ютери", 1000.0, 24, 2),
    Laptop("Планшет", "Комп'ютери", 500.0, 12, 0),
    Peripheral("Миша", "Периферія", 10.0, 12, 1),
    Peripheral("Клавіатура", "Периферія", 20.0, 12, 3),
    Peripheral("Монітор", "Екрани", 300.0, 36, 2),
]

EXPECTED = (
    "Товарів у наявності: 4\n"
    "Категорії: Екрани, Комп'ютери, Периферія\n"
    "Вартість запасу за категоріями:\n"
    "  Екрани: 600.00\n"
    "  Комп'ютери: 2000.00\n"
    "  Периферія: 70.00\n"
    "Найбільша вартість запасу товару: Ноутбук — 2000.00\n"
    "Найбільша вартість запасу категорії: Комп'ютери — 2000.00\n"
    "Показники:\n"
    "  Загальний залишок, шт.: 8.00\n"
    "  Загальна вартість запасу, грн: 2670.00\n"
    "\n"
    "Гарантійна підтримка:\n"
    "  Вартість підтримки залишку, грн: 1148.05\n"
    "  Найдорожча підтримка одиниці: Ноутбук — 560.00\n"
)


def test_format_report_has_exact_deterministic_text() -> None:
    """Перевіряє повний текст звіту."""
    assert format_report(make_summary(SAMPLE)) == EXPECTED


def test_format_report_does_not_depend_on_input_order() -> None:
    """Перевіряє, що порядок вхідних об'єктів не змінює текст звіту."""
    assert format_report(make_summary(list(reversed(SAMPLE)))) == EXPECTED


def test_format_report_of_empty_selection_explains_missing_data() -> None:
    """Перевіряє явний текст для порожнього відбору."""
    assert format_report(make_summary([])) == (
        "Товарів у наявності: 0\n"
        "Категорії: немає\n"
        "Вартість запасу за категоріями: немає даних\n"
        "Найбільша вартість запасу товару: немає даних\n"
        "Найбільша вартість запасу категорії: немає даних\n"
        "Показники:\n"
        "  Загальний залишок, шт.: 0.00\n"
        "  Загальна вартість запасу, грн: 0.00\n"
        "\n"
        "Гарантійна підтримка:\n"
        "  Вартість підтримки залишку, грн: 0.00\n"
        "  Найдорожча підтримка одиниці: немає даних\n"
    )


def test_write_report_writes_utf8_with_unix_newlines(tmp_path: Path) -> None:
    """Перевіряє запис UTF-8 з роздільником \\n через тимчасовий каталог."""
    output = tmp_path / "report.txt"

    write_report(output, EXPECTED)

    assert output.read_text(encoding="utf-8") == EXPECTED
    raw = output.read_bytes()
    assert b"\r" not in raw
    assert "Комп'ютери".encode() in raw


def test_write_report_creates_directory_and_overwrites(tmp_path: Path) -> None:
    """Перевіряє створення каталогу та повну заміну довшого старого файла."""
    output = tmp_path / "nested" / "reports" / "summary.txt"
    write_report(output, "довгий старий звіт\n")

    write_report(output, "новий\n")

    assert output.read_text(encoding="utf-8") == "новий\n"


def test_write_report_to_directory_is_data_error_with_cause(tmp_path: Path) -> None:
    """Перевіряє помилку запису та збереження першопричини."""
    with pytest.raises(DataError, match="Не вдалося записати") as info:
        write_report(tmp_path, "текст\n")

    assert isinstance(info.value.__cause__, OSError)


def test_open_report_closes_file_after_normal_exit(tmp_path: Path) -> None:
    """Перевіряє, що файл закрито після виходу з блоку with."""
    output = tmp_path / "report.txt"

    with open_report(output) as target:
        target.write("рядок\n")

    assert target.closed
    assert output.read_text(encoding="utf-8") == "рядок\n"


def test_open_report_closes_file_when_exception_is_raised(tmp_path: Path) -> None:
    """Перевіряє закриття файла під час винятку всередині блоку with."""
    output = tmp_path / "report.txt"
    holder: list[object] = []

    with pytest.raises(RuntimeError, match="збій"):
        with open_report(output) as target:
            holder.append(target)
            target.write("частина\n")
            raise RuntimeError("збій під час запису")

    assert holder[0].closed  # type: ignore[attr-defined]
    assert output.read_text(encoding="utf-8") == "частина\n"
