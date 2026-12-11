import shutil
from pathlib import Path

import pytest

import prop_csv_and_master as pcam
import roundtrip

TEST_DIR = Path(__file__).resolve().parent
TEST_PROPCSV = TEST_DIR / "CodeSystem-maximal.1.propcsv.csv"

FHIR_JSON_WITH_QUANTITY = """{
  "resourceType": "CodeSystem",
  "id": "quantity",
  "url": "http://example.org/cs/quantity",
  "version": "1.0.0",
  "name": "quantity",
  "status": "draft",
  "content": "complete",
  "useContext": [
    {
      "code": {"system": "http://terminology.hl7.org/CodeSystem/usage-context-type", "code": "age"},
      "valueQuantity": {"value": 18, "unit": "years"}
    }
  ],
  "concept": [{"code": "a", "display": "A"}]
}
"""

def test_codeable_concept_with_several_codings_roundtrip():
    value = "http://a^^c1^One^~http://b^1.0^c2^Two^true|some text"

    assert str(pcam.CodeableConcept.from_string(value)) == value


@pytest.mark.parametrize("value", [
    "x^^a^b^|Quantity|a^^b^c^",
    "only",
    "a^b|CodeableConcept|x",
    "a^^b^c^|CodeableConcept|",
])
def test_usage_context_rejects_invalid_values(value):
    with pytest.raises(SystemExit):
        pcam.UsageContext.from_string(value)


@pytest.mark.parametrize("ending", [".4.fhir.json", ".4.fhir.xml"])
def test_fhir_keeps_usecontext_and_jurisdiction(ending, tmp_path):
    input_file = tmp_path / TEST_PROPCSV.name
    shutil.copyfile(TEST_PROPCSV, input_file)
    prepared = roundtrip.prepare_input(input_file)
    output_file = tmp_path / ("CodeSystem-maximal" + ending)
    roundtrip._export(prepared, output_file, ending, None, False)

    reimported = roundtrip.prepare_input(output_file)

    assert len(prepared.get_usecontext()) == 2
    assert len(prepared.get_jurisdiction()) == 2
    assert reimported.get_usecontext() == prepared.get_usecontext()
    assert reimported.get_jurisdiction() == prepared.get_jurisdiction()


def test_fhir_usecontext_with_quantity_is_rejected(tmp_path):
    input_file = tmp_path / "CodeSystem-quantity.4.fhir.json"
    input_file.write_text(FHIR_JSON_WITH_QUANTITY, encoding="utf-8")
    prepared = roundtrip.prepare_input(input_file)

    with pytest.raises(SystemExit):
        prepared.get_usecontext()
