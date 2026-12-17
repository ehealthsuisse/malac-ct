import shutil
from pathlib import Path

import pytest

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "CodeSystem-maximal.1.propcsv.csv"


def _prepare(tmp_path, text=None):
    input_file = tmp_path / FIXTURE.name
    if text is None:
        shutil.copyfile(FIXTURE, input_file)
    else:
        input_file.write_text(text, encoding="utf-8", newline="")
    return roundtrip.prepare_input(input_file)


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
def test_booleans_survive_fhir(ending, tmp_path):
    prepared = _prepare(tmp_path)
    output_file = tmp_path / ("CodeSystem-maximal" + ending)
    roundtrip._export(prepared, output_file, ending, None, False)

    reimported = roundtrip.prepare_input(output_file)

    assert reimported.get_casesensitive() is True
    assert reimported.get_compositional() is False
    assert reimported.get_versionneeded() is False
    assert reimported.get_experimental() is False

    properties = {concept.code: {one.code: one.value for one in concept.property} for concept in reimported.get_concept()}
    assert properties["my1234"]["active"] == "true"
    assert properties["my1234"]["flag"] == "true"
    assert properties["my3456"]["active"] == "false"
    assert str(properties["my3456"]["weight"]) == "0"


def test_invalid_boolean_is_rejected(tmp_path):
    valid = '"R";"true";"http://example.org/ValueSet/test-all"'
    text = FIXTURE.read_text(encoding="utf-8")
    assert valid in text
    prepared = _prepare(tmp_path, text.replace(valid, valid.replace('"true"', '"yes"')))

    with pytest.raises(SystemExit) as error:
        roundtrip._export(prepared, tmp_path / "CodeSystem-maximal.4.fhir.json", ".4.fhir.json", None, False)

    assert "caseSensitive" in str(error.value.code)
