"""Тести аналізу: протокол StockItem, качина типізація й підсумок."""

import dataclasses
import inspect

import pytest

from kzp_lab07 import analysis
from kzp_lab07.analysis import (
    costliest_support,
    in_stock,
    largest_category,
    make_summary,
    most_valuable,
    rank_by_stock_value,
    stock_value,
    stock_value_by_category,
    total_support_cost,
    unique_categories,
)
from kzp_lab07.models import Laptop, Peripheral, ReportSummary

SAMPLE = [
    Laptop("Ноутбук", "Комп'ютери", 1000.0, 24, 2),
    Laptop("Планшет", "Комп'ютери", 500.0, 12, 0),
    Peripheral("Миша", "Периферія", 10.0, 12, 1),
    Peripheral("Клавіатура", "Периферія", 20.0, 12, 3),
    Peripheral("Монітор", "Екрани", 300.0, 36, 2),
]


class FakeItem:
    """Об'єкт, який не успадковує Product, але має поведінку протоколу StockItem."""

    def __init__(self, name: str, category: str, price: float, stock: int, cost: float) -> None:
        """Створює об'єкт із фіксованою вартістю підтримки."""
        self.name = name
        self.category = category
        self.price = price
        self.stock = stock
        self._cost = cost

    def support_cost(self) -> float:
        """Повертає заздалегідь задану вартість підтримки."""
        return self._cost


def test_analysis_never_checks_concrete_classes() -> None:
    """Перевіряє, що модуль аналізу не містить перевірок типу об'єктів."""
    source = inspect.getsource(analysis)

    assert "isinstance(" not in source
    assert "type(" not in source


def test_stock_value_is_price_times_stock() -> None:
    """Перевіряє вартість запасу одного товару."""
    assert stock_value(SAMPLE[0]) == 2000.0
    assert stock_value(SAMPLE[1]) == 0.0


def test_in_stock_keeps_boundary_one_drops_zero_and_keeps_order() -> None:
    """Перевіряє межу фільтра: залишок 1 проходить, 0 відсікається, порядок зберігається."""
    assert [item.name for item in in_stock(SAMPLE)] == ["Ноутбук", "Миша", "Клавіатура", "Монітор"]


def test_in_stock_minimum_changes_selection_and_can_be_empty() -> None:
    """Перевіряє параметр minimum_stock і порожній результат відбору."""
    assert [item.name for item in in_stock(SAMPLE, minimum_stock=2)] == [
        "Ноутбук",
        "Клавіатура",
        "Монітор",
    ]
    assert in_stock([Peripheral("Миша", "Периферія", 10.0, 12, 0)]) == []


def test_unique_categories_removes_duplicates() -> None:
    """Перевіряє множину унікальних категорій."""
    assert unique_categories(SAMPLE) == {"Комп'ютери", "Периферія", "Екрани"}
    assert unique_categories([]) == set()


def test_stock_value_by_category_is_sorted_and_correct() -> None:
    """Перевіряє суми за категоріями та алфавітний порядок ключів."""
    totals = stock_value_by_category(in_stock(SAMPLE))

    assert totals == {"Екрани": 600.0, "Комп'ютери": 2000.0, "Периферія": 70.0}
    assert list(totals) == ["Екрани", "Комп'ютери", "Периферія"]
    assert list(stock_value_by_category(reversed(SAMPLE))) == ["Екрани", "Комп'ютери", "Периферія"]
    assert stock_value_by_category([]) == {}


def test_total_support_cost_is_polymorphic_and_weighted_by_stock() -> None:
    """Перевіряє суму support_cost() × stock для обох підтипів без перевірки класу."""
    # Ноутбук 560 × 2, Миша 0.15 × 1, Клавіатура 0.30 × 3, Монітор 13.5 × 2.
    assert total_support_cost(in_stock(SAMPLE)) == pytest.approx(1148.05)
    assert total_support_cost([]) == 0.0


def test_analysis_works_with_any_object_that_has_the_protocol() -> None:
    """Перевіряє качину типізацію: об'єкт поза ієрархією Product також підходить."""
    items = [FakeItem("А", "К1", 10.0, 2, 3.0), FakeItem("Б", "К2", 5.0, 0, 9.0), SAMPLE[0]]

    summary = make_summary(items)

    assert summary.count == 2
    assert summary.total_stock_value == 2020.0
    assert summary.total_support_cost == pytest.approx(3.0 * 2 + 560.0 * 2)
    assert costliest_support(items) is SAMPLE[0]


def test_most_valuable_and_costliest_prefer_first_on_tie() -> None:
    """Перевіряє найбільші значення та правило рівності."""
    first = FakeItem("А", "К", 10.0, 2, 4.0)
    second = FakeItem("Б", "К", 20.0, 1, 4.0)

    assert most_valuable([first, second]) is first
    assert costliest_support([first, second]) is first
    assert most_valuable(SAMPLE) is SAMPLE[0]
    assert most_valuable([]) is None
    assert costliest_support([]) is None


def test_largest_category_prefers_alphabetical_on_tie() -> None:
    """Перевіряє вибір категорії з найбільшою вартістю та правило рівності."""
    assert largest_category({"Б": 5.0, "А": 5.0, "В": 1.0}) == ("А", 5.0)
    assert largest_category({}) is None


def test_rank_by_stock_value_orders_descending_then_by_name() -> None:
    """Перевіряє впорядкування через key: вартість за спаданням, потім назва."""
    items = [FakeItem("Б", "К", 10.0, 1, 0.0), FakeItem("А", "К", 5.0, 2, 0.0), SAMPLE[0]]

    assert [item.name for item in rank_by_stock_value(items)] == ["Ноутбук", "А", "Б"]


def test_make_summary_collects_all_values() -> None:
    """Перевіряє підсумок для відібраних товарів."""
    summary = make_summary(SAMPLE)

    assert summary.count == 4
    assert summary.total_stock == 8
    assert summary.total_stock_value == pytest.approx(2670.0)
    assert summary.total_support_cost == pytest.approx(1148.05)
    assert summary.categories == ("Екрани", "Комп'ютери", "Периферія")
    assert summary.stock_value_by_category == (
        ("Екрани", 600.0),
        ("Комп'ютери", 2000.0),
        ("Периферія", 70.0),
    )
    assert summary.largest_item == ("Ноутбук", 2000.0)
    assert summary.largest_category == ("Комп'ютери", 2000.0)
    assert summary.costliest_support == ("Ноутбук", pytest.approx(560.0))


def test_make_summary_of_empty_selection_has_zeros_and_none() -> None:
    """Перевіряє порожній вхід і відбір без товарів."""
    expected = ReportSummary(0, 0, 0.0, 0.0, (), (), None, None, None)

    assert make_summary([]) == expected
    assert make_summary([Peripheral("Миша", "Периферія", 10.0, 12, 0)]) == expected


def test_make_summary_minimum_stock_parameter() -> None:
    """Перевіряє, що minimum_stock змінює відбір."""
    summary = make_summary(SAMPLE, minimum_stock=2)

    assert summary.count == 3
    assert summary.total_stock == 7


def test_summary_is_frozen_dataclass() -> None:
    """Перевіряє, що підсумок не змінюється присвоєнням."""
    summary = make_summary(SAMPLE)

    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.count = 0  # type: ignore[misc]


def test_analysis_does_not_modify_objects_or_list() -> None:
    """Перевіряє, що функції аналізу не змінюють список і стан об'єктів."""
    snapshot = [repr(item) for item in SAMPLE]
    size = len(SAMPLE)

    make_summary(SAMPLE)
    rank_by_stock_value(SAMPLE)
    stock_value_by_category(SAMPLE)

    assert len(SAMPLE) == size
    assert [repr(item) for item in SAMPLE] == snapshot
