"""Об'єктна модель магазину техніки: сутності, незмінний підсумок і протокол.

Модуль не читає файлів і не формує звіт: він описує стан, правила та поведінку об'єктів.
"""

import math
from dataclasses import dataclass
from typing import Protocol


class StockItem(Protocol):
    """Описує протокол товару, з яким працює analysis (качина типізація).

    Функції аналізу викликають лише ці властивості та метод і не перевіряють клас об'єкта,
    тому будь-який об'єкт із такою поведінкою підходить, а новий підтип не потребує змін.
    """

    @property
    def name(self) -> str:
        """Повертає назву товару."""
        ...

    @property
    def category(self) -> str:
        """Повертає категорію товару."""
        ...

    @property
    def price(self) -> float:
        """Повертає ціну товару."""
        ...

    @property
    def stock(self) -> int:
        """Повертає залишок на складі."""
        ...

    def support_cost(self) -> float:
        """Повертає вартість гарантійної підтримки однієї одиниці товару."""
        ...


def _checked_text(value: object, field: str) -> str:
    """Повертає непорожній текст без пробілів по краях або кидає помилку."""
    if not isinstance(value, str):
        raise TypeError(f"поле {field} має бути рядком")
    text = value.strip()
    if not text:
        raise ValueError(f"поле {field} не може бути порожнім")
    return text


def _checked_int(value: object, field: str) -> int:
    """Повертає невід'ємне ціле число або кидає помилку."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"поле {field} має бути цілим числом")
    if value < 0:
        raise ValueError(f"поле {field} не може бути від'ємним")
    return value


def _checked_number(value: object, field: str) -> float:
    """Повертає скінченне невід'ємне число або кидає помилку."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError(f"поле {field} має бути числом")
    if not math.isfinite(value):
        raise ValueError(f"поле {field} має бути скінченним числом")
    if value < 0:
        raise ValueError(f"поле {field} не може бути від'ємним")
    return float(value)


class Product:
    """Базовий товар зі спільним станом, перевіреним у властивостях.

    Об'єкт змінюваний (поля можна присвоювати), тому він не є хешованим: клас визначає
    __eq__ за повним станом, і Python вимикає __hash__.
    """

    def __init__(self, name: str, category: str, price: float, warranty: int, stock: int) -> None:
        """Створює товар; кожне значення проходить перевірку у своїй властивості."""
        self.name = name
        self.category = category
        self.price = price
        self.warranty = warranty
        self.stock = stock

    @property
    def name(self) -> str:
        """Повертає назву товару."""
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        """Встановлює непорожню назву."""
        self._name = _checked_text(value, "name")

    @property
    def category(self) -> str:
        """Повертає категорію товару."""
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        """Встановлює непорожню категорію."""
        self._category = _checked_text(value, "category")

    @property
    def price(self) -> float:
        """Повертає ціну товару в гривнях."""
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        """Встановлює скінченну невід'ємну ціну."""
        # Внутрішнє поле не викликає setter повторно й не створює рекурсію.
        self._price = _checked_number(value, "price")

    @property
    def warranty(self) -> int:
        """Повертає гарантію в місяцях."""
        return self._warranty

    @warranty.setter
    def warranty(self, value: int) -> None:
        """Встановлює невід'ємну гарантію в місяцях."""
        self._warranty = _checked_int(value, "warranty")

    @property
    def stock(self) -> int:
        """Повертає залишок на складі."""
        return self._stock

    @stock.setter
    def stock(self, value: int) -> None:
        """Встановлює невід'ємний залишок."""
        self._stock = _checked_int(value, "stock")

    def support_cost(self) -> float:
        """Оголошує операцію підтримки за гарантією, яку реалізують підтипи."""
        raise NotImplementedError

    def _fields(self) -> tuple[tuple[str, object], ...]:
        """Повертає пари «поле — значення» для repr; підтипи доповнюють їх."""
        return (
            ("name", self.name),
            ("category", self.category),
            ("price", self.price),
            ("warranty", self.warranty),
            ("stock", self.stock),
        )

    def __str__(self) -> str:
        """Повертає коротке подання товару для читача."""
        return f"{self.name} ({self.category}): {self.stock} шт. по {self.price:.2f} грн"

    def __repr__(self) -> str:
        """Повертає діагностичне подання з назвою класу й усіма полями."""
        parts = ", ".join(f"{field}={value!r}" for field, value in self._fields())
        return f"{type(self).__name__}({parts})"

    def __eq__(self, other: object) -> bool:
        """Порівнює товари одного конкретного підтипу за повним станом."""
        if not isinstance(other, Product):
            return NotImplemented
        return type(self) is type(other) and self.__dict__ == other.__dict__

    def __lt__(self, other: object) -> bool:
        """Впорядковує товари за назвою, а за рівності — за категорією."""
        if not isinstance(other, Product):
            return NotImplemented
        return (self.name, self.category) < (other.name, other.category)


class Laptop(Product):
    """Портативна техніка з акумулятором: підтримка включає резерв на акумулятор."""

    YEARLY_RATE = 0.03
    MONTHS_IN_YEAR = 12

    def __init__(
        self,
        name: str,
        category: str,
        price: float,
        warranty: int,
        stock: int,
        battery_reserve: float = 250.0,
    ) -> None:
        """Створює портативний товар із резервом на акумулятор (грн за повний рік гарантії)."""
        super().__init__(name, category, price, warranty, stock)
        self.battery_reserve = battery_reserve

    @property
    def battery_reserve(self) -> float:
        """Повертає резерв на акумулятор за кожен повний рік гарантії."""
        return self._battery_reserve

    @battery_reserve.setter
    def battery_reserve(self, value: float) -> None:
        """Встановлює скінченний невід'ємний резерв."""
        self._battery_reserve = _checked_number(value, "battery_reserve")

    def support_cost(self) -> float:
        """Обчислює підтримку одиниці: 3 % ціни за рік плюс резерв за кожен повний рік."""
        years = self.warranty / self.MONTHS_IN_YEAR
        full_years = self.warranty // self.MONTHS_IN_YEAR
        return self.price * self.YEARLY_RATE * years + self.battery_reserve * full_years

    def _fields(self) -> tuple[tuple[str, object], ...]:
        """Доповнює спільні поля резервом на акумулятор."""
        return (*super()._fields(), ("battery_reserve", self.battery_reserve))


class Peripheral(Product):
    """Периферія й аксесуари: підтримка обмежена часткою від ціни товару."""

    YEARLY_RATE = 0.015
    MONTHS_IN_YEAR = 12

    def __init__(
        self,
        name: str,
        category: str,
        price: float,
        warranty: int,
        stock: int,
        max_share: float = 0.10,
    ) -> None:
        """Створює периферійний товар із межею підтримки як часткою ціни (0 < частка <= 1)."""
        super().__init__(name, category, price, warranty, stock)
        self.max_share = max_share

    @property
    def max_share(self) -> float:
        """Повертає найбільшу частку ціни, яку може становити підтримка."""
        return self._max_share

    @max_share.setter
    def max_share(self, value: float) -> None:
        """Встановлює частку в межах від 0 (не включно) до 1."""
        share = _checked_number(value, "max_share")
        if not 0 < share <= 1:
            raise ValueError("поле max_share має бути в межах від 0 (не включно) до 1")
        self._max_share = share

    def support_cost(self) -> float:
        """Обчислює підтримку одиниці: 1,5 % ціни за рік, але не більше заданої частки ціни."""
        yearly = self.price * self.YEARLY_RATE * (self.warranty / self.MONTHS_IN_YEAR)
        return min(yearly, self.price * self.max_share)

    def _fields(self) -> tuple[tuple[str, object], ...]:
        """Доповнює спільні поля межею підтримки."""
        return (*super()._fields(), ("max_share", self.max_share))


@dataclass(frozen=True)
class ReportSummary:
    """Незмінний підсумок складу: кількість, вартість запасу та вартість підтримки.

    Усі колекції — кортежі, тому підсумок не можна змінити ні присвоєнням, ні через вкладені
    структури; рівність і хеш створюються автоматично за всіма полями.
    """

    count: int
    total_stock: int
    total_stock_value: float
    total_support_cost: float
    categories: tuple[str, ...]
    stock_value_by_category: tuple[tuple[str, float], ...]
    largest_item: tuple[str, float] | None
    largest_category: tuple[str, float] | None
    costliest_support: tuple[str, float] | None
