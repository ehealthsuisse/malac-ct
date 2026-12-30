"""Valid inputs that could not be read: ValueSets without a compose, special property codes and values, tables without concepts, see #32."""
import json

import openpyxl
import pytest

import prop_csv_and_master as pcam
import roundtrip

A = "http://example.org/A"
META = {"id": "crash", "url": "http://example.org/crash", "version": "1", "name": "Crash", "title": "Crash", "status": "draft"}
TABLES = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx"]
FHIR = [".4.fhir.json", ".4.fhir.xml"]

EXPANSION_JSON = {"expansion": {"timestamp": "2026-01-01T00:00:00Z", "contains": [
    {"system": A, "version": "1", "code": "p", "contains": [{"system": A, "version": "1", "code": "x"}]}]}}
EXPANSION_XML = f"""<expansion><timestamp value="2026-01-01T00:00:00Z"/>
    <contains><system value="{A}"/><version value="1"/><code value="p"/>
        <contains><system value="{A}"/><version value="1"/><code value="x"/></contains>
    </contains></expansion>"""
VALUESETS = {
    "nothing": ({}, "", []),
    "empty expansion": ({"expansion": {"timestamp": "2026-01-01T00:00:00Z"}}, '<expansion><timestamp value="2026-01-01T00:00:00Z"/></expansion>', []),
    "only expansion": (EXPANSION_JSON, EXPANSION_XML, [("p", A, None), ("x", A, "p")]),
}


def _write_json(directory, resource, content, **meta):
    path = directory / (resource + "-crash.4.fhir.json")
    path.write_text(json.dumps({"resourceType": resource, **META, **meta, **content}), encoding="utf-8")
    return path


def _write_valueset(directory, ending, name):
    content_json, content_xml, _ = VALUESETS[name]
    if ending == ".4.fhir.json":
        return _write_json(directory, "ValueSet", content_json)
    path = directory / "ValueSet-crash.4.fhir.xml"
    path.write_text('<ValueSet xmlns="http://hl7.org/fhir">' + "".join(f'<{key} value="{value}"/>' for key, value in META.items())
                    + content_xml + "</ValueSet>", encoding="utf-8")
    return path


def _convert(path, ending):
    output = path.parent / "out" / (path.name.split(".")[0] + ending)
    output.parent.mkdir(exist_ok=True)
    roundtrip._export(roundtrip.prepare_input(path), output, ending, None, False)
    return output


def _concepts(path):
    """code, system and code of the parent of all concepts"""
    return [(concept.code, concept.system, concept.parent.code if concept.parent else None) for concept in roundtrip.prepare_input(path).get_concept()]


@pytest.mark.parametrize("ending", FHIR)
@pytest.mark.parametrize("target", TABLES + FHIR)
@pytest.mark.parametrize("name", VALUESETS)
def test_valueset_without_compose(name, target, ending, tmp_path):
    path = _write_valueset(tmp_path, ending, name)
    expected = VALUESETS[name][2]

    assert _concepts(path) == expected
    assert _concepts(_convert(path, target)) == expected


@pytest.mark.parametrize("ending", FHIR)
def test_concepts_of_the_expansion_are_written_to_the_compose(ending, tmp_path, capsys):
    path = _write_valueset(tmp_path, ending, "only expansion")

    written = json.loads(_convert(path, ".4.fhir.json").read_text(encoding="utf-8"))

    assert [(include["system"], [concept["code"] for concept in include["concept"]]) for include in written["compose"]["include"]] == [(A, ["p", "x"])]
    assert [concept["code"] for concept in written["expansion"]["contains"]] == ["p"]
    assert "this valueset has no compose" in capsys.readouterr().out


def _write_codesystem_table(directory, ending, meta, header, row):
    meta = {"resource": "CodeSystem", **META, "content": "complete", **meta}
    path = directory / ("CodeSystem-crash" + ending)
    propcsv = [list(meta.keys()), list(meta.values()), [], header, row]
    if ending.endswith(".csv"):
        path.write_text("\r\n".join(";".join(f'"{cell}"' for cell in cells) for cells in propcsv), encoding="utf-8", newline="")
        return path
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for name, rows in ({"meta": list(meta.items()), "data": [header, row]} if "spreadct" in ending else {"Sheet1": propcsv}).items():
        sheet = workbook.create_sheet(name)
        for cells in rows:
            sheet.append(cells)
    workbook.save(path)
    return path


@pytest.mark.parametrize("ending", TABLES)
@pytest.mark.parametrize("meta", ["id", "name", "title"])
def test_property_code_equal_to_another_metadata_value(meta, ending, tmp_path):
    path = _write_codesystem_table(tmp_path, ending, {meta: "fee", "property": "fee||Fee|integer"}, ["code", "display", "fee"], ["a", "A", "5"])

    concept, = roundtrip.prepare_input(path).get_concept()

    assert [(one.code, str(one.value), one.type) for one in concept.property] == [("fee", "5", pcam.PropertyCodeType.integer)]


@pytest.mark.parametrize("ending", TABLES)
def test_property_column_with_a_pipe(ending, tmp_path):
    path = _write_codesystem_table(tmp_path, ending, {"property": "note||Note|string"}, ["code", "display", "note"], ["a", "A", "left|right"])

    concept, = roundtrip.prepare_input(path).get_concept()

    assert [(one.code, one.value) for one in concept.property] == [("note", "left|right")]


@pytest.mark.parametrize("target", TABLES)
def test_property_value_with_a_pipe_from_fhir_and_back(target, tmp_path):
    properties = [{"code": "note", "valueString": "left|right|string"},
                  {"code": "group", "valueCoding": {"system": A, "version": "1", "code": "k", "display": "K"}}]
    path = _write_json(tmp_path, "CodeSystem", {
        "content": "complete",
        "property": [{"code": "note", "type": "string"}, {"code": "group", "type": "Coding"}],
        "concept": [{"code": "a", "property": properties}],
    })

    back = json.loads(_convert(_convert(path, target), ".4.fhir.json").read_text(encoding="utf-8"))

    assert back["concept"][0]["property"] == properties


@pytest.mark.parametrize("target", TABLES)
def test_codesystem_table_without_concepts(target, tmp_path):
    table = _convert(_write_json(tmp_path, "CodeSystem", {"content": "not-present"}), target)

    codesystem = roundtrip.prepare_input(table)

    assert codesystem.get_id() == "crash"
    assert not codesystem.get_concept()


def test_propcsv_with_only_the_metadata(tmp_path):
    """There is no empty row and no heading of the concepts."""
    path = tmp_path / "CodeSystem-crash.1.propcsv.csv"
    meta = {"resource": "CodeSystem", **META, "content": "not-present"}
    path.write_text("\r\n".join(";".join(f'"{cell}"' for cell in row) for row in (meta.keys(), meta.values())), encoding="utf-8", newline="")

    assert not roundtrip.prepare_input(path).get_concept()
