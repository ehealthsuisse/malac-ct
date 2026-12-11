import shutil
import sys
from pathlib import Path

import pytest

import malac_ct

TEST_DIR = Path(__file__).resolve().parent
MINIMAL = TEST_DIR / "CodeSystem-minimal.1.propcsv.csv"
RICH = TEST_DIR / "CodeSystem-maximal.1.propcsv.csv"

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not available")


def _run_main(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["malac_ct.py", *arguments])
    malac_ct.main()


def _copy(fixture, tmp_path):
    target = tmp_path / fixture.name
    shutil.copyfile(fixture, target)
    return target


@needs_git
def test_check_keeps_the_input_and_writes_the_artefacts(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)
    before = input_file.read_bytes()

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"))

    out = capsys.readouterr().out
    assert input_file.read_bytes() == before
    assert (tmp_path / "CodeSystem-minimal.roundtrip").is_dir()
    assert "Round trip of" in out
    assert "@@" not in out


@needs_git
def test_roundtrip_dir_is_used(tmp_path, monkeypatch):
    input_file = _copy(MINIMAL, tmp_path)
    artefacts = tmp_path / "artefacts"

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"),
              "-rtDir", str(artefacts))

    assert (artefacts / "CodeSystem-minimal.normalize.diff").is_file()
    assert not (tmp_path / "CodeSystem-minimal.roundtrip").exists()


@needs_git
def test_rewrite_input_overwrites_the_input(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)
    before = input_file.read_bytes()

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"), "-rtI")
    out = capsys.readouterr().out

    assert " rewritten: " in out
    assert "@@" not in out
    assert input_file.read_bytes() != before
    assert b'"count"' in input_file.read_bytes()


@needs_git
def test_rewrite_input_prints_the_diff_on_request(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"), "-rtI", "-rtPrint")
    out = capsys.readouterr().out

    assert " rewritten: " in out
    assert "@@" in out
    assert '"count"' in out


@needs_git
def test_print_shows_the_diffs_of_the_formats(tmp_path, monkeypatch, capsys):
    input_file = _copy(RICH, tmp_path)

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-maximal.4.fhir.json"), "-rtPrint")
    out = capsys.readouterr().out

    assert "@@" in out
    assert '"contained"' in out


@needs_git
def test_print_shows_no_changes_of_the_input_without_rewrite(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"), "-rtPrint")

    assert "@@" not in capsys.readouterr().out


@needs_git
def test_rewritten_input_is_not_changed_again(tmp_path, monkeypatch, capsys):
    input_file = _copy(MINIMAL, tmp_path)
    arguments = ["-i", str(input_file), "-o", str(tmp_path / "CodeSystem-minimal.4.fhir.json"), "-rtI"]
    _run_main(monkeypatch, *arguments)
    rewritten = input_file.read_bytes()
    shutil.rmtree(tmp_path / "CodeSystem-minimal.roundtrip")
    capsys.readouterr()

    _run_main(monkeypatch, *arguments)

    assert input_file.read_bytes() == rewritten
    assert "Round trip check: no differences" in capsys.readouterr().out
    assert not (tmp_path / "CodeSystem-minimal.roundtrip").exists()


@needs_git
def test_rewrite_input_is_blocked_by_differences(tmp_path, monkeypatch, capsys):
    input_file = _copy(RICH, tmp_path)
    before = input_file.read_bytes()

    _run_main(monkeypatch, "-i", str(input_file), "-o", str(tmp_path / "CodeSystem-maximal.4.fhir.json"), "-rtI")
    out = capsys.readouterr().out

    assert input_file.read_bytes() == before
    assert "Input not rewritten" in out
    assert "@@" not in out
