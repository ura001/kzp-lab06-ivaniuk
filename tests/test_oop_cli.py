"""Тести командного рядка kzp_lab07: коди завершення, повідомлення та запуск як модуля."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from kzp_lab07.cli import EXIT_DATA_ERROR, EXIT_OK, main

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_INPUT = ROOT / "data" / "input.csv"
SAMPLE_REPORT = ROOT / "reports" / "summary-lab07.txt"
HEADER = "name,category,price,warranty,stock\n"


def child_env() -> dict[str, str]:
    """Повертає середовище дочірнього процесу з пакетами з каталогу src."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return env


def run_module(args: list[str], cwd: Path) -> subprocess.CompletedProcess[bytes]:
    """Запускає CLI як окремий процес `python -m kzp_lab07.cli`."""
    return subprocess.run(
        [sys.executable, "-m", "kzp_lab07.cli", *args],
        cwd=cwd,
        env=child_env(),
        capture_output=True,
        check=False,
    )


def test_success_returns_zero_and_writes_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє успішний сценарій: код 0, звіт записано, повідомлення в stdout."""
    output = tmp_path / "reports" / "summary.txt"

    code = main([str(SAMPLE_INPUT), str(output)])

    assert code == EXIT_OK == 0
    assert output.is_file()
    assert "Звіт записано" in capsys.readouterr().out


def test_sample_input_gives_committed_report(tmp_path: Path) -> None:
    """Перевіряє, що data/input.csv дає збережений у репозиторії reports/summary-lab07.txt."""
    output = tmp_path / "summary.txt"

    assert main([str(SAMPLE_INPUT), str(output)]) == EXIT_OK

    assert output.read_text(encoding="utf-8") == SAMPLE_REPORT.read_text(encoding="utf-8")


def test_corrupted_csv_returns_nonzero_and_explains(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє помилковий сценарій: код 2, рядок і причина в stderr, звіт не створюється."""
    source = tmp_path / "broken.csv"
    source.write_text(HEADER + "Миша,Периферія,дорого,12,40\n", encoding="utf-8")
    output = tmp_path / "summary.txt"

    code = main([str(source), str(output)])

    captured = capsys.readouterr()
    assert code == EXIT_DATA_ERROR == 2
    assert "Помилка даних" in captured.err
    assert "Рядок 2" in captured.err
    assert "Причина: ValueError" in captured.err
    assert captured.out == ""
    assert not output.exists()


def test_model_validation_error_is_reported_with_row_and_cause(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Перевіряє, що помилку властивості моделі показано з номером рядка й причиною."""
    source = tmp_path / "negative.csv"
    source.write_text(
        HEADER + "Миша,Периферія,850,12,40\nКлавіатура,Периферія,5,12,-3\n", encoding="utf-8"
    )

    code = main([str(source), str(tmp_path / "out.txt")])

    captured = capsys.readouterr()
    assert code == EXIT_DATA_ERROR
    assert "Рядок 3: поле stock не може бути від'ємним" in captured.err
    assert "Причина: ValueError" in captured.err


def test_missing_input_file_returns_nonzero(tmp_path: Path) -> None:
    """Перевіряє, що відсутній вхідний файл дає код помилки даних."""
    assert main([str(tmp_path / "absent.csv"), str(tmp_path / "out.txt")]) == EXIT_DATA_ERROR


def test_same_input_and_output_path_is_rejected_without_changing_input(tmp_path: Path) -> None:
    """Перевіряє, що вхідний файл не можна використати як вихідний і він не змінюється."""
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "Миша,Периферія,850,12,40\n", encoding="utf-8")
    before = source.read_bytes()

    assert main([str(source), str(source)]) == EXIT_DATA_ERROR
    assert source.read_bytes() == before


def test_header_only_and_zero_stock_inputs_still_write_report(tmp_path: Path) -> None:
    """Перевіряє порожні дані: код 0 і звіт із нулями."""
    only_header = tmp_path / "empty.csv"
    only_header.write_text(HEADER, encoding="utf-8")
    zero_stock = tmp_path / "zero.csv"
    zero_stock.write_text(HEADER + "Миша,Периферія,850,12,0\n", encoding="utf-8")

    assert main([str(only_header), str(tmp_path / "a.txt")]) == EXIT_OK
    assert main([str(zero_stock), str(tmp_path / "b.txt")]) == EXIT_OK

    assert "Категорії: немає" in (tmp_path / "a.txt").read_text(encoding="utf-8")
    assert "Товарів у наявності: 0" in (tmp_path / "b.txt").read_text(encoding="utf-8")


def test_missing_arguments_exit_with_nonzero_status() -> None:
    """Перевіряє, що відсутні аргументи завершують програму ненульовим кодом."""
    with pytest.raises(SystemExit) as info:
        main([])

    assert info.value.code != 0


def test_module_run_succeeds_and_writes_utf8(tmp_path: Path) -> None:
    """Перевіряє запуск `python -m kzp_lab07.cli` окремим процесом."""
    output = tmp_path / "summary.txt"

    result = run_module([str(SAMPLE_INPUT), str(output)], tmp_path)

    assert result.returncode == 0
    assert "Звіт записано".encode() in result.stdout
    assert output.read_text(encoding="utf-8") == SAMPLE_REPORT.read_text(encoding="utf-8")


def test_module_run_reports_error_in_utf8_stderr(tmp_path: Path) -> None:
    """Перевіряє код 2 та українське повідомлення в UTF-8 stderr окремого процесу."""
    source = tmp_path / "broken.csv"
    source.write_text(HEADER + "Миша,Периферія,-1,12,40\n", encoding="utf-8")

    result = run_module([str(source), str(tmp_path / "out.txt")], tmp_path)

    assert result.returncode == 2
    assert "Помилка даних".encode() in result.stderr
    assert "не може бути від'ємним".encode() in result.stderr


def test_importing_cli_has_no_side_effects(tmp_path: Path) -> None:
    """Перевіряє, що імпорт модуля cli нічого не виконує й не друкує."""
    result = subprocess.run(
        [sys.executable, "-c", "import kzp_lab07.cli"],
        cwd=tmp_path,
        env=child_env(),
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == b""
    assert result.stderr == b""
