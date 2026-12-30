"""Round-trip check for MaLaC-CT, see issue #22.

For an input A (already parsed and prepared like in malac_ct.main) the following artefacts are created in a work directory:

    <name><A>                  A0, the input written again in its own format (A -> internal -> A)
    <name>.normalize.diff      diff of the original input A against A0
    <B>/<name><B>              the output in format B (A -> internal -> B)
    <B>/<name><A>              A1, the output B read again and written in the format of A (B -> internal -> A)
    <B>/<name>.diff            diff of A0 against A1

Both sides of a diff are written by the same exporto, so every difference between A0 and A1 is a difference
caused by the format B. A difference between A and A0 is caused by the parser of A and by normalization.
The diffs are created with 'git diff --no-index'. XLSX files are compared as one CSV file per sheet.
"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional
from xml.etree import ElementTree

import malac_ct
import prof
import prop_csv_and_master as pcam


class GitNotFoundError(Exception):
    pass


@dataclass
class DiffResult:
    identical: bool
    added: int = 0
    removed: int = 0
    diff_file: Optional[Path] = None


@dataclass
class OutputCheck:
    ending: str
    output_file: Optional[Path] = None
    reimported_file: Optional[Path] = None
    diff: Optional[DiffResult] = None
    error: Optional[str] = None

    @property
    def ok(self):
        return self.error is None and self.diff is not None and self.diff.identical


@dataclass
class RoundTripResult:
    input_file: Path
    input_ending: Optional[str]
    work_dir: Path
    skipped_reason: Optional[str] = None
    a0_file: Optional[Path] = None
    a0_error: Optional[str] = None
    normalize_diff: Optional[DiffResult] = None
    lost_elements: List[str] = field(default_factory=list)
    checks: List[OutputCheck] = field(default_factory=list)
    git_missing: bool = False

    @property
    def is_clean(self):
        """True, if the input and every checked format show no difference."""
        return (self.skipped_reason is None and self.a0_error is None
                and self.normalize_diff is not None and self.normalize_diff.identical
                and all(check.ok for check in self.checks))


def _describe_error(error, step=None):
    # the parsers use sys.exit with a message for invalid input
    if isinstance(error, SystemExit):
        message = "exit: " + str(error.code)
    else:
        message = type(error).__name__ + ": " + str(error)
    frames = traceback.extract_tb(error.__traceback__)
    if frames:
        last_frame = frames[-1]
        message += " (" + Path(last_frame.filename).name + ":" + str(last_frame.lineno) + " in " + last_frame.name + ")"
    if step:
        message = step + ": " + message
    return message


def _read_json_nodes(name, content):
    """Return the nodes of a FHIR JSON element, see _read_fhir."""
    if isinstance(content, list):
        return [node for one in content for node in _read_json_nodes(name, one)]
    if content is None:
        return []
    if name.startswith("_"):
        # the extensions of a primitive element
        return [node for child_name, child in content.items() for node in _read_json_nodes(name[1:] + "." + child_name, child)]
    if isinstance(content, dict):
        return [(name, None, [node for child_name, child in content.items() for node in _read_json_nodes(child_name, child)])]
    return [(name, " ".join(str(content).split()), [])]


def _read_xml_nodes(element):
    """Return the nodes of a FHIR XML element, see _read_fhir."""
    name = element.tag.rpartition("}")[2]
    children = [(attribute, value, []) for attribute, value in element.attrib.items() if attribute != "value"]
    children += [node for child in element for node in _read_xml_nodes(child)]
    if "value" not in element.attrib:
        return [(name, None, children)]
    # the extensions of a primitive element
    return [(name, " ".join(element.attrib["value"].split()), [])] + [(name + "." + child_name, *rest) for child_name, *rest in children]


def _read_fhir(path):
    """Return a FHIR JSON or XML file as nodes (name, value, children), a node has either a value or children."""
    if str(path).endswith(".json"):
        content = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return _read_json_nodes(content.pop("resourceType"), content)[0]
    return _read_xml_nodes(ElementTree.parse(path).getroot())[0]


def _get_child_path(path, node):
    """Return the path of a child node, e.g. ValueSet.compose.include.concept.extension (url)."""
    name, _, children = node
    # the concepts of a hierarchy (concept.concept, contains.contains) all get the same path
    if name in ("concept", "contains") and path.endswith("." + name):
        return path
    path += "." + name
    if name.rpartition(".")[2] in ("extension", "modifierExtension"):
        path += " (" + str(next((value for child_name, value, _ in children if child_name == "url"), None)) + ")"
    return path


def _collect_values(node, path, values):
    """Add all values below the node to the dictionary values, the key is the path. A node with children has the value None."""
    _, value, children = node
    values.setdefault(path, []).append(value)
    for child in children:
        _collect_values(child, _get_child_path(path, child), values)
    return values


def get_lost_elements(input_path, a0_file):
    """Return the names of all elements of a FHIR file that are not part of A0, e.g. ValueSet.text or CodeSystem.concept (code).

    An element is lost, if A0 has fewer values with its path and does not contain its value. So a changed value (e.g. a timestamp),
    concepts of merged includes and removed duplicates are not lost.
    """
    resource = _read_fhir(input_path)
    input_values = _collect_values(resource, resource[0], {})
    a0_values = _collect_values(_read_fhir(a0_file), resource[0], {})
    if all(len(values) <= len(a0_values.get(path, [])) for path, values in input_values.items()):
        return []
    a0_value_sets = {path: set(values) for path, values in a0_values.items()}
    lost = {}

    def find_lost(node, path):
        """Return True, if everything below the node is lost, and the names (path, value) of the lost elements."""
        _, value, children = node
        if not children:
            is_lost = len(a0_values.get(path, [])) < len(input_values[path]) and value not in a0_value_sets.get(path, ())
            return is_lost, [(path, value if path in a0_values else None)] if is_lost else []

        lost_children, names, names_of_hierarchy = [], [], []
        for child in children:
            child_path = _get_child_path(path, child)
            # an entry of an expansion without these elements means the same
            if child_path in ("ValueSet.expansion.contains.abstract", "ValueSet.expansion.contains.inactive") and child[1].lower() == "false":
                continue
            child_lost, child_names = find_lost(child, child_path)
            if child_path == path:
                names_of_hierarchy += child_names
            else:
                lost_children.append(child_lost)
                names += child_names
        all_lost = bool(lost_children) and all(lost_children)
        if all_lost:
            # name the element itself instead of everything it contains, if this is unambiguous
            values = {child_name: child_value for child_name, child_value, _ in children}
            if path not in a0_values:
                names = [(path, None)]
            elif identifier := values.get("code") or values.get("value"):
                names = [(path, identifier)]
        return all_lost, names + names_of_hierarchy

    for path, value in find_lost(resource, resource[0])[1]:
        lost.setdefault(path, []).extend([value] if value else [])
    return _name_lost(lost)


def _name_lost(lost):
    """Return the names of a dictionary with the kind of the element as key and its lost values, e.g. CodeSystem.concept (a, b)."""
    return [name + (" (" + ", ".join(values[:10]) + (" and " + str(len(values) - 10) + " more" if len(values) > 10 else "") + ")" if values else "")
            for name, values in lost.items()]


def _read_table(path):
    """Return the metadata (name, value), the rows without the header and the names of all other sheets of a propCSV or spreadCT."""
    sheets = {}
    with tempfile.TemporaryDirectory() as directory:
        for sheet_name, file_name in _stage(Path(path), Path(directory)).items():
            csv_path = Path(directory) / file_name
            with open(csv_path, newline="", encoding=pcam.detect_encoding(csv_path)) as csv_file:
                sheets[sheet_name] = [[" ".join(cell.split()) for cell in row] for row in csv.reader(csv_file, delimiter=";")]
    if ".spreadct." in Path(path).name:
        return [row[:2] for row in sheets.pop("meta")], sheets.pop("data")[1:], list(sheets)
    names, values, *rows = sheets.pop(next(iter(sheets)))
    # the header is below the row that separates it from the metadata
    return list(zip(names, values)), rows[:1] + rows[2:], list(sheets)


def get_lost_table_content(input_path, a0_file):
    """Return the metadata, rows and sheets of a propCSV or spreadCT that are not part of A0, e.g. unknown metadata or a row without a code."""
    metadata, rows, sheets = _read_table(input_path)
    a0_metadata, a0_rows, _ = _read_table(a0_file)
    a0_names = [name for name, _ in a0_metadata]
    a0_cells = {cell for row in a0_rows for cell in row if cell}

    lost_names = []
    # the count of a ValueSet is not written, because it only repeats the number of rows
    names = [name for name, value in metadata if value and name != "count"]
    for name in sorted(names, key=lambda name: name not in a0_names):
        # every name of A0 is used once, some metadata may be numbered in the input, e.g. contact1
        if a0_name := name if name in a0_names else next((a0_name for a0_name in a0_names if a0_name and name.startswith(a0_name)), None):
            a0_names.remove(a0_name)
        else:
            lost_names.append(name)

    lost = {"metadata": lost_names,
            "row without a code": [" | ".join(filter(None, row)) for row in rows if any(row) and a0_cells.isdisjoint(row)],
            "sheet": sheets}
    return _name_lost({name: values for name, values in lost.items() if values})


def _count_changes(patch):
    added = 0
    removed = 0
    in_hunk = False
    for line in patch.split(b"\n"):
        if line.startswith(b"@@"):
            in_hunk = True
        elif in_hunk and line.startswith(b"+"):
            added += 1
        elif in_hunk and line.startswith(b"-"):
            removed += 1
    return added, removed


def _stage(path, target_dir):
    """Copy a file into target_dir, an XLSX file is written as one CSV file per sheet.
    Returns a dictionary with the sheet name (empty for other files) as key and the file name inside target_dir as value."""
    target_dir.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() != ".xlsx":
        shutil.copyfile(path, target_dir / path.name)
        return {"": path.name}

    import pandas as pd
    sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=str, keep_default_na=False)
    staged = {}
    for sheet_name, frame in sheets.items():
        file_name = path.name + "." + str(sheet_name) + ".csv"
        with open(target_dir / file_name, "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\n")
            writer.writerows(frame.itertuples(index=False, name=None))
        staged[str(sheet_name)] = file_name
    return staged


def diff_files(left, right, diff_file, left_label="left", right_label="right"):
    """Compare two files with 'git diff --no-index' and write the unified diff to diff_file, if there is any difference.
    An existing diff_file is removed, if the files are identical.

    left_label, right_label -- have to differ, they appear in the paths of the diff header (a/<left_label>/<name>)
    Raises GitNotFoundError, if git is not on the PATH.
    """
    if shutil.which("git") is None:
        raise GitNotFoundError("git was not found on the PATH, the diff is skipped.")
    if left_label == right_label:
        raise ValueError("left_label and right_label have to differ.")

    left = Path(left)
    right = Path(right)
    diff_file = Path(diff_file)
    patches = []
    added = 0
    removed = 0

    with tempfile.TemporaryDirectory() as staging_name:
        staging = Path(staging_name)
        left_staged = _stage(left, staging / left_label)
        right_staged = _stage(right, staging / right_label)

        for key in sorted(set(left_staged) | set(right_staged)):
            left_name = left_staged.get(key) or right_staged[key]
            right_name = right_staged.get(key) or left_staged[key]
            # a sheet that exists only on one side is compared with an empty file
            if key not in left_staged:
                (staging / left_label / left_name).write_bytes(b"")
            if key not in right_staged:
                (staging / right_label / right_name).write_bytes(b"")

            completed = subprocess.run(
                ["git", "-c", "core.quotepath=false", "diff", "--no-index", "--no-ext-diff", "--no-color", "--text", "--",
                 left_label + "/" + left_name, right_label + "/" + right_name],
                cwd=staging, capture_output=True)
            # 0 = identical, 1 = differences (implied by --no-index)
            if completed.returncode not in (0, 1):
                raise RuntimeError("git diff failed: " + completed.stderr.decode("utf-8", errors="replace"))
            if completed.returncode == 1:
                patches.append(completed.stdout)
                one_added, one_removed = _count_changes(completed.stdout)
                added += one_added
                removed += one_removed

    if patches:
        diff_file.parent.mkdir(parents=True, exist_ok=True)
        diff_file.write_bytes(b"".join(patches))
        return DiffResult(False, added, removed, diff_file)

    if diff_file.exists():
        diff_file.unlink()
    return DiffResult(True)


def prepare_input(input_path, fhir_ig_url=None, extensions=None, cli_prof=None, processed_terminologies=None):
    """Parse the input and prepare it like malac_ct.main does it before the export:
    parse, activate extensions, apply profiles, sort the concepts.

    extensions -- list of canonicals of the activated extensions (-ext)
    cli_prof -- list of -prof values
    processed_terminologies -- value for the attribute processedTerminologies (path of the -appndProcTermTo csv)
    """
    input_path = str(input_path)
    input_class_value, _ = malac_ct.detectClassByEnding(input_path)
    input_class = getattr(__import__(input_class_value[0]), input_class_value[1])

    input_class.globalUrl = fhir_ig_url
    prepared = input_class.parse(input_path)
    prepared.globalUrl = fhir_ig_url
    prepared.filename = input_path

    prepared.activated_extension_dict = {}
    prepared.applied_extension_list = []
    for extension in extensions or []:
        if extension in malac_ct.extensions_dict:
            prepared.activated_extension_dict[extension] = malac_ct.extensions_dict[extension]

    prof.apply_shareable_compliance(prepared, cli_prof)

    if processed_terminologies is not None:
        prepared.processedTerminologies = processed_terminologies

    # like malac_ct.main: without an expansion in the input, the timestamp of the conversion is the expansion timestamp of a ValueSet
    if not getattr(prepared, "metadata_change_timestamp", None):
        prepared.metadata_change_timestamp = prepared.get_expansion_timestamp() or malac_ct.default_conversion_timestamp()

    if 'CodeSystem-' in prepared.filename:
        prepared.sortConceptsExpandStyle()
    elif 'ValueSet-' in prepared.filename:
        prepared.sort_VS_concepts_by_conceptOrder()

    return prepared


def _prepare_reimport(path, reference):
    """Read a file written by the round trip with the same settings as the reference input.
    The profiles are only activated by the meta.profile of the file itself."""
    reimported = prepare_input(
        path,
        getattr(reference, "globalUrl", None),
        list(getattr(reference, "activated_extension_dict", {})),
        None,
        getattr(reference, "processedTerminologies", None))
    if timestamp := getattr(reference, "metadata_change_timestamp", None):
        reimported.metadata_change_timestamp = timestamp
    return reimported


def _export(prepared, path, ending, argument_language, include_hierarchy_ext):
    """Write prepared in the format of the ending, exactly like malac_ct.main does it."""
    module_name, class_name = malac_ct.listOClasses[ending]
    output_class = getattr(__import__(module_name), class_name)
    with open(path, 'w', newline='', encoding='utf-8') as outfile:
        output_class.exporto(prepared, outfile, output_class, argument_language, include_hierarchy_ext)


def run_roundtrip(prepared_input, input_path, work_dir, argument_language=None, include_hierarchy_ext=False, output_endings=None, output_files=None):
    """Create A0 and for every output format B the files B and A1, and diff them, see the module description.

    prepared_input -- the parsed input as returned by prepare_input
    input_path -- path of the original input A
    work_dir -- directory for all artefacts, it is created if necessary
    output_endings -- endings of the formats B, default are all formats of malac_ct.listOClasses except the one of the input
    output_files -- dictionary with the ending as key and the path of an already written output in this format as value,
                    these files are used instead of writing the format again

    Errors of a single format (also sys.exit of the parsers) are stored in the result and do not stop the other formats.
    """
    input_path = Path(input_path)
    work_dir = Path(work_dir)
    _, input_ending = malac_ct.detectClassByEnding(str(input_path))
    result = RoundTripResult(input_file=input_path, input_ending=input_ending, work_dir=work_dir)

    is_concept_map = input_path.name.startswith("ConceptMap-")
    if input_ending not in malac_ct.listOClasses:
        result.skipped_reason = "the format " + input_ending + " can only be read, there is no export to write A0."
        return result
    if is_concept_map and input_ending not in malac_ct.conceptMapSupportedClasses:
        result.skipped_reason = "a ConceptMap is not supported in the format " + input_ending + "."
        return result

    if output_endings is None:
        output_endings = [ending for ending in malac_ct.listOClasses if ending != input_ending]
    if is_concept_map:
        output_endings = [ending for ending in output_endings if ending in malac_ct.conceptMapSupportedClasses]

    name = input_path.name[:-len(input_ending)]
    work_dir.mkdir(parents=True, exist_ok=True)

    def diff_or_none(left, right, diff_file, left_label, right_label):
        if result.git_missing:
            return None
        try:
            return diff_files(left, right, diff_file, left_label, right_label)
        except GitNotFoundError:
            result.git_missing = True
            return None

    # A0: the input written again in its own format
    a0_file = work_dir / (name + input_ending)
    try:
        _export(prepared_input, a0_file, input_ending, argument_language, include_hierarchy_ext)
    except (Exception, SystemExit) as error:
        result.a0_error = _describe_error(error, "export A0")
        return result
    result.a0_file = a0_file
    if input_ending in FHIR_ENDINGS:
        result.lost_elements = get_lost_elements(input_path, a0_file)
    elif input_ending.endswith((".csv", ".xlsx")) and "outdated" not in input_ending:
        result.lost_elements = get_lost_table_content(input_path, a0_file)
    result.normalize_diff = diff_or_none(input_path, a0_file, work_dir / (name + ".normalize.diff"), "A", "A0")

    # B and A1 for every output format
    for ending in output_endings:
        check = OutputCheck(ending=ending)
        result.checks.append(check)

        output_dir = work_dir / ending.lstrip(".")
        shutil.rmtree(output_dir, ignore_errors=True)
        output_dir.mkdir(parents=True)
        output_file = output_dir / (name + ending)
        reimported_file = output_dir / (name + input_ending)

        step = "export B"
        try:
            if output_files and ending in output_files:
                shutil.copyfile(output_files[ending], output_file)
            else:
                _export(prepared_input, output_file, ending, argument_language, include_hierarchy_ext)
            check.output_file = output_file

            # some parsers write helper files next to the file they read, these are removed again
            step = "re-import B"
            files_before = set(output_dir.iterdir())
            try:
                reimported = _prepare_reimport(output_file, prepared_input)
            finally:
                for created in set(output_dir.iterdir()) - files_before:
                    if created.is_file():
                        created.unlink()

            step = "export A1"
            _export(reimported, reimported_file, input_ending, argument_language, include_hierarchy_ext)
            check.reimported_file = reimported_file
        except (Exception, SystemExit) as error:
            check.error = _describe_error(error, step)
            continue

        check.diff = diff_or_none(a0_file, reimported_file, output_dir / (name + ".diff"), "A0", "A1")

    return result


# FHIR XML and JSON are read and written by the same classes, so they are checked over propCSV instead of each other
FHIR_ENDINGS = (".4.fhir.json", ".4.fhir.xml")


def gate_ending(input_ending):
    """Format whose round trip has to show no difference before the input may be rewritten."""
    return ".1.propcsv.csv" if input_ending in FHIR_ENDINGS else ".4.fhir.json"


def _rewrite_input(result, input_path, gate, print_diff=False):
    """Overwrite the input with A0, if A0 could be written and the round trip over the gate format shows no difference.
    Returns the message for the console."""
    if result.a0_error:
        return "Input not rewritten, because the input could not be written again: " + result.a0_error

    gate_check = next((one_check for one_check in result.checks if one_check.ending == gate), None)
    if gate_check is None or gate_check.error or gate_check.diff is None:
        reason = gate_check.error if gate_check is not None and gate_check.error else "the comparison is not possible (is git installed?)"
        return "Input not rewritten, because the round trip over " + gate + " failed: " + reason
    if not gate_check.diff.identical:
        return "Input not rewritten, because the round trip over " + gate + " shows differences, see " + str(gate_check.diff.diff_file)

    if result.normalize_diff is None:
        return "Input not rewritten, because the difference to the input could not be determined (is git installed?)."
    if result.normalize_diff.identical:
        return "Input not rewritten, because the round trip does not change it."

    shutil.copyfile(result.a0_file, input_path)
    message = ("Input " + str(input_path) + " rewritten: " + str(result.normalize_diff.added) + " lines added, "
               + str(result.normalize_diff.removed) + " lines removed, see " + str(result.normalize_diff.diff_file))
    if result.lost_elements:
        message += "\nWARNING: the following elements are not supported and were removed from the input: " + ", ".join(result.lost_elements)
    if not print_diff:
        return message
    # the changes made to the input are shown on the console on request
    diff_text = result.normalize_diff.diff_file.read_text(encoding="utf-8", errors="replace").rstrip()
    return message + "\n" + diff_text


def check_input(prepared_input, input_path, written_outputs, argument_language=None, include_hierarchy_ext=False,
                directory=None, fixed_output=None, rewrite_input=False, print_diff=False):
    """Round trip check as it is called by malac_ct.main after the conversion, and optional rewrite of the input.

    prepared_input -- the parsed input as it was exported by malac_ct.main
    input_path -- path of the original input
    written_outputs -- dictionary with the ending as key and the path of every output written by malac_ct.main as value,
                       these files are checked and not written again
    directory -- directory for the artefacts, default is <name>.roundtrip next to the fixed output or, without one, next to the input
    fixed_output -- the output given by -o
    rewrite_input -- overwrite the input with the input written again, if the round trip over gate_ending shows no difference
    print_diff -- print the content of the diffs on the console: of every format and, if the input is rewritten, of the changes made to the input

    The directory is only kept, if there is a difference or an error, an own default directory is removed otherwise.
    """
    input_path = Path(input_path)
    _, input_ending = malac_ct.detectClassByEnding(str(input_path))
    name = input_path.name[:-len(input_ending)]

    if directory:
        work_dir = Path(directory)
    else:
        work_dir = Path(fixed_output or input_path).parent / (name + ".roundtrip")
    work_dir_existed = work_dir.exists()

    gate = gate_ending(input_ending)
    output_endings = [ending for ending in written_outputs if ending != input_ending]
    if rewrite_input and gate not in output_endings:
        output_endings.append(gate)

    result = run_roundtrip(prepared_input, input_path, work_dir, argument_language, include_hierarchy_ext, output_endings,
                           {ending: Path(path) for ending, path in written_outputs.items()})
    if result.skipped_reason:
        print("Round trip check skipped: " + result.skipped_reason)
        return result

    was_clean = result.is_clean
    if rewrite_input:
        print(_rewrite_input(result, input_path, gate, print_diff))

    if was_clean:
        if not directory and not work_dir_existed:
            shutil.rmtree(work_dir, ignore_errors=True)
        print("Round trip check: no differences")
    else:
        print(format_report(result, print_diff))
    return result


def format_report(result, print_diff=False):
    """Human readable summary of a RoundTripResult."""
    lines = ["Round trip of " + str(result.input_file) + " (artefacts in " + str(result.work_dir) + ")"]
    if result.skipped_reason:
        lines.append("  skipped: " + result.skipped_reason)
        return "\n".join(lines)
    if result.a0_error:
        lines.append("  A -> A0 failed: " + result.a0_error)
        return "\n".join(lines)

    def describe(diff):
        if diff is None:
            return "not compared (git not found)"
        if diff.identical:
            return "identical"
        return str(diff.added) + " lines added, " + str(diff.removed) + " lines removed, see " + str(diff.diff_file)

    lines.append("  A vs. A0 " + describe(result.normalize_diff))
    if result.lost_elements:
        lines.append("  WARNING: the following elements of the input are not supported and get lost: " + ", ".join(result.lost_elements))
    for check in result.checks:
        if check.error:
            lines.append("  " + check.ending + ": ERROR " + check.error)
        else:
            lines.append("  " + check.ending + ": A0 vs. A1 " + describe(check.diff))
            if print_diff and check.diff is not None and not check.diff.identical:
                lines.append(check.diff.diff_file.read_text(encoding="utf-8", errors="replace").rstrip())
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Round trip check of MaLaC-CT: writes A0 and for every output format B and A1 and diffs them.")
    parser.add_argument("-i", "--input", required=True, help="the input file")
    parser.add_argument("-d", "--dir", required=True, help="the directory for the artefacts")
    parser.add_argument("-url", "--fhirIgUrl", required=False)
    parser.add_argument("-ext", "--extension", action="append", required=False)
    parser.add_argument("-prof", "--profile", action="append", required=False)
    args = parser.parse_args(argv)

    prepared = prepare_input(args.input, args.fhirIgUrl, args.extension, args.profile)
    result = run_roundtrip(prepared, args.input, args.dir)
    print(format_report(result))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace") # see malac_ct.py
    sys.exit(main())
