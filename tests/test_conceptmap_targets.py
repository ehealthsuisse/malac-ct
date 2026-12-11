import shutil
from pathlib import Path

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "ConceptMap-maximal.1.propcsv.csv"


def _elements(prepared):
    return [(one_element.code, len(one_element.target)) for one_group in prepared.get_group() for one_element in one_group.element]


def test_element_with_several_targets_stays_one_element(tmp_path):
    input_file = tmp_path / "in" / FIXTURE.name
    input_file.parent.mkdir()
    shutil.copyfile(FIXTURE, input_file)
    written_file = tmp_path / "out" / FIXTURE.name
    written_file.parent.mkdir()
    prepared = roundtrip.prepare_input(input_file)

    roundtrip._export(prepared, written_file, ".1.propcsv.csv", None, False)

    assert _elements(prepared)[0] == ("a1", 2)
    assert _elements(roundtrip.prepare_input(written_file)) == _elements(prepared)
