"""Тести об'єктної моделі: властивості, спеціальні методи, підтипи та dataclass."""

import dataclasses

import pytest

from kzp_lab07.models import Laptop, Peripheral, Product, ReportSummary


def make_laptop(price: float = 1000.0, warranty: int = 24, stock: int = 2) -> Laptop:
    """Створює портативний товар для тестів."""
    return Laptop("Ноутбук", "Комп'ютери", price, warranty, stock)


def make_peripheral(price: float = 1000.0, warranty: int = 24, stock: int = 2) -> Peripheral:
    """Створює периферійний товар для тестів."""
    return Peripheral("Миша", "Периферія", price, warranty, stock)


def test_properties_return_constructor_values() -> None:
    """Перевіряє, що властивості повертають значення, передані конструктору."""
    product = Laptop("Смартфон", "Мобільні пристрої", 18999.99, 12, 25)

    assert product.name == "Смартфон"
    assert product.category == "Мобільні пристрої"
    assert product.price == 18999.99
    assert product.warranty == 12
    assert product.stock == 25


def test_name_and_category_are_trimmed() -> None:
    """Перевіряє, що пробіли навколо тексту видаляються."""
    product = Peripheral("  Миша  ", " Периферія ", 850, 12, 40)

    assert product.name == "Миша"
    assert product.category == "Периферія"
    assert product.price == 850.0
    assert isinstance(product.price, float)


@pytest.mark.parametrize("field", ["price", "warranty", "stock"])
def test_setters_reject_negative_values(field: str) -> None:
    """Перевіряє, що від'ємні значення відхиляються в setter-і."""
    product = make_laptop()

    with pytest.raises(ValueError, match=f"поле {field} не може бути від'ємним"):
        setattr(product, field, -1)


@pytest.mark.parametrize("field", ["price", "warranty", "stock"])
def test_setters_accept_zero_boundary(field: str) -> None:
    """Перевіряє граничне значення 0, яке дозволено."""
    product = make_peripheral()

    setattr(product, field, 0)

    assert getattr(product, field) == 0


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_price_rejects_non_finite_values(value: float) -> None:
    """Перевіряє, що NaN і нескінченність не є коректною ціною."""
    product = make_laptop()

    with pytest.raises(ValueError, match="скінченним"):
        product.price = value


@pytest.mark.parametrize("field", ["name", "category"])
def test_text_setters_reject_blank_values(field: str) -> None:
    """Перевіряє, що порожній або пробільний текст відхиляється."""
    product = make_laptop()

    with pytest.raises(ValueError, match=f"поле {field} не може бути порожнім"):
        setattr(product, field, "   ")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", 5),
        ("category", None),
        ("price", "1000"),
        ("price", True),
        ("warranty", 1.5),
        ("stock", "2"),
        ("stock", True),
    ],
)
def test_setters_reject_wrong_types(field: str, value: object) -> None:
    """Перевіряє, що значення неправильного типу дають TypeError."""
    with pytest.raises(TypeError):
        setattr(make_laptop(), field, value)


def test_failed_assignment_keeps_previous_value() -> None:
    """Перевіряє, що після відхиленого присвоєння стан об'єкта не змінюється."""
    product = make_laptop(stock=2)

    with pytest.raises(ValueError):
        product.stock = -5

    assert product.stock == 2


def test_constructor_validates_through_properties() -> None:
    """Перевіряє, що конструктор застосовує ті самі перевірки."""
    with pytest.raises(ValueError, match="поле name"):
        Laptop("", "Комп'ютери", 1.0, 1, 1)
    with pytest.raises(ValueError, match="поле price"):
        Peripheral("Миша", "Периферія", -1.0, 1, 1)


def test_battery_reserve_default_and_validation() -> None:
    """Перевіряє значення за замовчуванням і межі резерву акумулятора."""
    laptop = make_laptop()

    assert laptop.battery_reserve == 250.0
    laptop.battery_reserve = 0
    assert laptop.battery_reserve == 0.0
    with pytest.raises(ValueError, match="battery_reserve"):
        laptop.battery_reserve = -1


@pytest.mark.parametrize("value", [0, -0.1, 1.01])
def test_max_share_rejects_values_outside_zero_one(value: float) -> None:
    """Перевіряє межі частки: 0 не включно, 1 включно."""
    with pytest.raises(ValueError, match="max_share"):
        Peripheral("Миша", "Периферія", 1.0, 1, 1, max_share=value)


def test_max_share_accepts_one_and_small_positive() -> None:
    """Перевіряє допустимі граничні значення частки."""
    assert Peripheral("М", "П", 1.0, 1, 1, max_share=1).max_share == 1.0
    assert Peripheral("М", "П", 1.0, 1, 1, max_share=0.001).max_share == 0.001


def test_laptop_support_cost_formula() -> None:
    """Перевіряє формулу портативного товару: 3 % ціни за рік плюс резерв за повний рік."""
    assert make_laptop(price=35000.50, warranty=24).support_cost() == pytest.approx(2600.03)
    assert make_laptop(price=18999.99, warranty=12).support_cost() == pytest.approx(819.9997)


def test_laptop_partial_year_has_no_battery_reserve() -> None:
    """Перевіряє, що неповний рік не додає резерву: 6 місяців — лише 1,5 % ціни."""
    assert make_laptop(price=1000.0, warranty=6).support_cost() == pytest.approx(15.0)


def test_laptop_support_cost_uses_custom_battery_reserve() -> None:
    """Перевіряє власний резерв акумулятора: 60 + 100 × 2."""
    laptop = Laptop("Ноутбук", "Комп'ютери", 1000.0, 24, 1, battery_reserve=100.0)

    assert laptop.support_cost() == pytest.approx(260.0)


def test_peripheral_support_cost_formula_and_cap() -> None:
    """Перевіряє формулу периферії та стелю 10 % ціни."""
    assert make_peripheral(price=850.0, warranty=12).support_cost() == pytest.approx(12.75)
    # 8 років дали б 120 грн (12 %), але стеля становить 100 грн (10 %).
    assert make_peripheral(price=1000.0, warranty=96).support_cost() == pytest.approx(100.0)


def test_peripheral_support_cost_uses_custom_share() -> None:
    """Перевіряє власну межу частки ціни."""
    peripheral = Peripheral("Миша", "Периферія", 1000.0, 96, 1, max_share=0.05)

    assert peripheral.support_cost() == pytest.approx(50.0)


def test_zero_warranty_or_price_costs_nothing_for_peripheral_and_laptop() -> None:
    """Перевіряє нульові граничні значення гарантії та ціни."""
    assert make_laptop(warranty=0).support_cost() == 0.0
    assert make_peripheral(warranty=0).support_cost() == 0.0
    assert make_peripheral(price=0.0).support_cost() == 0.0
    assert make_laptop(price=0.0, warranty=24).support_cost() == pytest.approx(500.0)


def test_subtypes_have_different_costs_for_same_inputs() -> None:
    """Перевіряє, що однакові дані дають різну підтримку в різних підтипах."""
    assert make_laptop().support_cost() != make_peripheral().support_cost()


def test_base_product_does_not_implement_support_cost() -> None:
    """Перевіряє, що базовий клас лише оголошує операцію."""
    product = Product("Товар", "Категорія", 1.0, 1, 1)

    with pytest.raises(NotImplementedError):
        product.support_cost()


def test_str_is_short_and_for_readers() -> None:
    """Перевіряє __str__."""
    product = Laptop("Смартфон", "Мобільні пристрої", 18999.99, 12, 25)

    assert str(product) == "Смартфон (Мобільні пристрої): 25 шт. по 18999.99 грн"


def test_repr_contains_class_name_and_all_fields() -> None:
    """Перевіряє __repr__ для обох підтипів, включно з власними полями."""
    assert repr(Peripheral("Миша", "Периферія", 850.0, 12, 40)) == (
        "Peripheral(name='Миша', category='Периферія', price=850.0, warranty=12, stock=40, "
        "max_share=0.1)"
    )
    assert repr(Laptop("Смартфон", "Мобільні пристрої", 1.5, 12, 3)) == (
        "Laptop(name='Смартфон', category='Мобільні пристрої', price=1.5, warranty=12, "
        "stock=3, battery_reserve=250.0)"
    )


def test_equal_objects_of_same_type_and_state() -> None:
    """Перевіряє рівність за повним станом."""
    first = make_laptop(stock=5)
    second = make_laptop(stock=5)

    assert first == second
    assert first is not second
    assert first != make_laptop(stock=6)
    assert first != Laptop("Ноутбук", "Комп'ютери", 1000.0, 24, 5, battery_reserve=100.0)


def test_equal_fields_of_different_subtypes_are_not_equal() -> None:
    """Перевіряє, що однакові поля в різних підтипах не роблять об'єкти рівними."""
    laptop = Laptop("Pro", "Категорія", 100.0, 12, 1)
    peripheral = Peripheral("Pro", "Категорія", 100.0, 12, 1)

    assert laptop != peripheral
    assert peripheral != laptop


def test_same_state_in_different_subtypes_is_not_equal() -> None:
    """Перевіряє, що рівність враховує конкретний підтип навіть за однакового стану."""

    class First(Product):
        """Перший підтип без власного стану."""

    class Second(Product):
        """Другий підтип без власного стану."""

    assert First("Товар", "Категорія", 1.0, 1, 1) == First("Товар", "Категорія", 1.0, 1, 1)
    assert First("Товар", "Категорія", 1.0, 1, 1) != Second("Товар", "Категорія", 1.0, 1, 1)


def test_equality_with_other_type_returns_not_implemented() -> None:
    """Перевіряє, що __eq__ повертає NotImplemented для несумісного типу."""
    product = make_laptop()

    assert product.__eq__("Ноутбук") is NotImplemented
    assert product != "Ноутбук"
    assert product != 5


def test_objects_are_not_hashable_because_they_are_mutable() -> None:
    """Перевіряє, що змінюваний об'єкт із власним __eq__ не є хешованим."""
    with pytest.raises(TypeError):
        hash(make_laptop())


def test_sorted_orders_by_name_then_category() -> None:
    """Перевіряє впорядкування через __lt__: за назвою, потім за категорією."""
    items = [
        Peripheral("Миша", "Периферія", 1.0, 1, 1),
        Laptop("Ноутбук", "Комп'ютери", 1.0, 1, 1),
        Peripheral("Миша", "Екрани", 1.0, 1, 1),
    ]

    ordered = sorted(items)

    assert [(item.name, item.category) for item in ordered] == [
        ("Миша", "Екрани"),
        ("Миша", "Периферія"),
        ("Ноутбук", "Комп'ютери"),
    ]


def test_ordering_with_other_type_is_not_supported() -> None:
    """Перевіряє, що порівняння з несумісним типом дає TypeError."""
    with pytest.raises(TypeError):
        _ = make_laptop() < 5


def make_summary_value() -> ReportSummary:
    """Створює підсумок для тестів dataclass."""
    return ReportSummary(
        count=2,
        total_stock=10,
        total_stock_value=100.0,
        total_support_cost=5.0,
        categories=("А", "Б"),
        stock_value_by_category=(("А", 60.0), ("Б", 40.0)),
        largest_item=("Товар", 60.0),
        largest_category=("А", 60.0),
        costliest_support=("Товар", 2.5),
    )


def test_summary_is_immutable() -> None:
    """Перевіряє незмінність frozen dataclass."""
    summary = make_summary_value()

    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.count = 3  # type: ignore[misc]


def test_summary_equality_and_hash_follow_fields() -> None:
    """Перевіряє рівність і хеш dataclass за всіма полями."""
    first = make_summary_value()
    second = make_summary_value()

    assert first == second
    assert hash(first) == hash(second)
    assert first != dataclasses.replace(second, count=3)
    assert len({first, second}) == 1


def test_summary_repr_is_generated_by_dataclass() -> None:
    """Перевіряє, що dataclass сам створює діагностичний __repr__."""
    assert repr(make_summary_value()).startswith("ReportSummary(count=2, total_stock=10,")
