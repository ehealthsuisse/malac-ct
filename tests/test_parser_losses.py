"""Encoding of propCSV, content of tables that is not supported, the metadata inactive and the timestamp of an expansion, see #29."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

import malac_ct
import roundtrip

SYSTEM = "http://example.org/A"
TABLES = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx"]
XLSX = TABLES[1:]
ROWS = {"CodeSystem": [["code", "display"], ["a", "Alpha"], ["b", "Beta"]],
        "ValueSet": [["system", "version", "code", "display"], [SYSTEM, "1", "a", "Alpha"], [SYSTEM, "1", "b", "Beta"]]}


def _metadata(resource, *more):
    return [("resource", resource), ("id", "t"), ("url", "http://example.org/t"), ("version", "1"), ("name", "T"), ("title", "T"), ("status", "draft"),
            *([("content", "complete")] if resource == "CodeSystem" else []), *more]


def _write_table(directory, resource, ending=".1.propcsv.csv", metadata=(), rows=(), sheets=(), encoding="utf-8"):
    """Write a table with two concepts like a person would do it, more metadata, rows and sheets can be added."""
    directory.mkdir(exist_ok=True)
    path = directory / (resource + "-t" + ending)
    metadata, rows = _metadata(resource, *metadata), [*ROWS[resource], *rows]
    prop_csv = [*zip(*metadata), [], *rows]
    if ending.endswith(".csv"):
        path.write_bytes("\r\n".join(";".join('"' + cell + '"' for cell in row) for row in prop_csv).encode(encoding))
        return path
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for name, content in [("meta", metadata), ("data", rows)] if "spreadct" in ending else [("Table", prop_csv)]:
        sheet = workbook.create_sheet(name)
        for row in content:
            sheet.append(row)
    for name in sheets:
        workbook.create_sheet(name).append(["my notes"])
    workbook.save(path)
    return path


def _write_valueset(directory, compose=None, expansion=None):
    directory.mkdir(exist_ok=True)
    path = directory / "ValueSet-t.4.fhir.json"
    include = {"system": SYSTEM, "version": "1", "concept": [{"code": "a", "display": "Alpha"}]}
    path.write_text(json.dumps({"resourceType": "ValueSet", **dict(_metadata("ValueSet")[1:]), "compose": {**(compose or {}), "include": [include]},
                                **({"expansion": expansion} if expansion else {})}), encoding="utf-8")
    return path


def _convert(monkeypatch, input_file, ending, *arguments):
    output = input_file.parent / "output" / (input_file.name.split(".")[0] + ending)
    output.parent.mkdir(exist_ok=True)
    monkeypatch.setattr(sys, "argv", ["malac_ct.py", "-i", str(input_file), "-o", str(output), *arguments])
    malac_ct.main()
    return output


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _get_lost(input_file, directory):
    return roundtrip.run_roundtrip(roundtrip.prepare_input(input_file), input_file, directory / "lost", output_endings=[]).lost_elements


@pytest.mark.parametrize("text, encoding", [
    ("Zürich, Genève", "cp1252"), ("Zürich, Genève", "utf-8"), ("Zürich, Genève", "utf-8-sig"), ("Łódź", "utf-8"), ("Zurich", "utf-8-sig"),
])
def test_encoding_of_prop_csv(text, encoding, tmp_path):
    input_file = _write_table(tmp_path, "CodeSystem", rows=[["c", text]], encoding=encoding)

    assert [concept.display for concept in roundtrip.prepare_input(input_file).get_concept()] == ["Alpha", "Beta", text]


def test_unknown_encoding_is_reported(tmp_path):
    input_file = _write_table(tmp_path, "CodeSystem")
    input_file.write_bytes(input_file.read_bytes().replace(b"Alpha", b"\x81\xfc"))

    with pytest.raises(SystemExit, match="is neither UTF-8 nor cp1252"):
        roundtrip.prepare_input(input_file)


@pytest.mark.parametrize("ending", TABLES)
@pytest.mark.parametrize("resource", ROWS)
def test_lost_content_of_a_table_is_named(resource, ending, tmp_path):
    # the value of lastReviewDate is also the value of a known entry
    metadata = [("date", "2024-01-01"), ("lastReviewDate", "2024-01-01"), ("publischer", "P")]
    input_file = _write_table(tmp_path, resource, ending, metadata, [[""] * (len(ROWS[resource][0]) - 1) + ["Gamma"]])

    # a ValueSet keeps such a row in the table, see the next test
    assert _get_lost(input_file, tmp_path) == ["metadata (lastReviewDate, publischer)", *(["row without a code (Gamma)"] if resource == "CodeSystem" else [])]


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_valueset_with_a_row_without_a_code_is_not_rewritten(tmp_path, monkeypatch, capsys):
    input_file = _write_table(tmp_path, "ValueSet", rows=[["", "", "", "Gamma"]])
    content = input_file.read_bytes()

    _convert(monkeypatch, input_file, ".4.fhir.json", "-rtI")

    assert input_file.read_bytes() == content
    assert "Input not rewritten, because the round trip over .4.fhir.json shows differences" in capsys.readouterr().out


@pytest.mark.parametrize("ending", TABLES)
@pytest.mark.parametrize("resource", ROWS)
def test_normalized_content_of_a_table_is_not_lost(resource, ending, tmp_path):
    metadata = [("contact1", "A|email^a@example.org^^^^"), ("contact2", "B |email^b@example.org^^^^~"), ("count", "2"), ("purpose", ""), ("experimental", "FALSE")]
    input_file = _write_table(tmp_path, resource, ending, metadata, [[*ROWS[resource][1][:-2], " c ", "Gam \t ma"], [""] * len(ROWS[resource][0])])

    assert _get_lost(input_file, tmp_path) == []


@pytest.mark.parametrize("ending", TABLES)
def test_only_one_of_two_titles_is_kept(ending, tmp_path):
    assert _get_lost(_write_table(tmp_path, "CodeSystem", ending, [("title", "Second")]), tmp_path) == ["metadata (title)"]


@pytest.mark.parametrize("ending", TABLES)
def test_table_without_concepts_loses_nothing(ending, tmp_path, monkeypatch):
    monkeypatch.setitem(ROWS, "CodeSystem", ROWS["CodeSystem"][:1])

    assert _get_lost(_write_table(tmp_path / "my.spreadct.files", "CodeSystem", ending), tmp_path) == []


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_lost_row_is_named_if_the_console_does_not_know_its_characters(tmp_path):
    input_file = _write_table(tmp_path, "CodeSystem", rows=[["", "Łódź"]])

    result = subprocess.run([sys.executable, str(Path(malac_ct.__file__).resolve()), "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-t.4.fhir.json"), "-rtI"],
                            capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"})

    assert result.returncode == 0
    assert "were removed from the input: row without a code (\\u0141ód\\u017a)" in result.stdout.decode("cp1252")


@pytest.mark.parametrize("ending", XLSX)
def test_rewritten_table_names_the_lost_sheets(ending, tmp_path, monkeypatch, capsys):
    input_file = _write_table(tmp_path, "CodeSystem", ending, sheets=["notes", "to do"])

    _convert(monkeypatch, input_file, ".4.fhir.json", "-rtI")

    output = capsys.readouterr()
    assert "were removed from the input: sheet (notes, to do)" in output.out + output.err
    assert "notes" not in openpyxl.load_workbook(input_file).sheetnames


@pytest.mark.parametrize("ending", TABLES)
@pytest.mark.parametrize("inactive", [True, False, None])
def test_inactive_of_a_valueset_survives(inactive, ending, tmp_path, monkeypatch):
    input_file = _write_valueset(tmp_path, {} if inactive is None else {"inactive": inactive})

    table = _convert(monkeypatch, input_file, ending)

    assert _read(_convert(monkeypatch, table, ".4.fhir.json"))["compose"].get("inactive") is inactive
    assert _get_lost(input_file, tmp_path) == []


@pytest.mark.parametrize("metadata, expected", [([], True), ([("inactive", "false")], False)])
def test_inactive_concept_does_not_change_the_metadata(metadata, expected, tmp_path):
    input_file = _write_table(tmp_path, "ValueSet", metadata=metadata)
    lines = input_file.read_text(encoding="utf-8").splitlines()
    input_file.write_text("\n".join([*lines[:3], lines[3] + ';"inactive"', lines[4] + ';"true"', lines[5] + ';""']), encoding="utf-8")

    assert roundtrip.prepare_input(input_file).get_inactive() is expected


EXPANSION = {"timestamp": "2020-01-01T00:00:00Z", "contains": [{"system": SYSTEM, "version": "1", "code": "a", "display": "Alpha"}]}
CONVERSION = ["-convTs", "2025-01-01T00:00:00Z"]


@pytest.mark.parametrize("arguments, expected", [([], "2020-01-01T00:00:00Z"), (CONVERSION, "2025-01-01T00:00:00Z")])
def test_expansion_of_the_input_keeps_its_timestamp(arguments, expected, tmp_path, monkeypatch):
    output = _convert(monkeypatch, _write_valueset(tmp_path, expansion=EXPANSION), ".4.fhir.xml", *arguments)

    assert re.findall('<timestamp value="([^"]*)"', output.read_text(encoding="utf-8")) == [expected]


def test_unchanged_terminology_keeps_its_timestamp(tmp_path, monkeypatch):
    input_file = _write_table(tmp_path, "ValueSet", rows=[["http://example.org/B", "1", "", ""], ["http://example.org/B", "1", "c", "Gamma"]])
    terminologies = ["-appndProcTermTo", str(tmp_path / "terminologies.csv")]

    timestamps = [_read(_convert(monkeypatch, input_file, ".4.fhir.json", *terminologies, "-convTs", year + "-01-01T00:00:00Z"))["expansion"]["timestamp"]
                  for year in ("2024", "2025")]

    assert timestamps == ["2024-01-01T00:00:00Z"] * 2


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_second_rewrite_does_not_change_the_input(tmp_path, monkeypatch, capsys):
    input_file = _write_valueset(tmp_path, expansion=EXPANSION)
    _convert(monkeypatch, input_file, ".1.propcsv.csv", "-rtI")
    rewritten = input_file.read_bytes()
    assert _read(input_file)["expansion"]["timestamp"] == EXPANSION["timestamp"]

    _convert(monkeypatch, input_file, ".1.propcsv.csv", "-rtI")

    assert input_file.read_bytes() == rewritten
    assert "the round trip does not change it" in capsys.readouterr().out
