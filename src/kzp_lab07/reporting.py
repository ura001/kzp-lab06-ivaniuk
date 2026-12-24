"""Формування та запис текстового звіту.

Перша частина тексту збігається зі звітом ЛР №6, друга (гарантійна підтримка) дописується
в кінець, тому попередній формат звіту не змінюється.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO

from .errors import DataError
from .models import ReportSummary


def format_report(summary: ReportSummary) -> str:
    """Форматує підсумок у детермінований текстовий звіт.

    Категорії йдуть за алфавітом, числа форматуються з двома знаками після крапки.
    """
    lines = [
        f"Товарів у наявності: {summary.count}",
        "Категорії: " + (", ".join(summary.categories) if summary.categories else "немає"),
    ]

    if summary.stock_value_by_category:
        lines.append("Вартість запасу за категоріями:")
        lines.extend(
            f"  {category}: {value:.2f}" for category, value in summary.stock_value_by_category
        )
    else:
        lines.append("Вартість запасу за категоріями: немає даних")

    lines.append(_largest_line("Найбільша вартість запасу товару", summary.largest_item))
    lines.append(_largest_line("Найбільша вартість запасу категорії", summary.largest_category))
    lines.extend(
        [
            "Показники:",
            f"  Загальний залишок, шт.: {summary.total_stock:.2f}",
            f"  Загальна вартість запасу, грн: {summary.total_stock_value:.2f}",
            "",
            "Гарантійна підтримка:",
            f"  Вартість підтримки залишку, грн: {summary.total_support_cost:.2f}",
            _largest_line("  Найдорожча підтримка одиниці", summary.costliest_support),
        ]
    )
    return "\n".join(lines) + "\n"


def _largest_line(label: str, entry: tuple[str, float] | None) -> str:
    """Форматує рядок «назва — значення» або текст про відсутність даних."""
    if entry is None:
        return f"{label}: немає даних"
    return f"{label}: {entry[0]} — {entry[1]:.2f}"


@contextmanager
def open_report(path: Path) -> Iterator[TextIO]:
    """Відкриває файл звіту (UTF-8, роздільник рядків \\n) і гарантовано закриває його.

    Каталог створюється за потреби; файл закривається і тоді, коли всередині блоку with
    виникає виняток. Помилки файлової системи перетворюються на DataError.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as target:
            yield target
    except OSError as error:
        raise DataError(f"Не вдалося записати звіт: {path}") from error


def write_report(path: Path, text: str) -> None:
    """Записує текст звіту у файл через контекстний менеджер open_report."""
    with open_report(path) as target:
        target.write(text)
