import shutil
import sys
from pathlib import Path

import pytest

import malac_ct

MINIMAL = Path(__file__).resolve().parent / "CodeSystem-minimal.1.propcsv.csv"


def _run_main(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["malac_ct.py", *arguments])
    malac_ct.main()


def _copy(fixture, tmp_path):
    target = tmp_path / fixture.name
    shutil.copyfile(fixture, target)
    return target


def test_skip_roundtrip_runs_no_check(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)
    output_file = tmp_path / "CodeSystem-minimal.4.fhir.json"

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(output_file), "-rtSkip")

    assert output_file.is_file()
    assert not (tmp_path / "CodeSystem-minimal.roundtrip").exists()
    assert "Round trip" not in capsys.readouterr().out


def test_print_can_not_be_used_with_skip(tmp_path, monkeypatch):
    input_file = _copy(MINIMAL, tmp_path)

    with pytest.raises(SystemExit) as error:
        _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"), "-rtSkip", "-rtPrint")

    assert error.value.code != 0


def test_skip_roundtrip_can_not_rewrite_the_input(tmp_path, monkeypatch):
    input_file = _copy(MINIMAL, tmp_path)
    before = input_file.read_bytes()

    with pytest.raises(SystemExit) as error:
        _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"),
                  "-rtSkip", "-rtI")

    assert error.value.code != 0
    assert input_file.read_bytes() == before
