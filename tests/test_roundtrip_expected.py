import json
import os
import shutil
from pathlib import Path

import pytest

import malac_ct
import roundtrip

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not available")

TEST_DIR = Path(__file__).resolve().parent
EXPECTED_DIR = TEST_DIR / "expected"
UPDATE_EXPECTED = os.environ.get("ROUNDTRIP_UPDATE_EXPECTED") == "1"
FIXTURE_ENDING = ".1.propcsv.csv"
FIXTURES = sorted(TEST_DIR.glob("*" + FIXTURE_ENDING))
ENDINGS = list(malac_ct.listOClasses)
# list of the processed terminologies (-appndProcTermTo): formats like the outdatedCSV need it for the OIDs of the systems of a ValueSet
TERMINOLOGIES_FILE = str(TEST_DIR / "terminologies.csv")

_results = {}


# errors of the Python code itself, they are never a result of the round trip and must not be stored as expected
NOT_STORED_ERRORS = ("IndentationError", "SyntaxError", "ImportError", "ModuleNotFoundError", "NameError")


def _fixture_name(fixture_file):
    return fixture_file.name[:-len(FIXTURE_ENDING)]


def _get_result(fixture_file, tmp_path_factory):
    """Run the round trip once per fixture on a copy, so that nothing is written next to the fixture."""
    if fixture_file not in _results:
        work_dir = tmp_path_factory.mktemp(_fixture_name(fixture_file).replace(".", "_"))
        input_file = work_dir / "in" / fixture_file.name
        input_file.parent.mkdir()
        shutil.copyfile(fixture_file, input_file)
        terminologies = TERMINOLOGIES_FILE if fixture_file.name.startswith("ValueSet-") else None
        prepared = roundtrip.prepare_input(input_file, processed_terminologies=terminologies)
        _results[fixture_file] = roundtrip.run_roundtrip(prepared, input_file, work_dir / "roundtrip")
    return _results[fixture_file]


def _normalized(path):
    """Text of a diff without the index line (the length of the hashes depends on the git version) and with LF line endings."""
    text = Path(path).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    return "\n".join(line for line in text.split("\n") if not line.startswith("index "))


def _check_diff(diff, expected_file):
    assert diff is not None
    if UPDATE_EXPECTED:
        if diff.identical:
            if expected_file.exists():
                expected_file.unlink()
        else:
            expected_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(diff.diff_file, expected_file)
        return

    if diff.identical:
        assert not expected_file.exists(), "the artefacts are identical, but a diff is expected: " + str(expected_file)
    else:
        assert expected_file.exists(), "unexpected difference, see " + str(diff.diff_file)
        assert _normalized(diff.diff_file) == _normalized(expected_file), "the diff differs from " + str(expected_file)


def _error_key(error):
    """Step and type of an error message like 're-import B: IndexError: list index out of range (claml2.py:446 in get_concept)',
    message and location are left out, because they change with the code."""
    parts = error.split(": ", 2) + ["", ""]
    return parts[0] + ": " + parts[1]


def _read_errors(expected_dir):
    path = expected_dir / "errors.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write_errors(expected_dir, errors):
    path = expected_dir / "errors.json"
    if errors:
        expected_dir.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="\n", encoding="utf-8") as errors_file:
            errors_file.write(json.dumps(errors, indent=2, sort_keys=True) + "\n")
    elif path.exists():
        path.unlink()


@needs_git
@pytest.mark.parametrize("fixture_file", FIXTURES, ids=lambda path: path.name)
def test_normalize_diff_matches_expected(fixture_file, tmp_path_factory):
    result = _get_result(fixture_file, tmp_path_factory)

    assert result.skipped_reason is None
    assert result.a0_error is None
    _check_diff(result.normalize_diff, EXPECTED_DIR / _fixture_name(fixture_file) / "normalize.diff")


@needs_git
@pytest.mark.parametrize("fixture_file", FIXTURES, ids=lambda path: path.name)
@pytest.mark.parametrize("ending", ENDINGS)
def test_output_matches_expected(fixture_file, ending, tmp_path_factory):
    result = _get_result(fixture_file, tmp_path_factory)
    if ending == result.input_ending:
        pytest.skip("this is the format of the input itself")

    if fixture_file.name.startswith("ConceptMap-") and ending not in malac_ct.conceptMapSupportedClasses:
        pytest.skip("a ConceptMap is not supported in this format")

    check = next(one_check for one_check in result.checks if one_check.ending == ending)
    expected_dir = EXPECTED_DIR / _fixture_name(fixture_file)
    expected_diff = expected_dir / (ending.lstrip(".") + ".diff")
    errors = _read_errors(expected_dir)

    if UPDATE_EXPECTED:
        if check.error:
            if _error_key(check.error).rpartition(": ")[2] in NOT_STORED_ERRORS:
                pytest.fail("this error shows a mistake in the code and not a result of the round trip, it is not stored: " + check.error)
            errors[ending] = _error_key(check.error)
            if expected_diff.exists():
                expected_diff.unlink()
        else:
            errors.pop(ending, None)
            _check_diff(check.diff, expected_diff)
        _write_errors(expected_dir, errors)
        return

    if check.error:
        assert errors.get(ending) == _error_key(check.error), "unexpected error: " + check.error
        return

    assert ending not in errors, "an error is expected, but the round trip worked: " + errors[ending]
    _check_diff(check.diff, expected_diff)
