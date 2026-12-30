"""effectivePeriod is an element from FHIR R5 on, in R4 it is a standard extension of the resource, see #33."""
import datetime
import json
import shutil

import openpyxl
import pytest

import malac_ct
import roundtrip

URL = "http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod"
A, B = "http://example.org/A", "http://example.org/B"
META = {"id": "period", "url": "http://example.org/period", "version": "1", "name": "Period", "title": "Period", "status": "draft",
        "date": "2024-01-01", "publisher": "P"}
CONTENT = {
    "CodeSystem": {"content": "complete", "count": 1, "concept": [{"code": "a"}]},
    "ValueSet": {"compose": {"include": [{"system": A, "version": "1", "concept": [{"code": "a"}]}]}},
    "ConceptMap": {"group": [{"source": A, "target": B, "element": [{"code": "a", "target": [{"code": "b", "equivalence": "equal"}]}]}]},
}
PERIODS = {
    "start": {"start": "2024-05-31T15:49:39+02:00"},
    "end": {"end": "2025-01"},
    "start and end": {"start": "2024-05-31", "end": "2025"},
}


def _write_fhir(directory, resource, period):
    path = directory / (resource + "-period.4.fhir.json")
    path.write_text(json.dumps({"resourceType": resource, **META, "extension": [{"url": URL, "valuePeriod": period}], **CONTENT[resource]}), encoding="utf-8")
    return path


def _write_table(directory, ending, key, value):
    """A ValueSet filled in by hand, the key is in row 8 of the metadata."""
    meta = [("resource", "ValueSet"), *((one, META[one]) for one in ("id", "url", "version", "name", "title", "status")), (key, value)]
    data = [["system", "version", "code"], [A, "1", "a"]]
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    sheets = {"meta": meta, "data": data} if "spreadct" in ending else {"Sheet1": [[one for one, _ in meta], [one for _, one in meta], [], *data]}
    for name, rows in sheets.items():
        sheet = workbook.create_sheet(name)
        for row in rows:
            sheet.append(row)
    path = directory / ("ValueSet-period" + ending)
    workbook.save(path)
    return path


def _convert(path, ending):
    output = path.parent / ending.strip(".").replace(".", "_") / (path.name.split(".")[0] + ending)
    output.parent.mkdir(exist_ok=True)
    roundtrip._export(roundtrip.prepare_input(path), output, ending, "en", False)
    return output


def _periods(path):
    resource = json.loads(path.read_text(encoding="utf-8"))
    return [extension["valuePeriod"] for extension in resource.get("extension") or [] if extension["url"] == URL]


@pytest.mark.parametrize("period", PERIODS)
@pytest.mark.parametrize("resource, target", [
    *((resource, target) for resource in CONTENT for target in (".4.fhir.json", ".4.fhir.xml", ".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx")),
    ("CodeSystem", ".2.claml.xml"), ("ValueSet", ".2.claml.xml"),
])
def test_effective_period_is_kept(resource, period, target, tmp_path):
    output = _convert(_write_fhir(tmp_path, resource, PERIODS[period]), target)

    assert _periods(_convert(output, ".4.fhir.json")) == [PERIODS[period]]


UNKNOWN = {"extension": [{"url": "http://hl7.org/fhir/StructureDefinition/data-absent-reason", "valueCode": "unknown"}]}


@pytest.mark.parametrize("target", [".4.fhir.json", ".4.fhir.xml", ".1.spreadct.xlsx", ".2.claml.xml"])
@pytest.mark.parametrize("period, expected", [
    ({"_start": UNKNOWN, "end": "2025"}, [{"end": "2025"}]),
    ({"_start": UNKNOWN}, []),
    (UNKNOWN, []),
    ({"start": " 2024-05-31 "}, [{"start": "2024-05-31"}]),
], ids=["start without a value", "no value at all", "period without start and end", "spaces"])
def test_incomplete_period_from_fhir(period, expected, target, tmp_path):
    output = _convert(_write_fhir(tmp_path, "ValueSet", period), target)

    assert _periods(_convert(output, ".4.fhir.json")) == expected
    if target == ".4.fhir.xml":
        assert (URL in output.read_text(encoding="utf-8")) == bool(expected)


def _write_claml(directory, value):
    path = _convert(_write_fhir(directory, "CodeSystem", {"end": "2025"}), ".2.claml.xml")
    content = path.read_text(encoding="utf-8")
    assert content.count('value="|2025"') == 1
    path.write_text(content.replace('value="|2025"', f'value="{value}"'), encoding="utf-8")
    return path


@pytest.mark.parametrize("value, expected", [("2024-05-31", [{"start": "2024-05-31"}]), ("|", []), ("", [])])
def test_claml_filled_in_by_hand(value, expected, tmp_path):
    assert _periods(_convert(_write_claml(tmp_path, value), ".4.fhir.json")) == expected


def test_invalid_period_in_claml(tmp_path):
    with pytest.raises(SystemExit) as error:
        _convert(_write_claml(tmp_path, "31.5.2024"), ".4.fhir.json")

    assert str(error.value).startswith("Invalid effectivePeriod format in a ClaML Meta: ")


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
@pytest.mark.parametrize("resource", CONTENT)
def test_rewritten_input_keeps_the_effective_period(resource, tmp_path, monkeypatch, capsys):
    path = _write_fhir(tmp_path, resource, PERIODS["start"])
    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(path), "-o", str(tmp_path / (resource + "-period.1.spreadct.xlsx")), "-rtI"])

    malac_ct.main()

    out = capsys.readouterr().out
    assert "rewritten: " in out
    assert "not supported" not in out
    assert _periods(path) == [PERIODS["start"]]


@pytest.mark.parametrize("ending", [".1.propcsv.xlsx", ".1.spreadct.xlsx"])
@pytest.mark.parametrize("value, expected", [
    ("2024-05-31|2025", [{"start": "2024-05-31", "end": "2025"}]),
    (" 2024-05-31 | ", [{"start": "2024-05-31"}]),
    ("2024-05-31", [{"start": "2024-05-31"}]),
    (datetime.datetime(2024, 5, 31), [{"start": "2024-05-31"}]),
    ("|", []),
    ("", []),
], ids=["start and end", "spaces", "only a date", "Excel date", "only a pipe", "empty"])
def test_effective_period_filled_in_by_hand(value, expected, ending, tmp_path):
    assert _periods(_convert(_write_table(tmp_path, ending, "effectivePeriod", value), ".4.fhir.json")) == expected


@pytest.mark.parametrize("ending", [".1.propcsv.xlsx", ".1.spreadct.xlsx"])
@pytest.mark.parametrize("value, expected", [
    (datetime.datetime(2024, 5, 31), "2024-05-31"),
    (datetime.datetime(2024, 5, 31, 13, 5), "2024-05-31T13:05:00Z"),
    ("2024-05", "2024-05"),
    ("", None),
], ids=["Excel date", "Excel date and time", "text", "empty"])
def test_date_filled_in_by_hand(value, expected, ending, tmp_path):
    """A real Excel date cell ended with an error."""
    assert roundtrip.prepare_input(_write_table(tmp_path, ending, "date", value)).get_date() == expected


@pytest.mark.parametrize("key, value, wrong", [
    ("date", "31.5.2024", "31.5.2024"),
    ("effectivePeriod", "31.5.2024|", "31.5.2024"),
    ("effectivePeriod", "2024-05-31|2025-13", "2025-13"),
])
def test_invalid_date_names_the_cell(key, value, wrong, tmp_path):
    with pytest.raises(SystemExit) as error:
        roundtrip.prepare_input(_write_table(tmp_path, ".1.spreadct.xlsx", key, value))

    assert str(error.value).startswith(f"Invalid {key} format in sheet 'meta', cell B8: ")
    assert str(error.value).endswith(f"but found '{wrong}'.")


def test_property_with_the_same_name_is_still_a_property(tmp_path):
    """effectivePeriod is only an extension in the metadata, not as a column of the concepts."""
    path = tmp_path / "CodeSystem-period.1.propcsv.csv"
    meta = {"resource": "CodeSystem", **META, "content": "complete", "property": "effectivePeriod|||string"}
    path.write_text("\r\n".join(";".join(f'"{cell}"' for cell in row) for row in (meta.keys(), meta.values(), [], ["code", "effectivePeriod"], ["a", "x"])),
                    encoding="utf-8", newline="")

    concept, = roundtrip.prepare_input(path).get_concept()

    assert [(one.code, one.value) for one in concept.property] == [("effectivePeriod", "x")]
    assert _periods(_convert(path, ".4.fhir.json")) == []
