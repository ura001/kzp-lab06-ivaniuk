"""Обчислення над типізованими записами товарів.

Модуль не відкриває файлів і не форматує текст: функції повертають дані.
"""

from collections.abc import Iterable

METRICS = ("price", "warranty", "stock", "stock_value")


def stock_value(record: dict[str, object]) -> float:
    """Повертає вартість запасу товару: ціна, помножена на залишок."""
    return float(record["price"]) * int(record["stock"])


def in_stock(
    records: Iterable[dict[str, object]], minimum_stock: int = 1
) -> list[dict[str, object]]:
    """Повертає товари із залишком не меншим за minimum_stock (типово stock > 0)."""
    return [record for record in records if int(record["stock"]) >= minimum_stock]


def unique_categories(records: Iterable[dict[str, object]]) -> set[str]:
    """Повертає множину унікальних категорій без гарантії порядку."""
    return {str(record["category"]) for record in records}


def stock_value_by_category(records: Iterable[dict[str, object]]) -> dict[str, float]:
    """Обчислює вартість запасу за категоріями у стабільному (алфавітному) порядку.

    Порожній список дає порожній словник, а категорія без записів не створюється.
    """
    items = list(records)
    return {
        category: sum(stock_value(record) for record in items if record["category"] == category)
        for category in sorted(unique_categories(items))
    }


def most_valuable(records: Iterable[dict[str, object]]) -> dict[str, object] | None:
    """Повертає товар із найбільшою вартістю запасу; за рівності — перший у вхідному порядку."""
    return max(records, key=stock_value, default=None)


def largest_category(totals: dict[str, float]) -> tuple[str, float] | None:
    """Повертає категорію з найбільшою вартістю запасу; за рівності — першу за алфавітом."""
    if not totals:
        return None
    return max(sorted(totals.items()), key=lambda item: item[1])


def _metric(record: dict[str, object], metric: str) -> float:
    """Повертає значення метрики одного запису."""
    if metric == "stock_value":
        return stock_value(record)
    return float(record[metric])


def make_summary(
    records: list[dict[str, object]],
    *metrics: str,
    minimum_stock: int = 1,
    **labels: str,
) -> dict[str, object]:
    """Формує підсумок для товарів із достатнім залишком і сумує довільні метрики.

    metrics — назви метрик із METRICS, minimum_stock — мінімальний залишок (типово 1),
    labels — підписи метрик для звіту (ключ — назва метрики). Невідома метрика або підпис
    до метрики, яку не запитано, дають ValueError. Якщо відбір порожній, сума кожної
    запитаної метрики дорівнює 0.0.
    """
    unknown = [metric for metric in metrics if metric not in METRICS]
    if unknown:
        raise ValueError(f"Невідома метрика: {', '.join(unknown)}")
    orphans = [label for label in labels if label not in metrics]
    if orphans:
        raise ValueError(f"Підпис для метрики, яку не запитано: {', '.join(orphans)}")

    # Фільтр застосовується один раз, після чого всі обчислення використовують selected.
    selected = in_stock(records, minimum_stock)
    totals = stock_value_by_category(selected)
    top = most_valuable(selected)
    return {
        "count": len(selected),
        "categories": unique_categories(selected),
        "stock_value_by_category": totals,
        "largest_item": None if top is None else (str(top["name"]), stock_value(top)),
        "largest_category": largest_category(totals),
        "metrics": {
            labels.get(metric, metric): sum(_metric(record, metric) for record in selected)
            for metric in metrics
        },
    }
