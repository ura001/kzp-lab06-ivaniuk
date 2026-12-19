"""Звіт про залишки товарів магазину техніки з CSV (Варіант 10)."""

from .analysis import make_summary
from .errors import DataError
from .loader import load_records

__all__ = ["DataError", "load_records", "make_summary"]
