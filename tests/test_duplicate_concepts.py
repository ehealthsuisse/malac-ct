"""The same code may only exist once in a CodeSystem, and once per code system and parent in a ValueSet, see #37."""
import json

import openpyxl
import pytest

import malac_ct
import prop_csv_and_master as pcam
import roundtrip

A, B = "http://example.org/A", "http://example.org/B"
TABLES = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx"]
FHIR = [".4.fhir.json", ".4.fhir.xml"]


def _write_table(directory, ending, resource, header, *rows):
    meta = [("resource", resource), ("id", "dup"), ("url", "http://example.org/dup"), ("version", "1"), ("name", "Dup"), ("title", "Dup"), ("status", "draft")]
    if resource == "CodeSystem":
        meta.append(("content", "complete"))
    path = directory / (resource + "-dup" + ending)
    propcsv = [[key for key, _ in meta], [value for _, value in meta], [], header, *rows]
    if ending.endswith(".csv"):
        path.write_text("\r\n".join(";".join('"' + cell + '"' for cell in row) for row in propcsv), encoding="utf-8", newline="")
        return path
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for name, sheet_rows in ({"meta": meta, "data": [header, *rows]} if "spreadct" in ending else {"Sheet1": propcsv}).items():
        sheet = workbook.create_sheet(name)
        for row in sheet_rows:
            sheet.append(row)
    workbook.save(path)
    return path


def _concept_xml(element, code, system=None, children=""):
    return "<" + element + ">" + ('<system value="' + system + '"/><version value="1"/>' if system else "") + '<code value="' + code + '"/>' + children + "</" + element + ">"


def _write_fhir(directory, ending, resource, concepts):
    """concepts -- of a CodeSystem: codes, of a ValueSet: (code, system, children) of the expansion"""
    path = directory / (resource + "-dup" + ending)
    meta = {"id": "dup", "url": "http://example.org/dup", "version": "1", "name": "Dup", "title": "Dup", "status": "draft"}
    if resource == "CodeSystem":
        meta["content"] = "complete"

    listed = {}
    def contains(nodes):
        for code, system, children in nodes:
            listed.setdefault(system, dict())[code] = None
            contains(children)
    if resource == "ValueSet":
        contains(concepts)

    if ending == ".4.fhir.json":
        def node(code, system, children):
            return {"system": system, "version": "1", "code": code, **({"contains": [node(*child) for child in children]} if children else {})}
        content = {"concept": [{"code": code} for code in concepts]} if resource == "CodeSystem" else {
            "compose": {"include": [{"system": system, "version": "1", "concept": [{"code": code} for code in codes]} for system, codes in listed.items()]},
            "expansion": {"timestamp": "2026-01-01T00:00:00Z", "contains": [node(*concept) for concept in concepts]}}
        path.write_text(json.dumps({"resourceType": resource, **meta, **content}), encoding="utf-8")
        return path

    def xml_node(code, system, children):
        return _concept_xml("contains", code, system, "".join(xml_node(*child) for child in children))
    if resource == "CodeSystem":
        content = "".join(_concept_xml("concept", code) for code in concepts)
    else:
        content = ("<compose>" + "".join('<include><system value="' + system + '"/><version value="1"/>' + "".join(_concept_xml("concept", code) for code in codes)
                                         + "</include>" for system, codes in listed.items()) + "</compose>"
                   + '<expansion><timestamp value="2026-01-01T00:00:00Z"/>' + "".join(xml_node(*concept) for concept in concepts) + "</expansion>")
    path.write_text("<" + resource + ' xmlns="http://hl7.org/fhir">' + "".join("<" + key + ' value="' + value + '"/>' for key, value in meta.items())
                    + content + "</" + resource + ">", encoding="utf-8")
    return path


def _read(path):
    """code, system and code of the parent of all concepts"""
    return [(concept.code, concept.system, concept.parent.code if concept.parent else None) for concept in roundtrip.prepare_input(path).get_concept()]


def _assert_duplicate(path, message):
    with pytest.raises(pcam.DuplicateConceptError) as error:
        roundtrip.prepare_input(path).get_concept()
    assert str(error.value) == message


@pytest.mark.parametrize("ending", TABLES)
def test_codesystem_table_with_the_same_code_twice(ending, tmp_path):
    _assert_duplicate(_write_table(tmp_path, ending, "CodeSystem", ["code", "display"], ["a", "A"], ["b", "B"], ["a", "A2"]), "Duplicate concept found: a")


@pytest.mark.parametrize("ending", FHIR)
def test_codesystem_fhir_with_the_same_code_twice(ending, tmp_path):
    with pytest.raises(pcam.DuplicateConceptError):
        roundtrip.prepare_input(_write_fhir(tmp_path, ending, "CodeSystem", ["a", "b", "a"])).get_concept()


def test_input_with_a_duplicate_is_not_rewritten(tmp_path, monkeypatch):
    """The second row was deleted by -rtI without a message."""
    path = _write_table(tmp_path, ".1.propcsv.csv", "CodeSystem", ["code", "display"], ["a", "A"], ["a", "A2"])
    before = path.read_bytes()
    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(path), "-o", str(tmp_path / "CodeSystem-dup.4.fhir.json"), "-rtI"])

    with pytest.raises(pcam.DuplicateConceptError):
        malac_ct.main()
    assert path.read_bytes() == before


VALUESET_HEADER = ["system", "version", "code", "parent", "parentSystem"]


@pytest.mark.parametrize("ending", TABLES)
def test_valueset_table_with_a_duplicate(ending, tmp_path):
    _assert_duplicate(_write_table(tmp_path, ending, "ValueSet", VALUESET_HEADER, [A, "1", "x", "", ""], [B, "1", "x", "", ""], [A, "1", "x", "", ""]),
                      "Duplicate concept found: x of " + A)


@pytest.mark.parametrize("ending", FHIR)
@pytest.mark.parametrize("expansion, message", [
    ([("x", A, []), ("x", B, []), ("x", A, [])], "Duplicate concept found: x of " + A),
    ([("p", A, [("x", A, []), ("x", B, []), ("x", A, [])])], "Duplicate concept found: x of " + A + " below p"),
], ids=["top level", "below a parent"])
def test_valueset_fhir_with_a_duplicate(expansion, message, ending, tmp_path):
    _assert_duplicate(_write_fhir(tmp_path, ending, "ValueSet", expansion), message)


@pytest.mark.parametrize("ending", FHIR)
@pytest.mark.parametrize("target", TABLES + FHIR)
@pytest.mark.parametrize("expansion, expected", [
    ([("x", A, []), ("x", B, [])], [("x", A, None), ("x", B, None)]),
    ([("p", A, [("x", A, []), ("x", B, [])])], [("p", A, None), ("x", A, "p"), ("x", B, "p")]),
    ([("p", A, [("x", A, [])]), ("q", A, [("x", A, [])])], [("p", A, None), ("x", A, "p"), ("q", A, None), ("x", A, "q")]),
], ids=["two code systems", "two code systems below a parent", "two parents"])
def test_same_code_that_is_not_a_duplicate(expansion, expected, target, ending, tmp_path):
    """It is read from FHIR and survives the way to every table and FHIR format."""
    path = _write_fhir(tmp_path, ending, "ValueSet", expansion)
    assert _read(path) == expected

    output = tmp_path / "out" / ("ValueSet-dup" + target)
    output.parent.mkdir()
    roundtrip._export(roundtrip.prepare_input(path), output, target, None, False)
    assert _read(output) == expected
