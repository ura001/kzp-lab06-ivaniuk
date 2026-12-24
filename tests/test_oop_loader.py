"""Тести loader: CSV → об'єкти Laptop і Peripheral."""

import io
from pathlib import Path

import pytest

from kzp_lab07.errors import DataError
from kzp_lab07.loader import load_products, parse_products
from kzp_lab07.models import Laptop, Peripheral, Product

ROOT = Path(__file__).resolve().parents[1]
HEADER = "name,category,price,warranty,stock\n"


def parse(text: str) -> list[Product]:
    """Розбирає CSV-текст через StringIO."""
    return parse_products(io.StringIO(text, newline=""))


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("Комп'ютери", Laptop),
        ("Мобільні пристрої", Laptop),
        ("Периферія", Peripheral),
        ("Екрани", Peripheral),
        ("Аксесуари", Peripheral),
        ("  КОМП'ЮТЕРИ  ", Laptop),
        ("Комп\u2019ютери", Laptop),
        ("Комп\u02bcютери", Laptop),
    ],
)
def test_category_selects_subtype(category: str, expected: type[Product]) -> None:
    """Перевіряє вибір підтипу за категорією, регістром і видом апострофа."""
    products = parse(HEADER + f'Товар,"{category}",100,12,3\n')

    assert type(products[0]) is expected


def test_parses_valid_rows_to_objects_with_typed_fields() -> None:
    """Перевіряє створення об'єктів з типізованими властивостями."""
    products = parse(HEADER + "Ноутбук,Комп'ютери,35000.50,24,15\nМиша,Периферія,850,12,40\n")

    assert [type(item) for item in products] == [Laptop, Peripheral]
    assert products[0].price == 35000.5
    assert isinstance(products[0].warranty, int)
    assert products[1].stock == 40


def test_text_field_with_comma_and_quote_is_kept() -> None:
    """Перевіряє, що кома й лапки в лапках не розділяють поля."""
    text = HEADER + '"Кабель HDMI, 2 м",Периферія,199.90,6,120\n"Монітор 27"" Dell",Екрани,1,1,1\n'

    products = parse(text)

    assert products[0].name == "Кабель HDMI, 2 м"
    assert products[1].name == 'Монітор 27" Dell'


def test_duplicate_rows_give_equal_but_distinct_objects() -> None:
    """Перевіряє дубльований рядок: об'єкти рівні, але це різні екземпляри."""
    products = parse(HEADER + "Миша,Периферія,850,12,40\nМиша,Периферія,850,12,40\n")

    assert products[0] == products[1]
    assert products[0] is not products[1]


def test_header_only_file_gives_empty_list() -> None:
    """Перевіряє правило: файл лише із заголовком дає порожній список."""
    assert parse(HEADER) == []


def test_completely_empty_text_is_data_error() -> None:
    """Перевіряє правило: повністю порожній вхід є помилкою."""
    with pytest.raises(DataError, match="порожній"):
        parse("")


def test_missing_column_is_reported_by_name() -> None:
    """Перевіряє, що відсутній стовпець називається в повідомленні."""
    with pytest.raises(DataError, match="stock"):
        parse("name,category,price,warranty\nМиша,Периферія,850,12\n")


def test_extra_and_duplicate_header_columns_are_rejected() -> None:
    """Перевіряє зайвий і повторений стовпці."""
    with pytest.raises(DataError, match="color"):
        parse("name,category,price,warranty,stock,color\nМиша,Периферія,850,12,40,red\n")
    with pytest.raises(DataError, match="заголовок"):
        parse("name,category,price,warranty,stock,stock\nМиша,Периферія,850,12,40,1\n")


def test_bad_price_reports_row_field_and_cause() -> None:
    """Перевіряє номер рядка, назву поля та першопричину помилки числа."""
    text = HEADER + "Миша,Периферія,850,12,40\nКлавіатура,Периферія,дорого,12,5\n"

    with pytest.raises(DataError) as info:
        parse(text)

    assert "Рядок 3" in str(info.value)
    assert "поле price має бути числом" in str(info.value)
    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize(
    ("line", "field"),
    [
        ("Миша,Периферія,850,12.5,40", "warranty"),
        ("Миша,Периферія,850,12,багато", "stock"),
        ("Миша,Периферія,850,12,4.0", "stock"),
    ],
)
def test_bad_integer_fields_report_field_name(line: str, field: str) -> None:
    """Перевіряє, що нецілі значення відхиляються з назвою поля."""
    with pytest.raises(DataError, match=f"поле {field} має бути цілим числом"):
        parse(HEADER + line + "\n")


@pytest.mark.parametrize(
    ("line", "field"),
    [
        ("Миша,Периферія,-1,12,40", "price"),
        ("Миша,Периферія,850,-1,40", "warranty"),
        ("Миша,Периферія,850,12,-1", "stock"),
    ],
)
def test_model_validation_errors_get_row_number_and_cause(line: str, field: str) -> None:
    """Перевіряє, що помилку setter-а loader доповнює номером рядка й зберігає причину."""
    with pytest.raises(DataError) as info:
        parse(HEADER + line + "\n")

    assert str(info.value) == f"Рядок 2: поле {field} не може бути від'ємним"
    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_non_finite_price_is_rejected(value: str) -> None:
    """Перевіряє, що NaN і нескінченність не є коректною ціною."""
    with pytest.raises(DataError, match="price"):
        parse(HEADER + f"Миша,Периферія,{value},12,40\n")


def test_missing_and_extra_values_in_row_are_reported() -> None:
    """Перевіряє короткий і довгий рядки."""
    with pytest.raises(DataError, match="Рядок 2: поле stock відсутнє"):
        parse(HEADER + "Миша,Периферія,850,12\n")
    with pytest.raises(DataError, match="Рядок 2: забагато значень"):
        parse(HEADER + "Миша,Периферія,850,12,40,зайве\n")


def test_empty_text_field_is_rejected_by_property() -> None:
    """Перевіряє, що порожню назву відхиляє властивість моделі."""
    with pytest.raises(DataError, match="Рядок 2: поле name не може бути порожнім"):
        parse(HEADER + " ,Периферія,850,12,40\n")


def test_zero_boundary_values_are_accepted() -> None:
    """Перевіряє граничні нульові значення ціни, гарантії та залишку."""
    product = parse(HEADER + "Подарунок,Периферія,0,0,0\n")[0]

    assert (product.price, product.warranty, product.stock) == (0.0, 0, 0)


def test_load_products_reads_utf8_and_crlf_files(tmp_path: Path) -> None:
    """Перевіряє читання UTF-8 файла з кирилицею та роздільниками CRLF."""
    source = tmp_path / "input.csv"
    text = HEADER + "Смартфон,Мобільні пристрої,18999.99,12,25\n"
    source.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))

    products = load_products(source)

    assert products == [Laptop("Смартфон", "Мобільні пристрої", 18999.99, 12, 25)]


def test_loading_does_not_modify_input_file(tmp_path: Path) -> None:
    """Перевіряє, що вхідний файл після читання не змінюється."""
    source = tmp_path / "input.csv"
    source.write_bytes((HEADER + "Миша,Периферія,850,12,40\n").encode("utf-8"))
    before = source.read_bytes()

    load_products(source)

    assert source.read_bytes() == before


def test_missing_file_is_data_error_with_os_error_cause(tmp_path: Path) -> None:
    """Перевіряє помилку відсутнього файла та збереження першопричини."""
    with pytest.raises(DataError, match="Не вдалося прочитати") as info:
        load_products(tmp_path / "absent.csv")

    assert isinstance(info.value.__cause__, OSError)


def test_directory_instead_of_file_is_data_error(tmp_path: Path) -> None:
    """Перевіряє, що шлях до каталогу не є коректним входом."""
    with pytest.raises(DataError):
        load_products(tmp_path)


def test_invalid_utf8_is_data_error_with_decode_cause(tmp_path: Path) -> None:
    """Перевіряє, що неправильне кодування дає DataError із UnicodeDecodeError."""
    source = tmp_path / "latin.csv"
    source.write_bytes(HEADER.encode("utf-8") + b"\xff\xfe,\xff,1,1,1\n")

    with pytest.raises(DataError, match="UTF-8") as info:
        load_products(source)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)


def test_control_csv_gives_both_subtypes() -> None:
    """Перевіряє контрольний data/input.csv: 7 товарів, 3 портативні та 4 периферійні."""
    products = load_products(ROOT / "data" / "input.csv")

    assert len(products) == 7
    assert sum(isinstance(item, Laptop) for item in products) == 3
    assert sum(isinstance(item, Peripheral) for item in products) == 4
