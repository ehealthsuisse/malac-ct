# MaLaC-CT - Markup Language Converter for Clinical Terminologies
This is the MArkup LAnguage Converter for Clinical Terminologies, short MaLaC-CT. Accepted and automaticly detected input and output classes are right now ClaML 2.0.0 with a file ending \".2.claml.xml\", ClaML 3.0.0 with a file ending \".3.claml.xml\", HL7 FHIR Shorthand 1.3.0 with a file ending \".1.fsh\", HL7 FHIR Shorthand 2.0.0 with a file ending \".2.fsh\", a predefined CSV with a file ending \".1.propcsv.csv\", a legacy CSV with a file ending \".1.outdatedcsv.csv\" and a legacy SVS with a file ending \".1.svsextelga.xml\". Additionally gofsh and sushi can be used to convert from and to a \".4.fhir.json\" or \".4.fhir.xml\", see arguments. Also, FHIR server credentials can be given, to directly convert json to xml or xml to json and to directly upload the result, see arguments.
## How to use
* malac_ct.py -i INPUT-FILE-PATH -o OUTPUT-FILE-PATH -oclass OUTPUT-CLASSIFICATION [-argsLang OUTPUT-LANGUAGE] [-sushi] [-gofsh] [j2xServer URL-TO-SERVER] [j2xUser USER-FOR-SERVER] [j2xPw PASSWORD-FOR-SERVER] [-up] [-url HOME-ADRESS-OF-RESOURCE] [-CSSupplVS] {-appndProcTermTo PROCTERM-CSV-PATH} [-incHierarchyExt4VS] [-rtI] [-rtDir DIRECTORY] [-rtSkip] [-rtPrint]
  * "-i", "--input", help='the input file, classification is detected automaticly', required=True
  * "-o", "--output", help='the output file, if none is given MaLaC-CT will convert into all other known formats.', required=False
  * "-argsLang", "--argumentLanguage", help='the language element for the output classification', required=False
  * "-sushi", "--sushiConvertingToJson", action="store_true" (if param exists, it means true/run sushi), help='Directly run sushi after MaLaC-CT. Warning: sushi has to be installed!', required=False
  * "-gofsh", "--goFshConvertingToFsh", action="store_true" (if param exists, it means true/run gpfsh), help='Directly runs gofsh before MaLaC-CT. Warning: gofsh has to be installed!', required=False
  * "-j2xServer", "--json2xmlFHIRServer", help="Directly run a json2xml convert on a given FHIR server after sushi. The FHIR Server adress including the base path wraped into quotation marks. e.g.: --user fhiruser:fhiruserpassword "http://some.url/fhir-server/api/v4/ Warning: a fhir json has to exists, that is usually generated via sushi!", required=False
  * "-j2xUser", "--json2xmlFHIRServerUser", help="the FHIR server user password if needed "FHIRServerUser" "FHIRServerPassword"", required=False
  * "-j2xPw", "--json2xmlFHIRServerUserPassword", help="the FHIR server user password if needed "FHIRServerUser" "FHIRServerPassword"", required=False
  * "-up", "--upload2FhirServer", action="store_true", help="Directly upload the converted FHIR json to the given FHIR Server. Can only be run if all the j2x argument(s) are given.", required=False
  * "-url", "--fhirIgUrl", help="the home adress of the FHIR IG Publisher URL, to fill a predefined url in the resource", required=False
  * "-CSSuppl4VS", "--CodeSystemSupplement4Valueset", action="store_true" (if param exists, it means true/create Zuppls), help="Creates a CodeSystem supplement for a ValueSet", required=False
  * "-appndProcTermTo", "--appendProcessedTerminologyTo", action='append', help="Appends the processed terminology to a given csv", required=False
  * "-incHierarchyExt4VS", "--includeHierarchyExtension4ValueSet", action='store_true' (if param exists, it means true/create hierarchies via Extensions in Valuesets), help="Includes the hierarchy extension wenn creating ValueSets", required=False
  * "-rtI", "--roundtripInput", action='store_true', help="Overwrite the input with the input written again in its own format (e.g. trimmed and sorted), if the round trip check over .4.fhir.json (for FHIR inputs over .1.propcsv.csv) shows no difference.", required=False
  * "-rtDir", "--roundtripDirectory", help="the directory for the artefacts of the round trip check, default is a directory <name>.roundtrip next to the output or the input, that only remains if there are differences.", required=False
  * "-rtSkip", "--roundtripSkip", action='store_true', help="Do not run the round trip check after the conversion. It can not be used together with -rtI.", required=False
  * "-rtPrint", "--roundtripPrint", action='store_true', help="Print the content of the diffs of the round trip check on the console. It can not be used together with -rtSkip.", required=False
## ConceptMaps
MaLaC-CT converts FHIR R4 ConceptMaps from and to the spreadCT format `ConceptMap-<id>.1.spreadct.xlsx`. The resource type is detected by the file name prefix `ConceptMap-`. ConceptMaps are only supported in the formats `.1.spreadct.xlsx`, `.1.propcsv.xlsx`, `.1.propcsv.csv`, `.4.fhir.json` and `.4.fhir.xml`, every other format (FSH, ClaML, SVS, outdatedCSV) and the upload to a FHIR server are not supported for ConceptMaps.

The workbook has two sheets, `meta` and `data`.

### Sheet `meta`
Two columns, the key in column A and the value in column B. Empty values and empty rows are ignored. The keys are the same as for CodeSystems and ValueSets (`resource`, `id`, `url`, `version`, `name`, `title`, `status`, `description`, `date`, `publisher`, `contact`, `identifier`, ...), except `content`, which only exists for CodeSystems. Additionally:

| Key | Description |
|---|---|
| `sourceCanonical`, `targetCanonical` | `ConceptMap.sourceCanonical` and `ConceptMap.targetCanonical`, the value set scope of the map. They are independent of `group.source` and `group.target` and are neither derived from nor checked against them. |
| `property` | Declaration of an R5 target property as `code\|uri\|description\|type`, e.g. `note\|\|\|string`. The type is one of `code`, `Coding`, `string`, `integer`, `boolean`, `dateTime`, `decimal`. |

The `date` is a FHIR dateTime: `YYYY`, `YYYY-MM`, `YYYY-MM-DD` or `YYYY-MM-DDThh:mm:ss.sss+zz:zz`. A real Excel date cell is converted automatically (with a time it is read as UTC), a text cell has to match the format exactly.

### Sheet `data`
The first row is the header, every further row is a mapping. Codes are always read as strings, so leading zeros are kept.

| Column | Description |
|---|---|
| `group.source`, `group.target` | The CodeSystem URLs of a group. They are only stated in the first row of a group, empty cells in the following rows mean the same group, a new URL starts a new group. |
| `element.code`, `element.display` | The source concept. An empty `element.code` with target data adds a further target (1:n) to the previous element. |
| `target.equivalence / target.relationship` | The R4 `equivalence`: `relatedto`, `equivalent`, `equal`, `wider`, `subsumes`, `narrower`, `specializes`, `inexact`, `unmatched` or `disjoint`. |
| `target.code`, `target.display`, `target.comment` | The target concept. `target.display` and `target.comment` are optional columns. |
| `<property code>` (easy property) | Any other column is a target property: the header is the property code, the cell holds the value only. The type is taken from the `property` entry in `meta`, default is `string`. The column can be repeated for several values. A `Coding` is written as `system^version^code^display^userSelected`. |
| `target.property` | Optional and repeatable alternative to easy properties: `code\|value\|type`, several entries in one cell separated by `;;`. |
| `target.dependsOn` | Optional and repeatable: `property\|system\|value\|display` with exactly four parts, `property` and `value` are required, `system` and `display` may be empty. Several entries in one cell are separated by `;;`. |
| `unmapped` | Optional, `mode\|code\|display\|url` with exactly four parts, the `mode` (`provided`, `fixed` or `other-map`) is required. `fixed` requires a `code`, `other-map` requires a `url`. It can be stated in any row of a group, but only once per group. |

Headers starting with `group.`, `element.` or `target.` that are not listed above lead to an error. Errors name the sheet, the row and the column.

### FHIR R4
Only FHIR R4 is written. Elements that exist only in R5 are written with the cross-version extensions of the package `hl7.fhir.uv.xver-r5.r4`:

* `target.property` as `http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.group.element.target.property` on `ConceptMap.group.element.target`
* the declaration of the used properties as `http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.property` on `ConceptMap`
* `unmapped.relationship` (only FHIR to FHIR) as modifier extension `http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.group.unmapped.relationship` on `ConceptMap.group.unmapped`

The package has to be available when validating the result. Converting FHIR to spreadCT is possible for every ConceptMap that only uses the elements above, a group with an `unmapped.relationship` leads to an error.

## ValueSets with filters and expansions
In propCSV and spreadCT every row is an entry of the ValueSet:

| Row | FHIR |
|---|---|
| `system` and `filter` (`property\|op\|value`, one column per filter), no `code` | `compose.include` with a `filter`. Filters in the same row are combined with "and", several rows with "or". |
| `system`, neither `code` nor `filter` | `compose.include` of the whole code system |
| `code` | a concept |

With `exclude` = `true` a row is written to `compose.exclude`.

MaLaC-CT can not evaluate a filter. If a ValueSet has a filter or includes a whole code system, the code system of a concept shows where it belongs to:

- The code system also has a filter or is included as a whole: the concept is part of the expansion.
- Any other code system: the concept is listed in the definition.
- FHIR only gets an `expansion`, if there are concepts for every filter and every whole code system. Otherwise the expansion would not be complete, so all concepts are listed in the definition.

So filters and expansions are kept between FHIR, propCSV and spreadCT. The only realistic exception is a FHIR ValueSet that lists concepts of a code system and also has a filter for the same code system: these concepts are read from propCSV and spreadCT as part of the expansion. A warning names them when the table is written, and `-rtI` does not rewrite such a ValueSet.

A table filled in by hand can not contain such a ValueSet either. There is no warning, only the information that the concepts are read as the expansion. For SNOMED CT, use one filter with the property `constraint` instead. Its value is an [ECL expression](http://snomed.org/ecl), which can also contain single concepts:

| `system` | `filter` |
|---|---|
| `http://snomed.info/sct` | `constraint\|=\|<< 73211009 \|Diabetes mellitus\| OR 38341003 \|Hypertensive disorder\| OR 195967001 \|Asthma\|` |

This is everything below diabetes mellitus, and two single concepts. Do not list the single concepts in additional rows, they would be read as the complete expansion. For other code systems this is only possible, if they have a similar filter.

The other formats do not support filters and whole code systems, they only get the concepts: those of the expansion, if there is one, otherwise only the listed ones. A warning names these formats. `compose.include.valueSet` is not supported.

## Metadata of FHIR resources
### effectivePeriod
`effectivePeriod` (the period in which the content is in use) is an element of CodeSystem, ValueSet and ConceptMap from FHIR R5 on. In R4 it is read and written as the standard extension `http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod`. It is always active and independent of `-ext`.

In propCSV and spreadCT it is the entry `effectivePeriod` of the metadata with `start|end`, e.g. `2024-05-31|2025-12-31`. One of them may be empty, a value without `|` is the start. Both have the same format as `date`. ClaML has a meta `effectivePeriod`, all other formats do not support it.

### Elements that are not kept
The following elements of a FHIR resource are not converted, not even from FHIR to FHIR. The round trip check names them in a warning:

| Resource | Elements |
|---|---|
| all | `text`, `contained`, `meta` except `meta.profile`, every `extension` of the resource except `effectivePeriod` and the properties of a ConceptMap, `identifier.type`, `identifier.period`, `identifier.assigner` and identifiers without an OID |
| ValueSet | `compose.include.valueSet`, `compose.exclude.valueSet`, `expansion.identifier`, `expansion.total`, `expansion.offset`, `expansion.parameter` |
| ConceptMap | `sourceUri`, `targetUri`, `group.sourceVersion`, `group.targetVersion`, `target.product` |

`text` is generated and would not match the converted content, `meta.source`, `meta.lastUpdated` and `meta.tag` describe the origin of the old file.

## Profiles
MaLaC-CT can check and complete a terminology according to a FHIR profile. Supported are `ShareableCodeSystem`, `ShareableValueSet` and `ShareableConceptMap`. The compliance is never active by default, without activation a terminology is converted unchanged.

The compliance is activated for a resource by one of the following ways, both may be combined:

* CLI argument `-prof`, repeatable. `-prof shareable` activates the Shareable profile that matches the resource type of the input. `-prof <canonical>` activates exactly this profile, a canonical for another resource type is ignored with a note. Every other value leads to an error.
  * `http://hl7.org/fhir/StructureDefinition/shareablecodesystem`
  * `http://hl7.org/fhir/StructureDefinition/shareablevalueset`
  * `http://hl7.org/fhir/StructureDefinition/shareableconceptmap`
* The canonical in `meta.profile` of the input: `meta.profile` in `.4.fhir.json` and `.4.fhir.xml`, an entry `profile` in the meta of propCSV and spreadCT, `* meta.profile` in FSH and a meta `profile` in ClaML. A canonical with a version suffix (e.g. `|4.0.1`) is not supported, a warning is printed and the compliance is not activated. A canonical that does not fit the resource type is not activated and leads to a warning.

If a profile is active, the input is checked and completed before it is converted:

| Resource | Profile | Missing, leads to a `ShareableCSVSError` | Defaults, if missing |
|---|---|---|---|
| CodeSystem | `shareablecodesystem` | `url`, `status`, `name`, `version`, at least one concept | `description` `-`, `experimental` `false`, `publisher` and `contact` `Not specified` |
| ValueSet | `shareablevalueset` | `url`, `status`, `name`, `version`, at least one concept (or filter) | `description` `-`, `experimental` `false`, `publisher` and `contact` `Not specified` |
| ConceptMap | `shareableconceptmap` | `url`, `version`, `title`, `status`, at least one group | `description` `-`, `experimental` `false` |

The profile is added to `meta.profile` of the result. The argument `-ext` activates none of these profiles. It only adds the extension `SystemOid`, if it is missing, together with its own profile `at-core-valueset`. All known extensions of the input are kept without `-ext`.

## Text normalization
Human readable short texts are cleaned in every input format before they are written, so that line feeds, carriage returns, tabs or other whitespace inside a `display` or `name` do not end up in the generated files:

| Field | Handling |
|---|---|
| `display` and `designation.value` of concepts, `element.display`, `target.display` and `unmapped.display` of ConceptMaps, metadata `name`, `title` and `publisher` | Leading and trailing whitespace is removed, every whitespace sequence (including `\r`, `\n`, `\t`, no-break space and U+2028/U+2029) is replaced by a single space, invisible and control characters (zero width space, BOM, ...) are removed. `"Example\n  Name "` becomes `"Example Name"`. |
| `definition`, properties of the type `string` | Only leading and trailing whitespace is removed, inner line breaks are kept. |
| `description`, `purpose`, `copyright` and all other texts | Only leading and trailing whitespace is removed, because these texts can be Markdown with intended line breaks. |
| `code`, `id`, `url`, `version`, `system` | Only leading and trailing whitespace is removed, because they identify a resource or a concept. |

The normalization is always active and independent of `-ext` or the Shareable profiles. Terminologies without such characters are converted exactly as before. For a new classification the getter of the metadata can be decorated with `@trim_output(collapse=True)`, the getters `get_concept` and `get_group` with `@normalize_concepts_output` and `@normalize_groups_output` (below `@trim_output`), see prop_csv_and_master.py.

## Round trip check
After every conversion MaLaC-CT checks what the written formats lose. The input A is written again in its own format (A0). Every written output format B is read again and written in the format of A (A1). Both sides of a comparison are written by the same code, so every difference between A0 and A1 is caused by the format B, and every difference between A and A0 is caused by reading and normalizing the input.

The artefacts are written to the directory `<name>.roundtrip` next to the output (or the input, if there is no fixed output), or to the directory given with `-rtDir`. A default directory is only kept if there is a difference or an error. `<B>` is the ending of the format without the leading dot, e.g. `4.fhir.json`.

| File | Content |
|---|---|
| `<name>.normalize.diff` | Difference of the input A and A0 |
| `<name><ending of A>` | A0 |
| `<B>/<name><ending of B>` | The output in the format B |
| `<B>/<name><ending of A>` | A1 |
| `<B>/<name>.diff` | Difference of A0 and A1 |

The console shows `Round trip check: no differences` or one line per format with the number of added and removed lines or the error of the step (`export B`, `re-import B` or `export A1`). With `-rtPrint` the content of the diffs is printed as well. The differences are created with `git diff --no-index`, so `git` has to be on the PATH, otherwise the comparison is skipped. XLSX files are compared sheet by sheet as CSV. A failing check never stops the conversion, it only prints a warning. The check is slow for large terminologies, `-rtSkip` turns it off.

With `-rtI` the input is overwritten with A0 (e.g. trimmed and sorted), but only if the round trip over `.4.fhir.json` (for FHIR inputs over `.1.propcsv.csv`) shows no difference, so that the rewrite loses nothing. The console tells why an input was not rewritten, and with `-rtPrint` the changes made to the input are printed. Elements that the parser of the input format does not support (see [Elements that are not kept](#elements-that-are-not-kept)) are not part of A0, so the comparison of A0 and A1 does not show them. For FHIR, propCSV and spreadCT the input is compared with A0 as well, and a warning names everything that gets lost. In a table these are unknown metadata (e.g. a typo), rows of a CodeSystem without a code and additional sheets. `-rtI` still rewrites the input without these elements and names them again. With `-rtSkip` there is no such warning.

These changes of `-rtI` are intended and lose nothing, so there is no warning. If `-rtI` is used again, it does not change the file any more:

* Texts are cleaned, see [Text normalization](#text-normalization).
* Metadata, columns and concepts get the order MaLaC-CT uses, and a CodeSystem gets its `count`.
* CodeSystem and ValueSet: a column with the name of a property or designation is written as a column `property` or `designation`.
* A FHIR ValueSet that only lists concepts gets an `expansion` with these concepts.
* A propCSV is written with LF as line ending and in cp1252, or in UTF-8 if it contains characters that cp1252 does not have.

An XLSX file is written again completely, so its formatting and comments get lost without a warning.

FHIR JSON files and the CSV of `-appndProcTermTo` have to be encoded in UTF-8. A propCSV can be encoded in UTF-8 (with or without BOM) or in cp1252, which Excel uses for a CSV on Windows.

The `expansion` of a FHIR ValueSet keeps its `timestamp`, because MaLaC-CT only copies it. Otherwise the `timestamp` is the time of the conversion. `-convTs` replaces both. With `-appndProcTermTo` it is the `metadata-change-timestamp` of the ValueSet in this CSV, which only changes together with its metadata.

Formats that need the OIDs of the used code systems, e.g. the outdated CSV, can only be checked for a ValueSet if the processed terminologies are given with `-appndProcTermTo`, otherwise the check of these formats reports an error. The check can also be started on its own with `python roundtrip.py -i INPUT -d DIRECTORY`.

### Tests
`python -m pytest tests` runs the tests, `pytest` and `git` have to be installed. Every `tests/*.1.propcsv.csv` is a fixture, there is a minimal and a maximal one for CodeSystem, ValueSet and ConceptMap. The expected result of the round trip of every fixture is stored in `tests/expected/<fixture>/`: `normalize.diff`, a `<ending>.diff` per format with differences and an `errors.json` with the formats that are known to fail (step and type of the error). The ValueSet fixtures use `tests/terminologies.csv` for the OIDs. If the behavior changes on purpose, run the tests with the environment variable `ROUNDTRIP_UPDATE_EXPECTED=1`, which rewrites `tests/expected`, and review the result with `git diff tests/expected`. Errors of the Python code itself (e.g. an `IndentationError`) are never stored as expected.
## How to expand
The easy expandability is given by descending from the prop_csv_and_master.py . All the getter, the parse and the exporto function should be implemented, to convert your new classification. Don't forget to add the new classification to the malac_ct.py argument handling!

A new extension of a concept needs a class in one of the files `ext*.py` (`ext_aut.py` for Austria) and an entry with its URL in `extensions_dict` of malac_ct.py. The class states in `context` to which elements the extension belongs, e.g. `ValueSet.compose.include.concept`. FHIR and FSH write it there, and the module is only loaded, if the extension is used. Unknown extensions are only kept in propCSV, spreadCT and ClaML 2, for all other formats a warning names them.

An extension of the whole resource needs a class and an entry in `extensions_dict` as well, see `EffectivePeriod` in ext.py. Its `context` is the resource itself, e.g. `ValueSet`. The methods `from_metadata`, `from_fhir` and `to_fhir` check and convert the value, the name of the class is also the name in the metadata of propCSV, spreadCT and ClaML (`EffectivePeriod` is the entry `effectivePeriod`).

## Class Diagramm
![Class Diagramm](class_diagram.png "Class_Diagram")
