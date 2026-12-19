"""Тести функцій аналізу."""

import pytest

from kzp_lab06.analysis import (
    in_stock,
    largest_category,
    make_summary,
    most_valuable,
    stock_value,
    stock_value_by_category,
    unique_categories,
)


def record(
    name: str, category: str, price: float, stock: int, warranty: int = 12
) -> dict[str, object]:
    """Створює запис товару для тестів."""
    return {
        "name": name,
        "category": category,
        "price": price,
        "warranty": warranty,
        "stock": stock,
    }


RECORDS = [
    record("Ноутбук", "Комп'ютери", 1000.0, 2, 24),
    record("Планшет", "Комп'ютери", 500.0, 0),
    record("Миша", "Периферія", 10.0, 1),
    record("Клавіатура", "Периферія", 20.0, 3),
    record("Монітор", "Екрани", 300.0, 2, 36),
]


def test_stock_value_is_price_times_stock() -> None:
    """Перевіряє обчислення вартості запасу одного товару."""
    assert stock_value(record("Миша", "Периферія", 12.5, 4)) == 50.0
    assert stock_value(record("Миша", "Периферія", 12.5, 0)) == 0.0


def test_in_stock_keeps_boundary_one_and_drops_zero() -> None:
    """Перевіряє межу фільтра: залишок 1 проходить, 0 відсікається, порядок зберігається."""
    names = [item["name"] for item in in_stock(RECORDS)]

    assert names == ["Ноутбук", "Миша", "Клавіатура", "Монітор"]


def test_in_stock_with_zero_minimum_keeps_everything() -> None:
    """Перевіряє параметр minimum_stock зі значенням 0."""
    assert len(in_stock(RECORDS, minimum_stock=0)) == len(RECORDS)


def test_in_stock_can_return_empty_result() -> None:
    """Перевіряє порожній результат відбору, коли всі залишки нульові."""
    assert in_stock([record("Миша", "Периферія", 10.0, 0)]) == []


def test_unique_categories_removes_duplicates() -> None:
    """Перевіряє множину унікальних категорій."""
    assert unique_categories(RECORDS) == {"Комп'ютери", "Периферія", "Екрани"}
    assert unique_categories([]) == set()


def test_stock_value_by_category_is_sorted_and_correct() -> None:
    """Перевіряє суми за категоріями та стабільний порядок ключів."""
    totals = stock_value_by_category(RECORDS)

    assert totals == {"Екрани": 600.0, "Комп'ютери": 2000.0, "Периферія": 70.0}
    assert list(totals) == ["Екрани", "Комп'ютери", "Периферія"]


def test_stock_value_by_category_does_not_depend_on_input_order() -> None:
    """Перевіряє, що порядок вхідних записів не впливає на результат."""
    assert list(stock_value_by_category(reversed(RECORDS))) == ["Екрани", "Комп'ютери", "Периферія"]


def test_stock_value_by_category_of_empty_input_is_empty() -> None:
    """Перевіряє правило: порожній список дає порожній словник."""
    assert stock_value_by_category([]) == {}


def test_most_valuable_returns_first_on_tie_and_none_for_empty() -> None:
    """Перевіряє найбільшу вартість запасу, рівність і порожній вхід."""
    tie = [record("А", "К", 10.0, 2), record("Б", "К", 20.0, 1)]

    assert most_valuable(RECORDS)["name"] == "Ноутбук"
    assert most_valuable(tie)["name"] == "А"
    assert most_valuable([]) is None


def test_largest_category_prefers_alphabetical_on_tie() -> None:
    """Перевіряє вибір категорії з найбільшою вартістю й правило рівності."""
    assert largest_category({"Б": 5.0, "А": 5.0, "В": 1.0}) == ("А", 5.0)
    assert largest_category({}) is None


def test_make_summary_accepts_args_defaults_and_kwargs() -> None:
    """Перевіряє позиційні метрики, типове значення і іменовані підписи."""
    summary = make_summary(
        RECORDS,
        "stock",
        "stock_value",
        stock="Залишок",
        stock_value="Вартість",
    )

    assert summary["count"] == 4
    assert summary["metrics"] == {"Залишок": 8.0, "Вартість": 2670.0}
    assert summary["largest_item"] == ("Ноутбук", 2000.0)
    assert summary["largest_category"] == ("Комп'ютери", 2000.0)


def test_make_summary_without_metrics_or_labels_uses_defaults() -> None:
    """Перевіряє виклик без *args і **kwargs: типовий minimum_stock = 1."""
    summary = make_summary(RECORDS)

    assert summary["count"] == 4
    assert summary["metrics"] == {}


def test_make_summary_uses_metric_name_when_label_is_missing() -> None:
    """Перевіряє, що без підпису ключем лишається назва метрики."""
    summary = make_summary(RECORDS, "warranty")

    assert summary["metrics"] == {"warranty": 24.0 + 12.0 + 12.0 + 36.0}


def test_make_summary_minimum_stock_changes_selection() -> None:
    """Перевіряє, що minimum_stock змінює відбір."""
    summary = make_summary(RECORDS, "stock", minimum_stock=2)

    # Залишки 2 (Ноутбук), 3 (Клавіатура) і 2 (Монітор) проходять; залишок 1 (Миша) відсікається.
    assert summary["count"] == 3
    assert summary["metrics"] == {"stock": 7.0}


def test_make_summary_unknown_metric_is_value_error() -> None:
    """Перевіряє, що невідома метрика відхиляється явною помилкою."""
    with pytest.raises(ValueError, match="Невідома метрика: color"):
        make_summary(RECORDS, "color")


def test_make_summary_label_for_unrequested_metric_is_value_error() -> None:
    """Перевіряє, що підпис до незапитаної метрики відхиляється."""
    with pytest.raises(ValueError, match="Підпис"):
        make_summary(RECORDS, "stock", price="Ціна")


def test_make_summary_of_empty_selection_keeps_metrics_at_zero() -> None:
    """Перевіряє, що порожній відбір дає 0.0, а невідома метрика все одно відхиляється."""
    summary = make_summary([record("Миша", "Периферія", 10.0, 0)], "stock", "stock_value")

    assert summary["count"] == 0
    assert summary["categories"] == set()
    assert summary["stock_value_by_category"] == {}
    assert summary["largest_item"] is None
    assert summary["largest_category"] is None
    assert summary["metrics"] == {"stock": 0.0, "stock_value": 0.0}
    with pytest.raises(ValueError, match="Невідома метрика"):
        make_summary([], "color")


def test_analysis_does_not_modify_input() -> None:
    """Перевіряє, що функції аналізу не змінюють вхідний список і записи."""
    before = [dict(item) for item in RECORDS]
    size = len(RECORDS)

    make_summary(RECORDS, "stock", "stock_value")
    stock_value_by_category(RECORDS)
    in_stock(RECORDS)

    assert len(RECORDS) == size
    assert RECORDS == before
