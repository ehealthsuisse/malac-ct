import shutil
from pathlib import Path

import pytest

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "ConceptMap-maximal.1.propcsv.csv"


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
def test_conceptmap_identifier_survives_fhir(ending, tmp_path):
    input_file = tmp_path / "in" / FIXTURE.name
    input_file.parent.mkdir()
    shutil.copyfile(FIXTURE, input_file)
    output_file = tmp_path / ("ConceptMap-maximal" + ending)

    roundtrip._export(roundtrip.prepare_input(input_file), output_file, ending, None, False)
    reimported = roundtrip.prepare_input(output_file)

    assert reimported.get_identifier() == ["1.2.40.0.10.6.34.1337"]
