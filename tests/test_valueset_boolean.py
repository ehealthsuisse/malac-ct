import shutil
from pathlib import Path

import pytest

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "ValueSet-maximal.1.propcsv.csv"


def _prepare(tmp_path):
    input_file = tmp_path / FIXTURE.name
    shutil.copyfile(FIXTURE, input_file)
    return roundtrip.prepare_input(input_file)


def test_false_flags_of_concepts_stay_false(tmp_path):
    prepared = _prepare(tmp_path)

    concepts = {concept.code: concept for concept in prepared.get_concept()}

    assert concepts["a1"].abstract is False
    assert concepts["a1"].inactive is False
    assert concepts["a1"].exclude is False
    assert concepts["a2"].abstract is True
    assert concepts["a3"].inactive is True
    assert concepts["a4"].exclude is True


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
def test_immutable_false_survives_fhir(ending, tmp_path):
    prepared = _prepare(tmp_path)
    output_file = tmp_path / ("ValueSet-maximal" + ending)
    prepared.metadata_change_timestamp = "2019-04-02T00:00:00+00:00"
    roundtrip._export(prepared, output_file, ending, None, False)

    reimported = roundtrip.prepare_input(output_file)

    assert reimported.get_immutable() is False
