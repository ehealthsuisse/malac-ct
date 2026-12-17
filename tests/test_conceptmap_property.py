import shutil
from pathlib import Path

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "ConceptMap-maximal.1.propcsv.csv"


def test_properties_used_only_in_targets_keep_their_type(tmp_path):
    input_file = tmp_path / "in" / FIXTURE.name
    input_file.parent.mkdir()
    shutil.copyfile(FIXTURE, input_file)
    written_file = tmp_path / "out" / FIXTURE.name
    written_file.parent.mkdir()

    roundtrip._export(roundtrip.prepare_input(input_file), written_file, ".1.propcsv.csv", None, False)
    reimported = roundtrip.prepare_input(written_file)

    types = {one_property.code: one_property.type
             for one_group in reimported.get_group()
             for one_element in one_group.element
             for one_target in one_element.target
             for one_property in one_target.property}
    assert types["weight"] == "integer"
    assert types["seen"] == "dateTime"
