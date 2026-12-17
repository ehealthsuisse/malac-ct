import shutil
from pathlib import Path

import roundtrip

TEST_DIR = Path(__file__).resolve().parent


def _written(fixture_name, tmp_path):
    input_file = tmp_path / fixture_name
    shutil.copyfile(TEST_DIR / fixture_name, input_file)
    prepared = roundtrip.prepare_input(input_file)
    output_file = tmp_path / ("out." + fixture_name)
    roundtrip._export(prepared, output_file, ".1.propcsv.csv", None, False)
    return output_file.read_text(encoding="utf-8")


def test_valueset_has_no_count(tmp_path):
    assert '"count"' not in _written("ValueSet-minimal.1.propcsv.csv", tmp_path)


def test_codesystem_keeps_its_count(tmp_path):
    assert '"count"' in _written("CodeSystem-minimal.1.propcsv.csv", tmp_path)
