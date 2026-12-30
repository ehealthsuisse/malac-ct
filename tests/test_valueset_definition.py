"""Filters, whole code systems and expansions of a ValueSet, see #34."""
import copy
import json

import pytest

import malac_ct
import roundtrip

CS = "http://example.org/CodeSystem/"
TABLES = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx"]
FHIR = [".4.fhir.json", ".4.fhir.xml"]
OTHER = [".1.fsh", ".2.fsh", ".2.claml.xml", ".3.claml.xml", ".1.outdatedcsv.csv", ".2.outdatedcsv.csv", ".1.svsextelga.xml", ".2.svsextelga.xml"]
READ_DIFFERENTLY = "These concepts will be read differently: "
NOT_WRITTEN = "filters and whole code systems are not supported and were not written to "


def _filter(value="1", op="is-a", name="concept"):
    return {"property": name, "op": op, "value": value}


def _contains(code, system="big", **elements):
    return {"system": CS + system, "version": "1", "code": code, "display": code.upper(), **elements}


LISTED = {"system": CS + "small", "version": "1", "concept": [{"code": "a", "display": "A"}]}
FILTER = {"system": CS + "big", "version": "1", "filter": [_filter()]}
WHOLE = {"system": CS + "big", "version": "1"}
OTHER_FILTER = {"system": CS + "other", "version": "1", "filter": [_filter()]}

# name: compose, contains of the expansion
CASES = {
    "filter": ({"include": [FILTER]}, None),
    "whole system": ({"include": [WHOLE]}, None),
    "concept and filter": ({"include": [LISTED, FILTER]}, None),
    "concept and whole system": ({"include": [LISTED, WHOLE]}, None),
    "excluded filter": ({"include": [LISTED], "exclude": [FILTER]}, None),
    "excluded whole system": ({"include": [LISTED], "exclude": [WHOLE]}, None),
    "and, or, |": ({"include": [{**FILTER, "filter": [_filter(), _filter("x|y", "=", "status")]}, {**FILTER, "filter": [_filter("2")]}]}, None),
    "same system listed and filtered, second filter": ({"include": [{**WHOLE, "concept": [{"code": "b", "display": "B"}]}, FILTER, OTHER_FILTER]}, None),
    "single concepts in the filter, see readme": ({"include": [{**WHOLE, "filter": [_filter("<< 73211009 |Diabetes mellitus| OR 38341003 |Hypertensive disorder| OR 195967001 |Asthma|", "=", "constraint")]}]}, None),
    "filter and expansion": ({"include": [FILTER]}, [_contains("x"), _contains("y")]),
    "whole system and expansion": ({"include": [WHOLE]}, [_contains("x")]),
    "concept, filter and expansion": ({"include": [LISTED, FILTER]}, [_contains("a", "small"), _contains("x")]),
    "excluded concept of the filter": ({"include": [FILTER], "exclude": [{**WHOLE, "concept": [{"code": "c", "display": "C"}]}]}, [_contains("x")]),
    "hierarchical expansion": ({"include": [FILTER]}, [_contains("x", abstract=True, contains=[_contains("y", contains=[_contains("z")])]), _contains("w")]),
}

# a table can not contain these ones completely, the last element is the expected warning
SAME_SYSTEM = {"include": [{**WHOLE, "concept": [{"code": "b", "display": "B"}]}, FILTER]}
NOT_DERIVABLE_CASES = {
    "same system listed and filtered": (SAME_SYSTEM, None, "b (compose -> expansion)"),
    "same system listed and filtered with expansion": (SAME_SYSTEM, [_contains("b"), _contains("x")], "b (compose|expansion -> expansion)"),
    "concept missing in the expansion": ({"include": [LISTED, FILTER]}, [_contains("x")], "a (compose -> compose|expansion)"),
    "filter without a result": ({"include": [LISTED, FILTER]}, [_contains("a", "small")], "a (compose|expansion -> compose)"),
    "one of two filters without a result": ({"include": [FILTER, OTHER_FILTER]}, [_contains("x")], "x (expansion -> compose)"),
}


def _write(directory, compose, contains):
    resource = {"resourceType": "ValueSet", "id": "def", "url": "http://example.org/ValueSet/def", "version": "1", "name": "Def", "title": "Def",
                "status": "draft", "compose": compose}
    if contains:
        resource["expansion"] = {"timestamp": "2026-01-01T00:00:00Z", "contains": contains}
    directory.mkdir(parents=True, exist_ok=True)
    input_file = directory / "ValueSet-def.4.fhir.json"
    input_file.write_text(json.dumps(resource), encoding="utf-8")
    return input_file


def _convert(input_file, ending, directory):
    directory.mkdir()
    output = directory / ("ValueSet-def" + ending)
    roundtrip._export(roundtrip.prepare_input(input_file), output, ending, None, False)
    return output


def _content(file):
    """compose and expansion without the order of the includes and concepts in the compose, it has no meaning in FHIR"""
    resource = json.loads(file.read_text(encoding="utf-8"))
    compose = copy.deepcopy(resource.get("compose") or {})
    result = {}
    for key, includes in compose.items():
        for include in includes:
            if "concept" in include:
                include["concept"].sort(key=lambda concept: concept["code"])
        result[key] = sorted(includes, key=lambda include: json.dumps(include, sort_keys=True))
    return result, resource.get("expansion", {}).get("contains")


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("ending", TABLES + FHIR)
def test_definition_and_expansion_survive(case, ending, tmp_path, capsys):
    input_file = _write(tmp_path / "in", *CASES[case])

    converted = _convert(input_file, ending, tmp_path / "out")
    back = _convert(converted, ".4.fhir.json", tmp_path / "back")

    assert _content(back) == _content(input_file)
    assert "WARNING" not in capsys.readouterr().err


@pytest.mark.parametrize("case", NOT_DERIVABLE_CASES)
def test_not_derivable_concepts_are_named_and_the_input_is_kept(case, tmp_path, monkeypatch, capsys):
    compose, contains, warning = NOT_DERIVABLE_CASES[case]
    input_file = _write(tmp_path / "in", compose, contains)
    before = input_file.read_bytes()

    # nothing is lost between the FHIR formats
    for ending in FHIR:
        assert _content(_convert(_convert(input_file, ending, tmp_path / ("out" + ending)), ".4.fhir.json", tmp_path / ("back" + ending))) == _content(input_file)
    assert READ_DIFFERENTLY not in capsys.readouterr().err

    for ending in TABLES:
        _convert(input_file, ending, tmp_path / ("out" + ending))
        assert READ_DIFFERENTLY + warning + "\n" in capsys.readouterr().err

    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(input_file), "-o", str(tmp_path / "ValueSet-def.1.propcsv.csv"), "-rtI"])
    malac_ct.main()
    assert "Input not rewritten" in capsys.readouterr().out
    assert input_file.read_bytes() == before


@pytest.mark.parametrize("case", CASES)
def test_rewritten_input_keeps_the_definition(case, tmp_path, monkeypatch, capsys):
    input_file = _write(tmp_path / "in", *CASES[case])
    before = _content(input_file)

    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(input_file), "-o", str(tmp_path / "ValueSet-def.1.propcsv.csv"), "-rtI"])
    malac_ct.main()

    assert " rewritten: " in capsys.readouterr().out
    assert _content(input_file) == before


@pytest.mark.parametrize("ending", OTHER)
@pytest.mark.parametrize("case, listed", [
    ("filter and expansion", {"include": [{**WHOLE, "concept": [{"code": "x", "display": "X"}, {"code": "y", "display": "Y"}]}]}),
    ("concept and filter", {"include": [LISTED]}),
    ("concept and whole system", {"include": [LISTED]}),
    ("excluded filter", {"include": [LISTED]}),
])
def test_other_formats_only_get_the_concepts(case, listed, ending, tmp_path):
    """They get exactly the same as for a ValueSet that only lists the concepts, with or without an expansion."""
    compose, contains = CASES[case]
    outputs = []
    for name, one_compose in (("filter", compose), ("listed", listed)):
        prepared = roundtrip.prepare_input(_write(tmp_path / name, one_compose, contains))
        prepared.metadata_change_timestamp = "2026-01-01T00:00:00Z"
        prepared.gainOidFromCanonical = prepared.gainOidFromName = lambda name: "1.2.3"
        prepared.filename = "ValueSet-def.4.fhir.json"
        output = tmp_path / (name + ending)
        roundtrip._export(prepared, output, ending, "en", False)
        outputs.append(output.read_text(encoding="utf-8"))
        # the input is not changed, the filter can still be written in another format
        assert any(concept.is_definition() for concept in prepared.get_concept()) == (name == "filter")

    assert outputs[0] == outputs[1]
    assert "is-a" not in outputs[0]


@pytest.mark.parametrize("case", ["filter and expansion", "concept and filter", "concept and whole system"])
def test_formats_without_the_definition_are_named(case, tmp_path, monkeypatch, capsys):
    input_file = _write(tmp_path / "in", *CASES[case])
    # the file endings that need an OID are left out, the example has none
    monkeypatch.setattr(malac_ct, "listOClasses", {ending: value for ending, value in malac_ct.listOClasses.items() if ending in TABLES + FHIR + OTHER[:3]})
    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(input_file), "-rtSkip"])
    malac_ct.main()

    error = capsys.readouterr().err
    assert error.count(NOT_WRITTEN) == 1
    named = error.split(NOT_WRITTEN)[1].split(", only the concepts")[0].split(", ")
    assert sorted(named) == sorted(OTHER[:3])


def test_nothing_is_named_without_a_definition(tmp_path, monkeypatch, capsys):
    input_file = _write(tmp_path / "in", {"include": [LISTED]}, None)
    monkeypatch.setattr("sys.argv", ["malac_ct.py", "-i", str(input_file), "-o", str(tmp_path / "ValueSet-def.1.fsh"), "-rtSkip"])
    malac_ct.main()
    assert NOT_WRITTEN not in capsys.readouterr().err


def test_reference_to_another_valueset_is_not_widened(tmp_path):
    """valueSet is not supported. Without it, the include would contain the whole code system."""
    include = {**WHOLE, "valueSet": ["http://example.org/ValueSet/other"]}

    without = _convert(_write(tmp_path / "in", {"include": [LISTED, include]}, None), ".4.fhir.json", tmp_path / "out")
    assert _content(without)[0] == {"include": [LISTED]}

    # with an expansion its concepts are listed instead, like before
    expanded = _convert(_write(tmp_path / "in", {"include": [include, FILTER]}, [_contains("x")]), ".4.fhir.json", tmp_path / "expanded")
    assert _content(expanded) == ({"include": [{**WHOLE, "concept": [{"code": "x", "display": "X"}]}]}, [_contains("x")])


def _write_table(tmp_path, *rows, header=("system", "version", "code", "display", "filter", "abstract")):
    file = tmp_path / "ValueSet-def.1.propcsv.csv"
    lines = [["resource", "id", "url", "version", "name", "title", "status"], ["ValueSet", "def", "http://example.org/ValueSet/def", "1", "Def", "Def", "draft"], None,
             header, *rows]
    file.write_text("\r\n".join(";".join('"' + cell + '"' for cell in line) if line else "" for line in lines), encoding="utf-8", newline="")
    return file


def test_table_shows_how_the_concepts_are_read(tmp_path, capsys):
    file = _write_table(tmp_path, [CS + "small", "1", "a", "A", "", ""], [CS + "big", "1", "", "", "concept|is-a|1", ""], [CS + "big", "1", "x", "X", "", ""])

    assert _content(_convert(file, ".4.fhir.json", tmp_path / "out")) == _content(_write(tmp_path / "expected", *CASES["concept, filter and expansion"]))
    assert "the concepts of " + CS + "big are read as the expansion" in capsys.readouterr().out


@pytest.mark.parametrize("abstract", ["", "true"])
def test_missing_expansion_is_warned_if_something_gets_lost(abstract, tmp_path, capsys):
    file = _write_table(tmp_path, [CS + "small", "1", "a", "A", "", abstract], [CS + "big", "1", "", "", "concept|is-a|1", ""])

    assert _content(_convert(file, ".4.fhir.json", tmp_path / "out")) == _content(_write(tmp_path / "expected", *CASES["concept and filter"]))
    assert ("no complete expansion" in capsys.readouterr().err) == bool(abstract)


def test_concepts_are_listed_if_a_second_filter_has_no_concepts(tmp_path):
    file = _write_table(tmp_path, [CS + "big", "1", "", "", "concept|is-a|1", ""], [CS + "other", "1", "", "", "concept|is-a|1", ""], [CS + "big", "1", "b", "B", "", ""])

    expected = CASES["same system listed and filtered, second filter"]
    assert _content(_convert(file, ".4.fhir.json", tmp_path / "out")) == _content(_write(tmp_path / "expected", *expected))


def test_child_of_an_excluded_concept_is_kept(tmp_path):
    file = _write_table(tmp_path, [CS + "big", "1", "", "", "concept|is-a|1", "", "", ""], [CS + "small", "1", "a", "A", "", "true", "", ""],
                        [CS + "big", "1", "x", "X", "", "", "a", CS + "small"],
                        header=("system", "version", "code", "display", "filter", "exclude", "parent", "parentSystem"))

    assert _content(_convert(file, ".4.fhir.json", tmp_path / "out")) == ({"include": [FILTER], "exclude": [LISTED]}, [_contains("x")])


def test_filter_without_a_system_does_not_fail(tmp_path, capsys):
    file = _write_table(tmp_path, ["", "", "", "", "concept|is-a|1", ""], ["", "", "x", "X", "", ""], [CS + "big", "1", "", "", "", ""], [CS + "big", "1", "y", "Y", "", ""])

    _convert(file, ".4.fhir.json", tmp_path / "out")
    assert "the concepts of a missing system, " + CS + "big are read as the expansion" in capsys.readouterr().out


def test_invalid_filter_is_reported(tmp_path):
    with pytest.raises(SystemExit) as error:
        roundtrip.prepare_input(_write_table(tmp_path, [CS + "big", "1", "", "", "concept|is-a", ""]))
    assert "Invalid filter" in str(error.value.code)


@pytest.mark.parametrize("case", CASES)
def test_table_has_no_additional_column(case, tmp_path):
    converted = _convert(_write(tmp_path / "in", *CASES[case]), ".1.propcsv.csv", tmp_path / "out")
    header = converted.read_text(encoding="utf-8").split("\n")[3]
    assert set(header.strip().replace('"', "").split(";")) <= {"system", "version", "code", "display", "parent", "parentSystem", "filter", "abstract", "exclude"}
