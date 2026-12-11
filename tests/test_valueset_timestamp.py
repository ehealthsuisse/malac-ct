import shutil
import sys
from pathlib import Path

import malac_ct
import roundtrip

FIXTURE = Path(__file__).resolve().parent / "ValueSet-maximal.1.propcsv.csv"


def test_prepared_input_has_an_expansion_timestamp(tmp_path):
    input_file = tmp_path / FIXTURE.name
    shutil.copyfile(FIXTURE, input_file)

    prepared = roundtrip.prepare_input(input_file)

    assert prepared.metadata_change_timestamp


def test_conversion_without_terminology_list_writes_the_expansion_timestamp(tmp_path, monkeypatch):
    input_file = tmp_path / FIXTURE.name
    shutil.copyfile(FIXTURE, input_file)
    output_file = tmp_path / "ValueSet-maximal.4.fhir.json"
    monkeypatch.setattr(sys, "argv", ["malac_ct.py", "-i", str(input_file), "-o", str(output_file), "-rtSkip",
                                      "-convTs", "2019-04-02T00:00:00.0000Z"])

    malac_ct.main()

    assert "2019-04-02T00:00:00" in output_file.read_text(encoding="utf-8")
