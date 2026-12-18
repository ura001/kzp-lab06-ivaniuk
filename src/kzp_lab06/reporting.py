"""Формування та запис текстового звіту.

Модуль не читає CSV: він отримує підсумок від analysis і повертає або записує текст.
"""

from pathlib import Path

from .errors import DataError


def format_report(summary: dict[str, object]) -> str:
    """Форматує підсумок у детермінований текстовий звіт.

    Категорії впорядковуються за алфавітом, числа форматуються з двома знаками після крапки.
    """
    totals: dict[str, float] = summary["stock_value_by_category"]
    categories = sorted(summary["categories"])
    lines = [
        f"Товарів у наявності: {summary['count']}",
        "Категорії: " + (", ".join(categories) if categories else "немає"),
    ]

    if totals:
        lines.append("Вартість запасу за категоріями:")
        lines.extend(f"  {category}: {totals[category]:.2f}" for category in sorted(totals))
    else:
        lines.append("Вартість запасу за категоріями: немає даних")

    item = summary["largest_item"]
    if item is None:
        lines.append("Найбільша вартість запасу товару: немає даних")
    else:
        lines.append(f"Найбільша вартість запасу товару: {item[0]} — {item[1]:.2f}")

    largest = summary["largest_category"]
    if largest is None:
        lines.append("Найбільша вартість запасу категорії: немає даних")
    else:
        lines.append(f"Найбільша вартість запасу категорії: {largest[0]} — {largest[1]:.2f}")

    metrics: dict[str, float] = summary["metrics"]
    if metrics:
        lines.append("Показники:")
        lines.extend(f"  {label}: {value:.2f}" for label, value in metrics.items())
    return "\n".join(lines) + "\n"


def write_report(path: Path, text: str) -> None:
    """Створює каталог і записує звіт у файл UTF-8 з роздільником рядків \\n."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # with гарантує закриття файла навіть у разі помилки запису.
        with path.open("w", encoding="utf-8", newline="\n") as target:
            target.write(text)
    except OSError as error:
        raise DataError(f"Не вдалося записати звіт: {path}") from error
