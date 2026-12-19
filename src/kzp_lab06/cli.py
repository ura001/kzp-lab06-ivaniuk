"""Командний рядок: аргументи, межа помилок і коди завершення.

Код запуску не виконується під час імпорту модуля.
"""

import argparse
import contextlib
import sys
from pathlib import Path

from .analysis import make_summary
from .errors import DataError
from .loader import load_records
from .reporting import format_report, write_report

EXIT_OK = 0
EXIT_DATA_ERROR = 2


def _configure_streams() -> None:
    """Задає UTF-8 для stdout і stderr, бо консоль Windows може мати інше кодування."""
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8")


def _print_data_error(error: DataError) -> None:
    """Виводить зрозуміле повідомлення й першопричину в stderr без traceback."""
    print(f"Помилка даних: {error}", file=sys.stderr)
    cause = error.__cause__
    if cause is not None:
        print(f"Причина: {type(cause).__name__}: {cause}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Читає CSV, будує звіт і записує його; повертає код завершення.

    0 — успіх, 2 — очікувана помилка даних (повідомлення в stderr).
    """
    parser = argparse.ArgumentParser(
        prog="kzp-lab06",
        description="Звіт про залишки товарів магазину техніки з CSV-файлу.",
    )
    parser.add_argument("input_csv", type=Path, help="вхідний CSV-файл (UTF-8)")
    parser.add_argument("output_report", type=Path, help="шлях до текстового звіту")
    args = parser.parse_args(argv)
    _configure_streams()

    try:
        if args.input_csv.resolve() == args.output_report.resolve():
            raise DataError("Вхідний CSV і вихідний звіт мають бути різними файлами")
        records = load_records(args.input_csv)
        summary = make_summary(
            records,
            "stock",
            "stock_value",
            stock="Загальний залишок, шт.",
            stock_value="Загальна вартість запасу, грн",
        )
        write_report(args.output_report, format_report(summary))
    except DataError as error:
        _print_data_error(error)
        return EXIT_DATA_ERROR
    print(f"Звіт записано: {args.output_report}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
