"""Об'єктна модель звіту про залишки товарів магазину техніки (Варіант 10)."""

from .analysis import make_summary
from .errors import DataError
from .loader import load_products
from .models import Laptop, Peripheral, Product, ReportSummary

__all__ = [
    "DataError",
    "Laptop",
    "Peripheral",
    "Product",
    "ReportSummary",
    "load_products",
    "make_summary",
]
