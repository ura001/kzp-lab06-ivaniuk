"""Обчислення над товарами через спільний протокол StockItem.

Модуль не відкриває файлів, не форматує текст і не перевіряє клас об'єктів: різні формули
підтримки приховані в підтипах, а тут викликається лише support_cost().
"""

from collections.abc import Iterable
from typing import TypeVar

from .models import ReportSummary, StockItem

Item = TypeVar("Item", bound=StockItem)


def stock_value(item: StockItem) -> float:
    """Повертає вартість запасу товару: ціна, помножена на залишок."""
    return item.price * item.stock


def in_stock(items: Iterable[Item], minimum_stock: int = 1) -> list[Item]:
    """Повертає товари із залишком не меншим за minimum_stock (типово stock > 0)."""
    return [item for item in items if item.stock >= minimum_stock]


def unique_categories(items: Iterable[StockItem]) -> set[str]:
    """Повертає множину унікальних категорій без гарантії порядку."""
    return {item.category for item in items}


def stock_value_by_category(items: Iterable[StockItem]) -> dict[str, float]:
    """Обчислює вартість запасу за категоріями в алфавітному порядку ключів."""
    items = list(items)
    return {
        category: sum(stock_value(item) for item in items if item.category == category)
        for category in sorted(unique_categories(items))
    }


def total_support_cost(items: Iterable[StockItem]) -> float:
    """Обчислює вартість гарантійної підтримки всього залишку: support_cost() × stock."""
    return float(sum(item.support_cost() * item.stock for item in items))


def most_valuable(items: Iterable[Item]) -> Item | None:
    """Повертає товар із найбільшою вартістю запасу; за рівності — перший у вхідному порядку."""
    return max(items, key=stock_value, default=None)


def costliest_support(items: Iterable[Item]) -> Item | None:
    """Повертає товар із найдорожчою підтримкою однієї одиниці; за рівності — перший."""
    return max(items, key=lambda item: item.support_cost(), default=None)


def largest_category(totals: dict[str, float]) -> tuple[str, float] | None:
    """Повертає категорію з найбільшою вартістю запасу; за рівності — першу за алфавітом."""
    if not totals:
        return None
    return max(sorted(totals.items()), key=lambda entry: entry[1])


def rank_by_stock_value(items: Iterable[Item]) -> list[Item]:
    """Впорядковує товари за вартістю запасу за спаданням, а за рівності — за назвою."""
    return sorted(items, key=lambda item: (-stock_value(item), item.name))


def make_summary(items: Iterable[StockItem], minimum_stock: int = 1) -> ReportSummary:
    """Формує незмінний підсумок для товарів із залишком не меншим за minimum_stock."""
    selected = in_stock(items, minimum_stock)
    totals = stock_value_by_category(selected)
    top_item = most_valuable(selected)
    top_support = costliest_support(selected)
    return ReportSummary(
        count=len(selected),
        total_stock=sum(item.stock for item in selected),
        total_stock_value=float(sum(stock_value(item) for item in selected)),
        total_support_cost=total_support_cost(selected),
        categories=tuple(sorted(unique_categories(selected))),
        stock_value_by_category=tuple(totals.items()),
        largest_item=None if top_item is None else (top_item.name, stock_value(top_item)),
        largest_category=largest_category(totals),
        costliest_support=(
            None if top_support is None else (top_support.name, top_support.support_cost())
        ),
    )
