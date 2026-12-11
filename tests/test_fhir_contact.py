import json
from pathlib import Path

import pytest

import roundtrip

FIXTURE = Path(__file__).resolve().parent / "CodeSystem-maximal.1.propcsv.csv"
CONTACT_POINT = "email^support@example.org^work^1^2019-01-01^2029-12-31"


@pytest.mark.parametrize("period_start, period_end", [
    ("2019-01-01", "2029-12-31"),
    ("2019-01-01", ""),
    ("", "2029-12-31"),
    ("", ""),
])
def test_fhir_contact_point_period(period_start, period_end, tmp_path):
    text = FIXTURE.read_text(encoding="utf-8")
    assert CONTACT_POINT in text
    input_file = tmp_path / FIXTURE.name
    input_file.write_text(text.replace(CONTACT_POINT, "email^support@example.org^work^1^" + period_start + "^" + period_end),
                          encoding="utf-8", newline="")

    prepared = roundtrip.prepare_input(input_file)
    output_file = tmp_path / "CodeSystem-maximal.4.fhir.json"
    roundtrip._export(prepared, output_file, ".4.fhir.json", None, False)

    contact_point = json.loads(output_file.read_text(encoding="utf-8"))["contact"][0]["telecom"][0]
    assert contact_point["system"] == "email"
    assert contact_point["value"] == "support@example.org"
    assert contact_point["use"] == "work"
    assert int(contact_point["rank"]) == 1

    expected_period = {}
    if period_start:
        expected_period["start"] = period_start
    if period_end:
        expected_period["end"] = period_end
    assert contact_point.get("period", {}) == expected_period
