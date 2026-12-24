"""Порівняння словникової моделі (ЛР №6) з об'єктною (ЛР №7) на одних і тих самих даних."""

from pathlib import Path

import pytest

from kzp_lab06 import analysis as dict_analysis
from kzp_lab06 import loader as dict_loader
from kzp_lab06 import reporting as dict_reporting
from kzp_lab06.errors import DataError as DictDataError
from kzp_lab07 import analysis as oop_analysis
from kzp_lab07 import loader as oop_loader
from kzp_lab07 import reporting as oop_reporting
from kzp_lab07.errors import DataError as OopDataError

ROOT = Path(__file__).resolve().parents[1]
CONTROL_CSV = ROOT / "data" / "input.csv"
LAB6_REPORT = ROOT / "reports" / "summary.txt"
HEADER = "name,category,price,warranty,stock\n"
SUPPORT_BLOCK_START = "\nГарантійна підтримка:\n"


def dictionary_report(path: Path) -> str:
    """Будує звіт ЛР №6 (словники) для CSV-файла."""
    records = dict_loader.load_records(path)
    summary = dict_analysis.make_summary(
        records,
        "stock",
        "stock_value",
        stock="Загальний залишок, шт.",
        stock_value="Загальна вартість запасу, грн",
    )
    return dict_reporting.format_report(summary)


def object_report(path: Path) -> str:
    """Будує звіт ЛР №7 (об'єкти) для того самого CSV-файла."""
    return oop_reporting.format_report(oop_analysis.make_summary(oop_loader.load_products(path)))


def test_object_report_starts_with_unchanged_dictionary_report() -> None:
    """Перевіряє, що звіт ЛР №7 починається з точного тексту звіту ЛР №6."""
    old = dictionary_report(CONTROL_CSV)
    new = object_report(CONTROL_CSV)

    assert new.startswith(old)
    assert new[len(old) :].startswith(SUPPORT_BLOCK_START)


def test_committed_lab6_report_is_prefix_of_committed_lab7_report() -> None:
    """Перевіряє збережені в репозиторії файли звітів обох робіт."""
    old = LAB6_REPORT.read_text(encoding="utf-8")
    new = (ROOT / "reports" / "summary-lab07.txt").read_text(encoding="utf-8")

    assert new.startswith(old)


@pytest.mark.parametrize(
    "rows",
    [
        "",
        "Миша,Периферія,850,12,0\n",
        "Миша,Периферія,850,12,1\n",
        "Ноутбук,Комп'ютери,1000,24,2\nМиша,Периферія,10,12,3\nМиша,Периферія,10,12,3\n",
        '"Кабель HDMI, 2 м",Периферія,199.90,6,120\nМонітор,Екрани,7200,36,8\n',
    ],
)
def test_reports_match_on_edge_inputs(rows: str, tmp_path: Path) -> None:
    """Перевіряє збіг спільної частини звіту на порожніх, граничних і дубльованих даних."""
    source = tmp_path / "input.csv"
    source.write_text(HEADER + rows, encoding="utf-8")

    assert object_report(source).startswith(dictionary_report(source))


def test_numbers_match_between_dictionary_and_object_models() -> None:
    """Перевіряє, що показники словникової та об'єктної моделей збігаються."""
    records = dict_loader.load_records(CONTROL_CSV)
    old = dict_analysis.make_summary(records, "stock", "stock_value", stock="s", stock_value="v")
    new = oop_analysis.make_summary(oop_loader.load_products(CONTROL_CSV))

    assert new.count == old["count"]
    assert new.total_stock == pytest.approx(old["metrics"]["s"])
    assert new.total_stock_value == pytest.approx(old["metrics"]["v"])
    assert dict(new.stock_value_by_category) == pytest.approx(old["stock_value_by_category"])
    assert set(new.categories) == old["categories"]


def test_both_models_reject_the_same_corrupted_row(tmp_path: Path) -> None:
    """Перевіряє, що обидві моделі відхиляють той самий рядок і називають його номер."""
    source = tmp_path / "broken.csv"
    source.write_text(
        HEADER + "Миша,Периферія,850,12,40\nКлавіатура,Периферія,дорого,12,5\n", encoding="utf-8"
    )

    with pytest.raises(DictDataError, match="Рядок 3"):
        dict_loader.load_records(source)
    with pytest.raises(OopDataError, match="Рядок 3"):
        oop_loader.load_products(source)
