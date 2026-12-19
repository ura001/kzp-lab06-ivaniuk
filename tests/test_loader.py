"""Тести читання та перетворення CSV."""

import io
from pathlib import Path

import pytest

from kzp_lab06.errors import DataError
from kzp_lab06.loader import load_records, parse_records

HEADER = "name,category,price,warranty,stock\n"


def parse(text: str) -> list[dict[str, object]]:
    """Розбирає CSV-текст через StringIO."""
    return parse_records(io.StringIO(text, newline=""))


def test_parses_valid_rows_to_typed_values() -> None:
    """Перевіряє перетворення текстових полів на числа."""
    records = parse(HEADER + "Ноутбук,Комп'ютери,35000.50,24,15\nМиша,Периферія,850,12,40\n")

    assert records == [
        {
            "name": "Ноутбук",
            "category": "Комп'ютери",
            "price": 35000.5,
            "warranty": 24,
            "stock": 15,
        },
        {"name": "Миша", "category": "Периферія", "price": 850.0, "warranty": 12, "stock": 40},
    ]
    assert isinstance(records[0]["price"], float)
    assert isinstance(records[0]["stock"], int)


def test_text_field_with_comma_and_quote_is_kept() -> None:
    """Перевіряє, що кома й лапки всередині лапок не розділяють поля."""
    text = HEADER + '"Кабель HDMI, 2 м",Периферія,199.90,6,120\n"Монітор 27"" Dell",Екрани,1,1,1\n'

    records = parse(text)

    assert records[0]["name"] == "Кабель HDMI, 2 м"
    assert records[1]["name"] == 'Монітор 27" Dell'


def test_whitespace_around_values_is_trimmed() -> None:
    """Перевіряє, що зайві пробіли навколо значень видаляються."""
    records = parse(HEADER + "  Миша , Периферія , 850.00 , 12 , 40 \n")

    assert records[0] == {
        "name": "Миша",
        "category": "Периферія",
        "price": 850.0,
        "warranty": 12,
        "stock": 40,
    }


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


def test_extra_column_is_rejected() -> None:
    """Перевіряє, що зайвий стовпець у заголовку відхиляється."""
    with pytest.raises(DataError, match="color"):
        parse("name,category,price,warranty,stock,color\nМиша,Периферія,850,12,40,red\n")


def test_duplicate_header_name_is_rejected() -> None:
    """Перевіряє, що повторений стовпець у заголовку відхиляється."""
    with pytest.raises(DataError, match="заголовок"):
        parse("name,category,price,warranty,stock,stock\nМиша,Периферія,850,12,40,1\n")


def test_bad_price_reports_row_field_and_cause() -> None:
    """Перевіряє номер рядка, назву поля та першопричину помилки числа."""
    text = HEADER + "Миша,Периферія,850,12,40\nКлавіатура,Периферія,дорого,12,5\n"

    with pytest.raises(DataError) as info:
        parse(text)

    assert "Рядок 3" in str(info.value)
    assert "price" in str(info.value)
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
    with pytest.raises(DataError, match=f"поле {field}"):
        parse(HEADER + line + "\n")


@pytest.mark.parametrize(
    ("line", "field"),
    [
        ("Миша,Периферія,-1,12,40", "price"),
        ("Миша,Периферія,850,-1,40", "warranty"),
        ("Миша,Периферія,850,12,-1", "stock"),
    ],
)
def test_negative_values_are_rejected(line: str, field: str) -> None:
    """Перевіряє, що від'ємні числа заборонені."""
    with pytest.raises(DataError, match=f"поле {field} не може бути від'ємним"):
        parse(HEADER + line + "\n")


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_non_finite_price_is_rejected(value: str) -> None:
    """Перевіряє, що NaN і нескінченність не є коректною ціною."""
    with pytest.raises(DataError, match="price"):
        parse(HEADER + f"Миша,Периферія,{value},12,40\n")


def test_missing_value_in_row_is_reported() -> None:
    """Перевіряє відсутнє значення в короткому рядку."""
    with pytest.raises(DataError, match="Рядок 2: поле stock відсутнє"):
        parse(HEADER + "Миша,Периферія,850,12\n")


def test_extra_value_in_row_is_reported() -> None:
    """Перевіряє зайве значення в довгому рядку."""
    with pytest.raises(DataError, match="Рядок 2: забагато значень"):
        parse(HEADER + "Миша,Периферія,850,12,40,зайве\n")


def test_empty_text_field_is_rejected() -> None:
    """Перевіряє порожні текстові поля."""
    with pytest.raises(DataError, match="Рядок 2: поле name порожнє"):
        parse(HEADER + " ,Периферія,850,12,40\n")
    with pytest.raises(DataError, match="Рядок 2: поле category порожнє"):
        parse(HEADER + "Миша,,850,12,40\n")


def test_zero_boundary_values_are_accepted() -> None:
    """Перевіряє граничні нульові значення ціни, гарантії та залишку."""
    records = parse(HEADER + "Подарунок,Периферія,0,0,0\n")

    assert records[0]["price"] == 0.0
    assert records[0]["warranty"] == 0
    assert records[0]["stock"] == 0


def test_load_records_reads_utf8_file(tmp_path: Path) -> None:
    """Перевіряє читання UTF-8 файла з кирилицею."""
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "Смартфон,Мобільні пристрої,18999.99,12,25\n", encoding="utf-8")

    records = load_records(source)

    assert records[0]["name"] == "Смартфон"
    assert records[0]["category"] == "Мобільні пристрої"


def test_load_records_reads_crlf_file(tmp_path: Path) -> None:
    """Перевіряє, що роздільники рядків CRLF не ламають розбір."""
    source = tmp_path / "crlf.csv"
    text = HEADER + "Миша,Периферія,850,12,40\n"
    source.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))

    assert load_records(source)[0]["name"] == "Миша"


def test_loading_does_not_modify_input_file(tmp_path: Path) -> None:
    """Перевіряє, що вхідний файл після читання не змінюється."""
    source = tmp_path / "input.csv"
    source.write_bytes((HEADER + "Миша,Периферія,850,12,40\n").encode("utf-8"))
    before = source.read_bytes()

    load_records(source)

    assert source.read_bytes() == before


def test_missing_file_is_data_error_with_os_error_cause(tmp_path: Path) -> None:
    """Перевіряє помилку відсутнього файла та збереження першопричини."""
    with pytest.raises(DataError, match="Не вдалося прочитати") as info:
        load_records(tmp_path / "absent.csv")

    assert isinstance(info.value.__cause__, OSError)


def test_directory_instead_of_file_is_data_error(tmp_path: Path) -> None:
    """Перевіряє, що шлях до каталогу не є коректним входом."""
    with pytest.raises(DataError):
        load_records(tmp_path)


def test_invalid_utf8_is_data_error_with_decode_cause(tmp_path: Path) -> None:
    """Перевіряє, що неправильне кодування дає DataError із UnicodeDecodeError."""
    source = tmp_path / "latin.csv"
    source.write_bytes(HEADER.encode("utf-8") + b"\xff\xfe,\xff,1,1,1\n")

    with pytest.raises(DataError, match="UTF-8") as info:
        load_records(source)

    assert isinstance(info.value.__cause__, UnicodeDecodeError)
