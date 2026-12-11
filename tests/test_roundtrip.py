import shutil
from pathlib import Path

import pytest

import prop_csv_and_master
import roundtrip

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not available")

TEST_DIR = Path(__file__).resolve().parent
TEST_PROPCSV = TEST_DIR / "CodeSystem-maximal.1.propcsv.csv"


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


@needs_git
def test_identical_files_have_no_diff(tmp_path):
    _write(tmp_path / "left" / "x.txt", "a\nb\n")
    _write(tmp_path / "right" / "x.txt", "a\nb\n")
    diff_file = tmp_path / "x.diff"

    result = roundtrip.diff_files(tmp_path / "left" / "x.txt", tmp_path / "right" / "x.txt", diff_file, "A0", "A1")

    assert result.identical
    assert result.diff_file is None
    assert not diff_file.exists()


@needs_git
def test_different_files_are_counted_and_written(tmp_path):
    _write(tmp_path / "left" / "x.txt", "a\nb\nc\n")
    _write(tmp_path / "right" / "x.txt", "a\nB\nc\nd\n")
    diff_file = tmp_path / "x.diff"

    result = roundtrip.diff_files(tmp_path / "left" / "x.txt", tmp_path / "right" / "x.txt", diff_file, "A0", "A1")

    assert not result.identical
    assert (result.added, result.removed) == (2, 1)
    diff_text = diff_file.read_text(encoding="utf-8")
    assert "A0/x.txt" in diff_text and "A1/x.txt" in diff_text


@needs_git
def test_stale_diff_file_is_removed_when_files_are_identical(tmp_path):
    _write(tmp_path / "left" / "x.txt", "a\n")
    _write(tmp_path / "right" / "x.txt", "a\n")
    diff_file = tmp_path / "x.diff"
    _write(diff_file, "old")

    roundtrip.diff_files(tmp_path / "left" / "x.txt", tmp_path / "right" / "x.txt", diff_file, "A0", "A1")

    assert not diff_file.exists()


@needs_git
def test_xlsx_is_compared_sheet_by_sheet(tmp_path):
    xlsxwriter = pytest.importorskip("xlsxwriter")
    pytest.importorskip("pandas")
    pytest.importorskip("openpyxl")

    def write_xlsx(path, meta_value):
        path.parent.mkdir(parents=True, exist_ok=True)
        workbook = xlsxwriter.Workbook(str(path))
        meta = workbook.add_worksheet("meta")
        data = workbook.add_worksheet("data")
        meta.write_string(0, 0, "id")
        meta.write_string(0, 1, meta_value)
        data.write_string(0, 0, "code")
        data.write_string(1, 0, "007")
        workbook.close()

    write_xlsx(tmp_path / "left" / "x.xlsx", "one")
    write_xlsx(tmp_path / "right" / "x.xlsx", "two")
    diff_file = tmp_path / "x.diff"

    result = roundtrip.diff_files(tmp_path / "left" / "x.xlsx", tmp_path / "right" / "x.xlsx", diff_file, "A0", "A1")

    assert not result.identical
    assert (result.added, result.removed) == (1, 1)
    diff_text = diff_file.read_text(encoding="utf-8")
    assert "x.xlsx.meta.csv" in diff_text
    assert "x.xlsx.data.csv" not in diff_text


def test_fixture_is_valid_propcsv():
    parsed = prop_csv_and_master.PropCsvAndMaster.parse(str(TEST_PROPCSV))

    assert parsed.get_resource() == "CodeSystem"
    assert parsed.get_url() == "http://myFancy.url"
    assert [one_concept.code for one_concept in parsed.get_concept()] == ["my1234", "my2345", "my3456", "my4567"]
    assert parsed.get_identifier() == ["1.2.40.0.10.6.34.1337"]
    assert len(parsed.get_usecontext()) == 2
    assert len(parsed.get_jurisdiction()) == 2


def test_run_roundtrip_smoke_propcsv(tmp_path):
    input_file = tmp_path / "in" / TEST_PROPCSV.name
    input_file.parent.mkdir()
    shutil.copyfile(TEST_PROPCSV, input_file)

    prepared = roundtrip.prepare_input(input_file)
    result = roundtrip.run_roundtrip(prepared, input_file, tmp_path / "CodeSystem-maximal.roundtrip")

    assert result.skipped_reason is None
    assert result.a0_error is None
    assert result.a0_file.is_file()
    assert result.checks
    for check in result.checks:
        assert check.error is not None or check.diff is not None or result.git_missing
    assert "Round trip of" in roundtrip.format_report(result)


def test_describe_error_contains_step_and_location():
    try:
        raise ValueError("boom")
    except ValueError as error:
        text = roundtrip._describe_error(error, "re-import B")

    assert text.startswith("re-import B: ValueError: boom")
    assert "test_roundtrip.py" in text
