"""Decimal properties are JSON numbers and keep their digits, see #28."""
import json
from pathlib import Path

import openpyxl
import pytest

import prop_csv_and_master as pcam
import roundtrip

TEST_DIR = Path(__file__).resolve().parent
CODESYSTEM = TEST_DIR / "CodeSystem-maximal.1.propcsv.csv"
CONCEPTMAP = TEST_DIR / "ConceptMap-maximal.1.propcsv.csv"


def _codesystem_with_weight(tmp_path, weight):
    """The fixture with another weight for the first concept."""
    text = CODESYSTEM.read_text(encoding="utf-8")
    assert text.count('"1.5"') == 1
    input_file = tmp_path / CODESYSTEM.name
    input_file.write_text(text.replace('"1.5"', '"' + weight + '"'), encoding="utf-8", newline="")
    return roundtrip.prepare_input(input_file)


def _weight_of_first_concept(prepared):
    return next(str(one.value) for one in prepared.get_concept()[0].property if one.code == "weight")


@pytest.mark.parametrize("weight", ["1.5", "12.50", "100", "-0.25", "0.00", "0.0000001", "0.12345678901234567890"])
@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml", ".1.spreadct.xlsx"])
def test_decimal_keeps_its_digits(ending, weight, tmp_path):
    output = tmp_path / ("CodeSystem-maximal" + ending)
    roundtrip._export(_codesystem_with_weight(tmp_path, weight), output, ending, None, False)

    if ending == ".4.fhir.json":
        text = output.read_text(encoding="utf-8")
        assert '"valueDecimal": ' + weight + "\n" in text.replace("\r\n", "\n")
        json.loads(text)
    assert _weight_of_first_concept(roundtrip.prepare_input(output)) == weight


@pytest.mark.parametrize("weight", ["1,5", "abc", "NaN", "1_000", ".5"])
def test_invalid_decimal_is_rejected(weight, tmp_path):
    prepared = _codesystem_with_weight(tmp_path, weight)

    with pytest.raises(SystemExit) as error:
        roundtrip._export(prepared, tmp_path / "CodeSystem-maximal.4.fhir.json", ".4.fhir.json", None, False)

    assert "'" + weight + "' for decimal property weight of concept my1234:" in str(error.value.code)


def test_conceptmap_decimal_keeps_its_digits(tmp_path):
    text = CONCEPTMAP.read_text(encoding="utf-8")
    assert text.count('"0.75"') == 1
    input_file = tmp_path / CONCEPTMAP.name
    input_file.write_text(text.replace('"0.75"', '"0.750"'), encoding="utf-8", newline="")
    output = tmp_path / "ConceptMap-maximal.4.fhir.json"

    roundtrip._export(roundtrip.prepare_input(input_file), output, ".4.fhir.json", None, False)

    assert '"valueDecimal": 0.750' in output.read_text(encoding="utf-8")


@pytest.mark.parametrize("number_format, places", [
    ("0.00", 2), ("#,##0.00", 2), ("0.000", 3), ("0.00##", 2), ('#,##0.00\\ "CHF"', 2), ('"Fr." 0.00', 2), ("[$CHF-807] #,##0.00", 2),
    ('_-* #,##0.00\\ _€_-;\\-* #,##0.00\\ _€_-;_-* "-"??\\ _€_-;_-@_-', 2), ("0.0;[Red]-0.0", 1),
    ("General", 0), ("0", 0), ("#,##0", 0), ("0.##", 0), ("0.00%", 0), ("0.00E+00", 0), ("# ?/?", 0), ("0.00,", 0), ("@", 0)])
def test_shown_decimal_places(number_format, places):
    assert pcam.shown_decimal_places(number_format) == places


def _write_xlsx(path, rows_by_sheet):
    """rows_by_sheet -- a cell is a value or a tuple of the value and its number format"""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for sheet_name, rows in rows_by_sheet.items():
        sheet = workbook.create_sheet(sheet_name)
        for row_index, row in enumerate(rows, start=1):
            for column_index, value in enumerate(row, start=1):
                value, number_format = value if isinstance(value, tuple) else (value, "General")
                sheet.cell(row_index, column_index, value).number_format = number_format
    workbook.save(path)


META = [("resource", "CodeSystem"), ("id", "fees"), ("url", "http://example.org/fees"), ("version", "1.0.0"), ("name", "Fees"),
        ("title", "Fees"), ("status", "draft"), ("content", "complete"),
        ("property", "tariff|||decimal"), ("property", "note|||string"), ("property", "order|||integer")]
DATA = [("code", "display", "tariff", "note", "order"),
        ("001", "two places", (12.5, "0.00"), (12.5, "0.00"), 1),
        ("002", "whole number", (12, "#,##0.00"), "x", 2),
        ("003", "never rounded", (12.345, "0.00"), "x", 3),
        ("004", "general", 12.5, "x", 4),
        ("005", "percent", (0.125, "0.00%"), "x", 5),
        ("006", "text", "7.10", "x", 6),
        ("007", "negative", (-0.5, "0.00"), "x", 7)]
EXPECTED = {"001": "12.50", "002": "12.00", "003": "12.345", "004": "12.5", "005": "0.125", "006": "7.10", "007": "-0.50"}


def _write_tariffs(ending, tmp_path):
    input_file = tmp_path / ("CodeSystem-fees" + ending)
    if ending == ".1.spreadct.xlsx":
        _write_xlsx(input_file, {"meta": META, "data": DATA})
    else:
        _write_xlsx(input_file, {"Sheet1": [[key for key, _ in META], [value for _, value in META], [], *DATA]})
    return input_file


@pytest.mark.parametrize("ending", [".1.spreadct.xlsx", ".1.propcsv.xlsx"])
def test_excel_numbers_keep_the_shown_zeros(ending, tmp_path):
    prepared = roundtrip.prepare_input(_write_tariffs(ending, tmp_path))
    output = tmp_path / "CodeSystem-fees.4.fhir.json"
    roundtrip._export(prepared, output, ".4.fhir.json", None, False)

    concepts = json.loads(output.read_text(encoding="utf-8"), parse_float=str)["concept"]
    values = {concept["display"]: {one["code"]: next(value for key, value in one.items() if key.startswith("value"))
                                   for one in concept["property"]} for concept in concepts}
    assert {code: values[display]["tariff"] for (code, display, *_) in DATA[1:]} == EXPECTED
    # only decimal properties are changed
    assert values["two places"]["note"] == "12.5"
    assert values["two places"]["order"] == 1


@pytest.mark.parametrize("ending", [".1.spreadct.xlsx", ".1.propcsv.xlsx"])
def test_round_trip_check_compares_the_shown_zeros(ending, tmp_path):
    """The input is staged with the same digits the import reads, otherwise every restored zero would be a difference."""
    staged = roundtrip._stage(_write_tariffs(ending, tmp_path), tmp_path / "staged")

    text = "".join((tmp_path / "staged" / name).read_text(encoding="utf-8") for name in staged.values())
    for (code, display, *_) in DATA[1:]:
        assert '"' + display + '";"' + EXPECTED[code] + '"' in text
