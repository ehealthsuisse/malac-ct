"""Import of FHIR resources as they are published, with narrative, contained resources, umlauts and without system versions, see #31."""
import json
import os
import shutil
import subprocess
import sys
import types
import zipfile
from pathlib import Path

import pytest

import malac_ct
import prop_csv_and_master as pcam
import roundtrip

TEST_DIR = Path(__file__).resolve().parent
FIXTURE = TEST_DIR / "ValueSet-narrative.4.fhir.json"
TERMINOLOGIES = TEST_DIR / "terminologies.csv"
LOST = ["ValueSet.text", "ValueSet.contained",
           "ValueSet.extension (http://hl7.org/fhir/StructureDefinition/resource-lastReviewDate)",
           "ValueSet.meta"]

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _copy(tmp_path):
    return Path(shutil.copyfile(FIXTURE, tmp_path / FIXTURE.name))


def _get_lost_elements(input_file, directory):
    """The elements of the input the round trip check names."""
    return roundtrip.run_roundtrip(roundtrip.prepare_input(input_file), input_file, directory / "lost", output_endings=[]).lost_elements


def _run_main(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["malac_ct.py", *map(str, arguments)])
    malac_ct.main()


def _designations(file):
    resource = json.loads(file.read_text(encoding="utf-8"))
    return [designation["value"] for include in resource["compose"]["include"]
            for concept in include["concept"] for designation in concept.get("designation", [])]


def _get_elements(resource, path):
    elements = [resource]
    for name in path.split("."):
        elements = [one for element in elements for value in [element.get(name, [])] for one in (value if isinstance(value, list) else [value])]
    return elements


@pytest.mark.parametrize("skip_check", [True, False])
def test_published_valueset_is_converted_without_terminologies_list(skip_check, tmp_path, monkeypatch, capsys):
    output = tmp_path / "out" / FIXTURE.name
    output.parent.mkdir()

    _run_main(monkeypatch, "-i", _copy(tmp_path), "-o", output, *(["-rtSkip"] if skip_check else []))

    # the round trip check names the elements
    warning = "WARNING: the following elements of the input are not supported and get lost: "
    out = capsys.readouterr().out
    if skip_check:
        assert warning not in out
    else:
        assert sorted(out.split(warning)[1].splitlines()[0].split(", ")) == sorted(LOST)
    resource = json.loads(output.read_text(encoding="utf-8"))
    assert resource["title"] == "Rollen für Übersetzungen"
    assert _designations(output) == _designations(FIXTURE)
    assert "version" not in resource["compose"]["include"][0]


def test_lost_elements_are_named_for_xml(tmp_path):
    input_file = tmp_path / "ValueSet-narrative.4.fhir.xml"
    input_file.write_text("""<ValueSet xmlns="http://hl7.org/fhir"><id value="narrative"/>
        <meta><lastUpdated value="2024-06-01T10:00:00+02:00"/><source value="http://example.org/source"/><tag><code value="published"/></tag></meta>
        <text><status value="generated"/><div xmlns="http://www.w3.org/1999/xhtml">x</div></text>
        <contained><CodeSystem><id value="helper"/></CodeSystem></contained>
        <extension url="http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod"><valuePeriod><start value="2024-06-01"/></valuePeriod></extension>
        <extension url="http://hl7.org/fhir/StructureDefinition/resource-lastReviewDate"><valueDate value="2024-06-01"/></extension>
        <url value="http://example.org/ValueSet/narrative"/><status value="draft"/>
        <compose><include><system value="http://example.org/cs/roles"/><concept><code value="HCP"/></concept></include></compose></ValueSet>""", encoding="utf-8")

    assert sorted(_get_lost_elements(input_file, tmp_path)) == sorted(LOST)


@pytest.mark.parametrize("resource, elements, names", [
    ("ValueSet", {"compose": {"include": [{"system": "http://example.org/cs", "concept": [{"code": "a"}], "valueSet": ["http://example.org/ValueSet/other"]}]}},
     ["ValueSet.compose.include.valueSet"]),
    ("CodeSystem", {"content": "complete", "concept": [{"code": "a"}], "identifier": [
        {"system": "urn:ietf:rfc:3986", "value": "urn:oid:1.2.3", "type": {"text": "OID"}, "period": {"start": "2024"}}, {"value": "no-oid"}]},
     ["CodeSystem.identifier.type", "CodeSystem.identifier.period", "CodeSystem.identifier (no-oid)"]),
    ("ConceptMap", {"sourceUri": "http://example.org/a", "group": [{"sourceVersion": "1", "element": [{"code": "a", "target": [
        {"code": "b", "equivalence": "equal", "product": [{"property": "http://example.org/p", "value": "v"}]}]}]}]},
     ["ConceptMap.sourceUri", "ConceptMap.group.sourceVersion", "ConceptMap.group.element.target.product"])])
def test_every_lost_element_is_named(resource, elements, names, tmp_path):
    input_file = tmp_path / (resource + "-x.4.fhir.json")
    input_file.write_text(json.dumps({"resourceType": resource, "id": "x", "url": "http://example.org/x", "status": "draft", **elements}), encoding="utf-8")

    assert _get_lost_elements(input_file, tmp_path) == names


def test_only_the_lost_one_of_several_elements_is_named(tmp_path):
    input_file = tmp_path / "ValueSet-x.4.fhir.json"
    system = {"system": "http://example.org/cs", "version": "1"}
    concepts = [{"code": "a", "display": "A"}, {"code": "b", "display": "B"}]
    resource = {"resourceType": "ValueSet", "id": "x", "url": "http://example.org/x", "title": "Two  spaces", "status": "draft",
                "compose": {"include": [{**system, "concept": [concept]} for concept in concepts]},
                "expansion": {"timestamp": "2020-01-01T00:00:00Z", "contains": [{**system, "abstract": False, "inactive": False, **concept} for concept in concepts]}}
    input_file.write_text(json.dumps(resource), encoding="utf-8")

    # merged includes, a new timestamp, normalized text and an explicit false are no loss
    assert _get_lost_elements(input_file, tmp_path) == []

    # neither are removed duplicates
    resource["identifier"] = [{"value": "urn:oid:1.2.3"}, {"value": "no-oid"}]
    del resource["expansion"]
    resource["compose"]["include"] += [{**system, "concept": concepts[:1]}, {"valueSet": ["http://example.org/ValueSet/other"]}]
    input_file.write_text(json.dumps(resource), encoding="utf-8")
    assert sorted(_get_lost_elements(input_file, tmp_path)) == ["ValueSet.compose.include.valueSet", "ValueSet.identifier (no-oid)"]


UNKNOWN = {"url": "http://example.org/unknown", "valueString": "x"}
UNKNOWN_XML = '<extension url="http://example.org/unknown"><valueString value="x"/></extension>'
UNKNOWN_READ = {"url": "http://example.org/unknown-integer", "valueInteger": 5}


@pytest.mark.parametrize("resource, elements, paths", [
    ("ValueSet", {"_title": {"extension": [UNKNOWN]}, "title": "T", "meta": {"profile": ["http://example.org/p"], "extension": [UNKNOWN]}, "compose": {"include": [
        {"system": "http://example.org/cs", "version": "1", "extension": [UNKNOWN], "concept": [
            {"code": "a", "extension": [UNKNOWN], "designation": [{"value": "A", "extension": [UNKNOWN]}]}]}]}},
     ["title", "meta", "compose.include", "compose.include.concept", "compose.include.concept.designation"]),
    ("CodeSystem", {"content": "complete", "property": [{"code": "p", "type": "string", "extension": [UNKNOWN]}], "concept": [
        {"code": "a", "extension": [UNKNOWN], "property": [{"code": "p", "valueString": "1", "extension": [UNKNOWN]}]}]},
     ["property", "concept", "concept.property"]),
    ("ConceptMap", {"group": [{"element": [{"code": "a", "target": [{"code": "b", "equivalence": "equal", "extension": [UNKNOWN]}]}]}]},
     ["group.element.target"])])
def test_unknown_extensions_are_named_with_their_path(resource, elements, paths, tmp_path):
    input_file = tmp_path / (resource + "-x.4.fhir.json")
    input_file.write_text(json.dumps({"resourceType": resource, "id": "x", "url": "http://example.org/x", "status": "draft", **elements}), encoding="utf-8")

    assert sorted(name for name in _get_lost_elements(input_file, tmp_path) if ".extension (" in name) \
        == sorted(resource + "." + path + ".extension (http://example.org/unknown)" for path in paths)
    # the extension is skipped, before it made writing propCSV fail
    roundtrip._export(roundtrip.prepare_input(input_file), tmp_path / (resource + "-x.1.propcsv.csv"), ".1.propcsv.csv", None, False)


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
def test_nested_concepts_are_named(ending, tmp_path):
    """The concepts of a hierarchy are not read."""
    input_file = tmp_path / ("CodeSystem-x" + ending)
    if ending == ".4.fhir.json":
        input_file.write_text(json.dumps({"resourceType": "CodeSystem", "id": "x", "url": "http://example.org/x", "status": "draft", "content": "complete",
                                          "concept": [{"code": "a", "concept": [{"code": "b", "concept": [{"code": "c"}]}]}]}), encoding="utf-8")
    else:
        input_file.write_text("""<CodeSystem xmlns="http://hl7.org/fhir"><id value="x"/><url value="http://example.org/x"/><status value="draft"/><content value="complete"/>
            <concept><code value="a"/><concept><code value="b"/><concept><code value="c"/></concept></concept></concept></CodeSystem>""", encoding="utf-8")

    assert _get_lost_elements(input_file, tmp_path) == ["CodeSystem.concept (b, c)"]


def test_unknown_extensions_are_named_for_xml(tmp_path):
    input_file = tmp_path / "ValueSet-x.4.fhir.xml"
    input_file.write_text("""<ValueSet xmlns="http://hl7.org/fhir"><id value="x"/><url value="http://example.org/x"/><title value="T">%s</title><status value="draft"/>
        <compose><include><system value="http://example.org/cs"/><concept>%s<code value="a"/></concept></include></compose></ValueSet>""" % (UNKNOWN_XML, UNKNOWN_XML), encoding="utf-8")

    assert _get_lost_elements(input_file, tmp_path) == [
        "ValueSet.title.extension (http://example.org/unknown)", "ValueSet.compose.include.concept.extension (http://example.org/unknown)"]


def _write_with_extension(directory, resource, extension):
    """A CodeSystem or ValueSet with one concept that has the extension."""
    concept = [{"code": "a", "display": "A", "extension": [extension]}]
    elements = {"content": "complete", "concept": concept} if resource == "CodeSystem" \
        else {"compose": {"include": [{"system": "http://example.org/cs", "version": "1", "concept": concept}]}}
    input_file = directory / (resource + "-x.4.fhir.json")
    input_file.write_text(json.dumps({
        "resourceType": resource, "id": "x", "url": "http://example.org/x", "version": "1", "name": "X", "title": "X", "status": "draft", "date": "2026-01-01",
        "description": "X", "identifier": [{"system": "urn:ietf:rfc:3986", "value": "urn:oid:1.2.3"}], **elements}), encoding="utf-8")
    return input_file


@pytest.mark.parametrize("ending", malac_ct.listOClasses)
@pytest.mark.parametrize("resource", ["CodeSystem", "ValueSet"])
def test_unknown_extension_is_kept_or_named_for_every_format(resource, ending, tmp_path, monkeypatch, capsys):
    """An unknown extension with a supported type is read, but not every format can contain it."""
    input_file = _write_with_extension(tmp_path, resource, UNKNOWN_READ)
    output = tmp_path / (resource + "-out" + ending)
    monkeypatch.setattr(pcam.PropCsvAndMaster, "gainOidFromCanonical", lambda self, canonical: "1.2.4")

    _run_main(monkeypatch, "-i", input_file, "-o", output, "-rtSkip", "-lang", "en")

    if ending.endswith(".xlsx"):
        with zipfile.ZipFile(output) as workbook:
            content = "".join(workbook.read(name).decode("utf-8") for name in workbook.namelist())
    else:
        content = output.read_text(encoding="utf-8")
    is_kept = UNKNOWN_READ["url"] in content
    assert is_kept == (ending in malac_ct.allExtensionsSupportedClasses)
    warning = "were not written to " + ending + ": concept.extension (" + UNKNOWN_READ["url"] + ")"
    assert (warning in capsys.readouterr().err) == (not is_kept)


@needs_git
def test_rewritten_input_names_the_removed_unknown_extension(tmp_path, monkeypatch, capsys):
    input_file = _write_with_extension(tmp_path, "ValueSet", UNKNOWN_READ)

    _run_main(monkeypatch, "-i", input_file, "-o", tmp_path / "ValueSet-x.1.propcsv.csv", "-rtI")

    captured = capsys.readouterr()
    assert " rewritten: " in captured.out
    assert "were removed from the input: ValueSet.compose.include.concept.extension (http://example.org/unknown-integer)" in captured.out
    # propCSV itself contains the extension
    assert "were not written to" not in captured.err


@pytest.mark.parametrize("element", ["ValueSet.compose.include", "ValueSet.compose.include.concept", "ValueSet.expansion.contains", "CodeSystem.concept"])
def test_new_extension_only_needs_a_class_and_an_entry_in_extensions_dict(element, tmp_path, monkeypatch, capsys):
    """The writers of FHIR and FSH get the elements from the class of the extension."""
    module = types.ModuleType("ext_test")
    module.Example = type("Example", (), {"extension_canonical": UNKNOWN_READ["url"], "context": (element,), "allow_export_multiple": False})
    monkeypatch.setitem(sys.modules, "ext_test", module)
    monkeypatch.setitem(malac_ct.extensions_dict, UNKNOWN_READ["url"], ["ext_test", "Example"])
    resource, _, path = element.partition(".")
    input_file = _write_with_extension(tmp_path, resource, UNKNOWN_READ)

    output = tmp_path / "out.4.fhir.json"
    _run_main(monkeypatch, "-i", input_file, "-o", output, "-rtSkip")
    written = {name: [one["extension"] for one in _get_elements(json.loads(output.read_text(encoding="utf-8")), name) if "extension" in one]
               for name in ("compose.include", "compose.include.concept", "expansion.contains", "concept")}
    assert {name for name, extensions in written.items() if extensions} == {path}
    assert written[path] == [[UNKNOWN_READ]]

    for ending in (".1.fsh", ".2.fsh"):
        output = tmp_path / ("out" + ending)
        _run_main(monkeypatch, "-i", input_file, "-o", output, "-rtSkip")
        assert output.read_text(encoding="utf-8").count(UNKNOWN_READ["url"]) == 1

    assert "were not written to" not in capsys.readouterr().err


def test_all_known_extensions_state_their_elements():
    for url in malac_ct.extensions_dict:
        assert malac_ct.get_extension_context(url)


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
@pytest.mark.parametrize("resource", ["CodeSystem", "ValueSet", "ConceptMap"])
def test_own_fhir_output_loses_nothing(resource, ending, tmp_path):
    prepared = roundtrip.prepare_input(TEST_DIR / (resource + "-maximal.1.propcsv.csv"))
    output = tmp_path / (resource + "-maximal" + ending)
    roundtrip._export(prepared, output, ending, None, False)
    if resource == "ConceptMap":
        assert "extension-ConceptMap.property" in output.read_text(encoding="utf-8")

    assert _get_lost_elements(output, tmp_path) == []


@needs_git
def test_rewritten_input_names_the_removed_elements(tmp_path, monkeypatch, capsys):
    input_file = _copy(tmp_path)

    _run_main(monkeypatch, "-i", input_file, "-o", tmp_path / "ValueSet-narrative.1.propcsv.csv", "-rtI")

    out = capsys.readouterr().out
    assert sorted(out.split("were removed from the input: ")[1].splitlines()[0].split(", ")) == sorted(LOST)
    rewritten = json.loads(input_file.read_text(encoding="utf-8"))
    assert not {"text", "contained"} & rewritten.keys()
    assert [extension["url"] for extension in rewritten["extension"]] == ["http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod"]
    assert not {"lastUpdated", "source", "tag"} & rewritten.get("meta", {}).keys()
    assert _designations(input_file) == _designations(FIXTURE)


def test_files_are_read_as_utf8_on_every_platform(tmp_path):
    """Python reports every file that is opened with the encoding of the platform, so the error of Windows is found on Linux too."""
    terminologies = Path(shutil.copyfile(TERMINOLOGIES, tmp_path / "terminologies.csv"))
    text = terminologies.read_text(encoding="utf-8")
    assert "Alpha system" in text
    terminologies.write_text(text.replace("Alpha system", "Müller System"), encoding="utf-8", newline="")
    output = tmp_path / "out" / FIXTURE.name
    output.parent.mkdir()
    environment = {key: value for key, value in os.environ.items() if key != "PYTHONUTF8"}

    for _ in range(2):
        completed = subprocess.run(
            [sys.executable, "-X", "utf8=0", "-X", "warn_default_encoding", "-W", "error::EncodingWarning", str(TEST_DIR.parent / "malac_ct.py"),
             "-i", str(_copy(tmp_path)), "-o", str(output), "-rtSkip", "-appndProcTermTo", str(terminologies)],
            capture_output=True, env=environment)
        assert completed.returncode == 0, completed.stderr.decode("utf-8", errors="replace")

    assert _designations(output) == _designations(FIXTURE)
    rows = terminologies.read_text(encoding="utf-8")
    assert "Müller System" in rows
    assert "Rollen für Übersetzungen" in rows


def test_oid_lookup_still_needs_the_terminologies_list(tmp_path, monkeypatch):
    output = tmp_path / "ValueSet-narrative.1.outdatedcsv.csv"

    with pytest.raises(SystemExit) as error:
        _run_main(monkeypatch, "-i", _copy(tmp_path), "-o", output, "-rtSkip")

    assert "-appndProcTermTo" in str(error.value.code)
    # a failed export leaves no empty file
    assert not output.exists()
