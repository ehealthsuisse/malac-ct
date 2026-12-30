# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.2.0+2026xxxx]

### Added
- #4 #24 Added the opt-in compliance with the profiles `ShareableCodeSystem`, `ShareableValueSet` and `ShareableConceptMap`. It is only active if requested, either by the new CLI argument `-prof` (`-prof shareable` activates the profile matching the resource type, `-prof <canonical>` activates one specific profile) or by the canonical in `meta.profile` of the input (`profile` in the meta of propCSV/spreadCT, `* meta.profile` in FSH). Without activation a terminology is converted unchanged. If active, missing mandatory elements throw a `ShareableCSVSError` (CodeSystem and ValueSet: `url`, `status`, `name`, `version` and at least one concept; ConceptMap: `url`, `version`, `title`, `status` and at least one group), a missing `description` and `experimental` is defaulted (CodeSystem and ValueSet additionally `publisher` and `contact`) and the canonical is added to `meta.profile`.
- #10 Added ConceptMap support for the spreadCT format `ConceptMap-<id>.1.spreadct.xlsx` (sheets `meta` and `data`) and the conversion from and to FHIR R4 `.4.fhir.json` and `.4.fhir.xml`. The resource type is detected by the file name prefix `ConceptMap-`.
- #10 ConceptMap: R5 `target.property` as easy properties (column header = property code, type from the `property` entries of `meta`, default `string`) or as `target.property` columns (`code|value|type`). They are written to R4 with the cross-version extensions `extension-ConceptMap.group.element.target.property` and `extension-ConceptMap.property` of `hl7.fhir.uv.xver-r5.r4`.
- #10 ConceptMap: `target.dependsOn` columns (`property|system|value|display`) are mapped to the native R4 element `ConceptMap.group.element.target.dependsOn`.
- #10 ConceptMap: the `unmapped` column (`mode|code|display|url`) defines `ConceptMap.group.unmapped` per group, a second `unmapped` within one group leads to an error. An `unmapped.relationship` given as R5 cross-version extension in FHIR is kept when converting FHIR to FHIR, but cannot be written to spreadCT.
- #10 ConceptMaps are only supported in `.1.propcsv.csv`, `.1.propcsv.xlsx`, `.1.spreadct.xlsx`, `.4.fhir.xml` and `.4.fhir.json`. Without `-o` only these formats are written, with `-o` or as input every other format leads to an error.
- #22 Added a round trip check that runs after every conversion and shows what the written formats lose: the input A is written again in its own format (A0), every written format B is read again and written in the format of A (A1), and the differences of A and A0 and of A0 and A1 are written as diffs next to the output (`<name>.roundtrip`, only kept if there are differences or errors) and summarized on the console. New CLI arguments: `-rtDir` (directory of the artefacts), `-rtSkip` (no check), `-rtPrint` (print the content of the diffs) and `-rtI` (overwrite the input with A0, only if the round trip over `.4.fhir.json`, for FHIR inputs over `.1.propcsv.csv`, shows no difference). A failing check never stops the conversion. The check needs `git` on the PATH and is also available as `roundtrip.py`.
- #22 Added a pytest suite with a minimal and a maximal fixture of a CodeSystem, a ValueSet and a ConceptMap (`tests/*.1.propcsv.csv`). The expected diffs and the known errors of every format are stored in `tests/expected` and can be updated with `ROUNDTRIP_UPDATE_EXPECTED=1`.
- #22 `useContext` and `jurisdiction` are read from and written to FHIR (`UsageContext` with `valueCodeableConcept`, `CodeableConcept`) and have the same form in the propCSV formats: `useContext` as `code|type|value` and `jurisdiction` as `coding~coding|text`, every coding as `system^version^code^display^userSelected`. A `useContext` with another value[x] (`valueQuantity`, `valueRange`, `valueReference`) in a FHIR input ends the conversion with an error, because dropping it would change the meaning, and an invalid value in propCSV leads to an error as well.
- #33 `effectivePeriod` of CodeSystems, ValueSets and ConceptMaps is kept in FHIR (R4 extension `resource-effectivePeriod`), propCSV, spreadCT and ClaML. It was lost, and `-rtI` deleted it from the input. The readme names the elements that are not kept.

### Changed
- #64 #24 `experimental` is read as a boolean in all formats (`true` and `false` in any case, an empty value means not set) and always written in lower case. Any other value leads to an error.
- #10 The metadata `date` is now validated against the FHIR dateTime format (`YYYY`, `YYYY-MM`, `YYYY-MM-DD` or `YYYY-MM-DDThh:mm:ss.sss+zz:zz`) and kept as given for CodeSystems, ValueSets and ConceptMaps. A real Excel date cell is converted to a FHIR dateTime with time and UTC offset, a text cell has to match the FHIR format exactly. Other text formats, e.g. `dd.mm.yyyy`, now lead to an error naming the cell.
- #24 The CLI argument `-ext` now only accepts the canonicals of the known extensions. Every other value, including the canonicals of profiles (use `-prof` for them), leads to an error instead of being ignored.
- #31 If `-rtI` rewrites a FHIR input that contains elements MaLaC-CT does not support (e.g. `text`, `contained`, `meta.source`, nested concepts of a CodeSystem or an extension of the resource), a warning names the elements that were removed.
- #22 `count` is only written for CodeSystems in `.1.propcsv.csv`, `.1.propcsv.xlsx` and `.1.spreadct.xlsx`, a ValueSet no longer gets this meta value, because a ValueSet read from FHIR does not have it either.
- #34 If a ValueSet has a filter or a whole code system and also an expansion, both are kept when converting between FHIR, propCSV and spreadCT. The other formats still only get the concepts, a warning names these formats. In propCSV and spreadCT the code system shows where a concept belongs to, see the readme. A warning names concepts for which this is not possible.
- #35 The readme explains how to use one filter for SNOMED CT, if a ValueSet in propCSV or spreadCT needs single concepts and also a filter for the same code system.
- #29 propCSV and spreadCT: a warning names unknown metadata, rows of a CodeSystem without a code and additional sheets, they were lost without a message, also from the input with `-rtI`. The readme lists the changes of `-rtI` that are intended.
- #22 The conversion timestamp (`-convTs`, default is the current time) is always set, it is also used as `ValueSet.expansion.timestamp`. Before, it was only set with `-appndProcTermTo`, so writing a ValueSet with a hierarchy to FHIR failed without it.

### Fixed
- #24 ClaML3: `get_Meta_with_name` compared the method `get_name` instead of its result, so no meta value and no resource type was found. The getters `get_status`, `get_publisher` and `get_contact` no longer fail, if the identifier or the authors are missing, and `get_contact` returns contact details like the other formats.
- #23 Normalization of short human readable texts: in all input formats `display` and `designation.value` of concepts, `element.display`, `target.display` and `unmapped.display` of ConceptMaps and the metadata `name`, `title` and `publisher` are trimmed, every sequence of whitespace (e.g. line feeds, carriage returns, tabs, no-break spaces) is replaced by a single space and invisible or control characters (e.g. zero width space, BOM) are removed. `definition` and properties of the type `string` are only trimmed. Long texts like `description`, `purpose` and `copyright` as well as `code`, `id`, `url`, `version` and `system` are not normalized. Terminologies without such characters are converted exactly as before.
- #31 FHIR JSON with elements that are not supported (e.g. `text`, `contained`) ended with a `KeyError`. These elements are skipped now. The round trip check compares every FHIR input with A0 and names all elements that get lost, for FHIR XML too (e.g. `meta.source`, `compose.include.valueSet`, nested concepts of a CodeSystem, identifiers without an OID and unknown extensions).
- #31 Unknown extensions of concepts are named in a warning, if they are not supported by an output format. Only propCSV, spreadCT and ClaML 2 keep them. An extension of a concept with a type that is not supported (e.g. `valueString`) no longer makes the conversion fail, it is skipped.
- #31 FHIR JSON and the CSV of `-appndProcTermTo` are always read as UTF-8. On Windows umlauts and accents were corrupted without a message.
- #31 Writing a ValueSet no longer needs `-appndProcTermTo`, if the version of a code system is missing. Only formats that need an OID or a canonical that is not part of the input end with an error, which names the missing value.
- #31 A failed export no longer leaves an empty or incomplete output file.
- #34 `compose.include` and `compose.exclude` with a `filter` or a whole code system were lost when writing FHIR, so `-rtI` could delete the whole `compose` of the input. The expansion no longer gets an entry without a code for them.
- #34 `.1.fsh`, `.2.fsh`, `.2.claml.xml`, `.3.claml.xml`, `.1.outdatedcsv.csv`, `.2.outdatedcsv.csv`, `.1.svsextelga.xml` and `.2.svsextelga.xml` got a concept without a code (e.g. `#None` in FSH) for every filter and every whole code system, if the ValueSet has no expansion.
- #34 propCSV and spreadCT: several `filter` columns of a ValueSet are read (only the last one was), a filter value may contain a `|`, and several filters for the same code system no longer end with a duplicate error.
- #37 FHIR ValueSets with the same code from two code systems at the top level of the `expansion` can be read, they ended with a duplicate error (even if MaLaC-CT wrote the file). Two concepts with the same code and code system at the same place were not found there, they lead to an error now.
- #37 propCSV and spreadCT: a CodeSystem with the same code in several rows leads to an error now, as intended by #46. Before, only the first row was kept without a message, and `-rtI` deleted the others from the input.
- #32 FHIR ValueSets without a `compose` can be read, they ended with a `RecursionError`. If there is only an `expansion`, its concepts are also written to the `compose`, with a message.
- #32 propCSV and spreadCT: a property code may be equal to another metadata value (e.g. the `id`), a property value may contain a `|`, and a CodeSystem or ValueSet without concepts can be read. All of them ended with an error.
- #33 propCSV and spreadCT: a real Excel date cell for `date` ended with an error, it is converted now as described in the readme.
- #29 A propCSV in UTF-8 is read correctly. Since October 2023 its umlauts and accents were corrupted without a message, and a file with a BOM ended with an error.
- #29 The `expansion` of a FHIR ValueSet keeps its `timestamp`, if `-convTs` is not used. It was replaced by the time of the conversion, so `-rtI` changed the input every time. With `-appndProcTermTo` an unchanged ValueSet keeps the timestamp of this CSV again.
- #29 A warning with characters that the console or a log file does not know (e.g. `Łódź` with cp1252 on Windows) made the round trip check fail, after `-rtI` had already deleted the named content from the input. Such characters are written as `\u0141` now.
- #29 ValueSet: the metadata `inactive` of propCSV and spreadCT is read, and `false` is kept (`ValueSet.compose.inactive`).
- #22 `false` was turned into `true` when writing FHIR: CodeSystem `compositional`, `versionNeeded`, boolean concept properties (e.g. `active`) and ValueSet `immutable`. In the propCSV formats `false` in the columns `abstract`, `inactive` and `exclude` of a ValueSet was read as `true`.
- #22 ConceptMap: `identifier` (cardinality 0..1 in FHIR R4) made writing and reading FHIR fail, the first identifier is written now.
- #22 ConceptMap: properties that are only used in targets are now declared in the meta of `.1.propcsv.csv`, `.1.propcsv.xlsx` and `.1.spreadct.xlsx`, so that their type is kept (e.g. `integer` was read as `string`).
- #22 FHIR: the `rank` of a contact point was written into its value when reading, and the `period` of a contact point was set on the wrong object when writing, so it was lost, and the end date was not read if the start date was set.

## [5.1.0+20260617]

### Added

- #57 (aut-only) Load icd-10 bm*g* thesaurus entries separately as designations synonyms
- #49 Added handling of intentional fhir valuesets (the expansion itself has to be generated beforehand!)
- #61 Added connection and read timeouts (30s connect, 900s/15min read) to handle large file uploads
- #61 Added automatic retry mechanism (3 attempts) for failed FHIR server uploads with 60-second delays between retries
- #61 Improved error handling with specific exception types (`ConnectionError`, `Timeout`, `HTTPError`)
- #46 Added duplicate concept check logic for propcsv, spreadct, claml2, fsh (CS-only) and fhir

### Fixed

- #22 Support multiple designations having no language and no use in .2.outdatedcsv

## [5.0.0+20260331]

### Added
- easyDesignations and easyProperties support for spreadCT format with automatic column extraction based on use codes and property codes
- Unified designation and property logic for CodeSystems and ValueSets
- New utility module malac_hd_fhir_utils.py with HTML/Markdown conversion and JSON parsing functions
- (aut-only) Combined MDDiagnose property (MDDiagnoseVonBis) replacing separate Von/Bis properties

### Changed
- **BREAKING**: Removed FHIR server-based conversion functionality (--convertFHIRServer arguments)
- Renamed internal classes: CodeSystemSub → CodeSystem, ValueSetSub → ValueSet for JSON compatibility
- (aut-only) Updated bmgs templates: Changed year-specific identifiers to "YYYY" placeholders
- (aut-only) Refactored BMGLKF concept parsing from hierarchical to flat property-based structure, originating from HL7 Austria TC Terminology discussions
- (aut-only) Property types for Mindestalter/Höchstalter now correctly set as integer instead of string
- Refactored CSV generation with improved header iterator initialization and column processing
- Enhanced separation logic for easy designations/properties vs. other designations/properties
- Optimized column processing with new `headerIteratior` for better position tracking
- Parse/export JSON using the MaLaC-HDs solution with [generateDS](https://gitlab.com/cdehealth/generateds/-/tree/919654b4b5ba0c232dce7a593a18aa42cf512445/) and [utils.py](https://gitlab.com/cdehealth/malac-hd/-/blob/1d1754c26fe99e238bef6cfa9e2a8a59d0771098/malac/models/fhir/utils.py)

### Fixed

- Now not every easyProperty is beeing interpreted as string, because the type can be determined from the metadata
- Fix Hierarchy Meaning parenthesis typos
- Fix bm*g*s icd10 and lkat properties, by not creating empty ones
- Fix bm*g*s icd10 property name from HDZ_days to HD_>0_days
- Fix bm*g*s icd10 and lkat values by trimming beginning and ending whitsspaces
- Fix lkf join, missing one of two foreign keys and fix MDDiagnose property as Von and Bis are connected
- Trim whitespaces from all getter return values to ensure clean file output

## [4.5.0+20240723]

### Added

- Allow explicit use of `conceptOrder`.

### Changed

- elga-gmbh/malac-ct#20 Add extraction of more metadata from terminologies to the terminologiesMetadata.csv, initially for elga-gmbh/termgit-dev#38

### Fixed

- Fix output param, beeing ignored previously for its path
- elga-gmbh/malac-ct#37 Parameter `convertFHIRServer` is now optional. Without providing it the [fhir.resources](https://pypi.org/project/fhir.resources/) library for FHIR XML <-> JSON conversion of FHIR XML and JSON files will be used.

## [4.4.4+20240603]

### Fixed

- Fix identification of terminology type when providing a `.1.svsextelga.xml` or `.2.svsextelga.xml`.
- Path to output file - if provided - is being taken into account.

## [4.4.3+20240410]

### Fixed

- Fix writing of language designations in `.2.svsextelga.xml` and `.2.outdatedcsv.csv`.

## [4.4.2+20240405]

### Fixed

- Fix writing of extensions in `.1.propcsv.xlsx`, `.1.propcsv.csv` and `.1.spreadct.xlsx`.

## [4.4.1+20240328]

### Fixed

- Fix creation of conceptOrder by adding `parentByConceptOrder` based on list index.

## [4.4.0+20240318]

### Added

- #11 Add support for [System OID](http://hl7.at/fhir/HL7ATCoreProfiles/4.0.1/StructureDefinition/at-core-ext-valueset-systemoid).
- #16 Add general support for extensions. However, each extension requires some custom integration in FHIR and FSH.
- elga-gmbh/malac-ct#31 Fix expansion timestamp for multiple appndProcTermTo CSVs and add argument for conversion timestamp.
- Add support of using `.2.claml.xml` for ValueSets

### Changed

- Use [fhir.resources](https://pypi.org/project/fhir.resources/) library for FHIR XML <-> JSON conversion because there are FHIR servers which do not support the `$convert` operation like the FHIR server in elga-gmbh/terminologit-tergi#4.

### Fixed

- #35 Ignore publishers with the name `see` as this is a placeholder if no publisher name is available.
- Fix URLs to fixed FHIR resources, using `CodeSystem/` instead of `CodeSystem-`
- Fix reading metadata in `.1.svsextelga.xml` and `.2.svsextelga.xml`
- Fix handling of misformatted dates in Excel.

## [4.3.1+20231218]

### Fixed

- Fix parsing expansion when inactive concepts exist in FHIR ValueSet.

## [4.3.0+20231113]

### Added

- !73 Add support of complex characters, changing the encoding of the `.1.propcsv.csv` if needed to utf-8 instead of cp1252

### Changed

- #25 Because `ValueSet.expansion.timestamp` got updated in every MaLaC-CT run, even if there were no changes, this timestamp was added to the metadata and will only change, if anything else in the metadata was changed.

### Fixed

- Fix concept order in `.1.propcsv.csv` and `.1.propcsv.xlsx` if children are stated before parents, that themselves do have parents.
- #23 Fix reading of contacts in `.1.fsh` and `.2.fsh`.
- #27 Fix contact handling when writing `.1.fsh`, `.2.fsh`, `.4.fhir.xml` and `.4.fhir.json`. A contact element can't exist and will not be rendered without a publisher element. So, if contacts exists, a default value for publisher will be used, if not existent. Additionally, the value from contact.telecom[0].value will be used as contact.name, if not existend.

## [4.2.1+20230918]

### Fixed

- elga-gmbh/malac-ct#26 Fix reading `.4.fhir.xml` CS with `filter`-Elements with an `operator`
- elga-gmbh/malac-ct#26 Fix writing `.1.fsh` CS with `filter`-Elements with an `value`

## [4.2.0+20230720]

### Added

- #5 Support `ValueSet.expansion.contains.inactive` and `ValueSet.compose.inactive`.
- Support expansions in `.2.fsh`.
- Coding properties can be parsed and exported in `.4.fhir.xml`, `.4.fhir.json`, `.1.propcsv.csv` and `.1.propcsv.xlsx`.
- Coding properties can be exported in `.1.fsh` and `.2.fsh`.
- Reference building for the missing child property with information from the parent property in the child

### Changed

- Refactor SVS regarding order of metadata-ifs like in the format itself and replace property name `hinweise` with `hints`

### Fixed

- Fix the specified metadata values of the bmg icd 10 (in 2023 they reused the 2022 catalog)
- Fix the specified metadata values of the bmg lkf

## [4.1.2+20230303]

### Fixed

- Disable sorting of concepts if there is no ordernumber for `.1.svsextelga.xml` and `.2.svsextelga.xml`.

## [4.1.1+20230224]

### Fixed

- Fix retrieval of identifier for `.1.svsextelga.xml` and `.2.svsextelga.xml`.

## [4.1.0+20230222]

### Added

- Create args for rest calls without verification.
- Add first austrian extension with the bmg lkf and the bmg version of Icd 10

### Changed

- Sort metadatacsv by first column when writing.

## [4.0.4+20230210]

### Fixed

- elga-gmbh/malac-ct#8 Fix type in VS within `.1.svsextelga.xml`, `.2.svsextelga.xml`, `.2.claml.xml`, and `.3.claml.xml`.

## [4.0.3+20230207]

### Fixed

- When reading concepts from ValueSet same concepts codes will be distinguished by their corresponding URL in order to correctly determine hierarchies.
- Add column `parentSystem` to `.1.propcsv.csv` and `.1.propcsv.xlsx` in order to have a clear correlation between parent code and its corresponding system.

## [4.0.2+20230207]

### Fixed

- elga-gmbh/malac-ct#7 Fix sort order of concepts when reading `.4.fhir.xml` or `.4.fhir.json`.

## [4.0.1+20230202]

### Fixed

- Fix use of `hierarchyMeaning`.

## [4.0.0+20230201]

### Added

- [TERGI-107](https://jira-neu.elga.gv.at/browse/TERGI-107) Support `CodeSystem.id` and `ValueSet.id`.

### Changed

- [TERGI-73](https://jira-neu.elga.gv.at/browse/TERGI-73) Upload possibility per args to multiple FHIR server
- [TERGI-107](https://jira-neu.elga.gv.at/browse/TERGI-107) Change canonical URLs from the scheme `BASE/RESOURCETYPE-ID` to `BASE/RESOURCETYPE/ID`.

### Fixed

- elga-gmbh/malac-ct#5 Read `ValueSet.expansion.contains.abstract` properly if `.4.fhir.xml` or `.4.fhir.json` is the input format.
- Fix reading of contact without telecom fails when reading `.1.propcsv.xlsx`.
- Fix use of `hierarchyMeaning`.
- Fix reading of `description` results if it contains `&#xD;&#xA;` when reading `.4.fhir.xml`.

## [3.1.4+20230118]

### Fixed

- Fix using name in enum of propcsv, not value

## [3.1.3+20221121]

### Fixed

- [CSD-2448](https://jira-neu.elga.gv.at/browse/CSD-2448) Fix superfluous line break in `Label` tags of `.2.claml.xml`.
- [TERGI-124](https://jira-neu.elga.gv.at/browse/TERGI-124) Fix handling of empty ClaML2 metas.
- Support reading repeating meta information (e.g. `identifier`, `contact`, etc.) in `.1.propcsv.xlsx`.

## [3.1.2+20221117]

### Fixed

- Fix handling of hints/hinweise and meaning/de-at

## [3.1.1+20221116]

### Fixed

- [TERGI-129](https://jira-neu.elga.gv.at/browse/TERGI-129) Converting from claml rubric `note` to fhir is going into the fhir element `definition`, so the other way around is now implemented

## [3.1.0+20221115]

### Added

- [TERGI-120](https://jira-neu.elga.gv.at/browse/TERGI-120) Support reading/writing of CodeSystem version in ValueSets.
- [TERGI-119](https://jira-neu.elga.gv.at/browse/TERGI-119) Add `.1.propcsv.xlsx` with same content as `.1.propcsv.csv` into an Excel. This format is specifically for authoring and has no focus on machine readability.

### Fixed

- [TERGI-118](https://jira-neu.elga.gv.at/browse/TERGI-118) Change quoting within fields within propCSV from `´` to `""` and within outdatedCSV from `´` to `''`.
- Fix reading of author in `.2.claml.xml`.
- Fix writing of concept status in `.2.claml.xml`.
- Fix using `&#10` instead of `\n` in all XML formats besides `.4.fhir.xml`.
- Fix handling of Beschreibung, Description and Version-Description in `.*.svsextelga.xml` and `.2.claml.xml`.
- Fix handling of contact and hints in `.2.claml.xml`.
- Fix handling of same content in prefereedLong, preferred, designation and note

## [3.0.1+20221018]

### Fixed

- Fix writing of author in `.2.claml.xml`.
- Fix the export of `.2.claml.xml` to comply with the standard.
- Fix handling of empty contact column in `.1.propcsv.csv`.

## [3.0.0+20221014]

### Added

- [TERGI-102](https://jira-neu.elga.gv.at/browse/TERGI-102) Allow definition of hierarchies in `.1.propcsv.csv` by using a `parent` column.

### Fixed

- [TERGI-60](https://jira-neu.elga.gv.at/browse/TERGI-60) Update split char from `#` to `^` for designations, also add support for `designation.use.userSelected`.
- [TERGI-118](https://jira-neu.elga.gv.at/browse/TERGI-118) Fix conversion between different file formats - especially `description`, `date`.
- [TERGI-102](https://jira-neu.elga.gv.at/browse/TERGI-102) Fix reading and writing of `contact` information within `.1.propcsv.csv`.

## [2.2.0+20220929]

### Added

- [TERGI-73](https://jira-neu.elga.gv.at/browse/TERGI-73) Add parameter `tergiTunnelToken` which allows access to all API endpoints of a tergi.

### Fixed

- [TERGI-111](https://jira-neu.elga.gv.at/browse/TERGI-111) Support `.1.svsextelga.xml` and `.2.svsextelga.xml` if concepts do not have `parentCodeSytemName` property.

## [2.1.2+20220913]

### Fixed
- [TERGI-98](https://jira-neu.elga.gv.at/browse/TERGI-98) Fix errors that came up reading HL7 International CodeSystems per *.4.fhir.xml
- [CSD-2288](https://jira-neu.elga.gv.at/browse/CSD-2288) Escape special XML characters for ClaML v2, ClaML v3, and for SVSextELGA v2 files.

## [2.1.1+20220726]

### Fixed
- [TERGI-99](https://jira-neu.elga.gv.at/browse/TERGI-99) Fix sort 4 concepts with multiple parents, like there is in ucum

## [2.1.0+20220602]

### Added

- [TERGI-64](https://jira-neu.elga.gv.at/browse/TERGI-64) Add `.2.outdatedcsv.xml` and `.2.svsextelga.xml` both of which will provide all concept properties.

## [2.0.3+20220516]

### Changed

- [TERGI-75](https://jira-neu.elga.gv.at/browse/TERGI-75) MaLaC-CT will not set a resource's language if language is missing (parameter `-langArg`). However, CLI parameter `-langArg` will affect ClaML v3 as language is required there.

### Fixed

- [TERGI-66](https://jira-neu.elga.gv.at/browse/TERGI-66) Fix not lowering first letter of property names
- [TERGI-81](https://jira-neu.elga.gv.at/browse/TERGI-81) Fix using whole url for references to codesystems

## [2.0.2+20220421]

### Fixed

- Fix invocation of methods.
- Fix handling of Rubrics without `@kind`.

## [2.0.1+20220420]

### Fixed

- Import missing module `os`.

## [2.0.0+20220420]

### Added

- [TERGI-16](https://jira-neu.elga.gv.at/browse/TERGI-16) Direct support of FHIR XML without the need for SUSHI.
- [TERGI-23](https://jira-neu.elga.gv.at/browse/TERGI-23) Support external CodeSystems as source for ValueSet concepts (e.g. `http://loinc.org`).
- Enhance `ConceptDesignation.use` in order to properly parse/write `Coding` values.
- Write `ValueSet.expansion.contains.designation` for FSH v1.
- Print error message from FHIR server if file conversion fails.
- Write properties according to FSH v1 in FSH v2.
- Support fragment CodeSystems when reading ClaML v2.

### Changed

- Only read identifies of type `urn:oid:` when parsing FSH v1.
- Correct `__str__` method for `Property` and `CSConcept.ConceptProperty`.
- Rename some existing methods.
- Correct typos.

### Removed

- [TERGI-16](https://jira-neu.elga.gv.at/browse/TERGI-16) Remove CLI parameters `-sushi` and `-gofsh` as they have been replaced by custom implementation.
- Remove support for automatic Zuppl-creation by specifying `-CSSuppl4VS` as CLI parameter.
- Remove `excludeNotForUI` as expansion parameter.

### Fixed

- Fix structure of `ValueSet.compose.lockedDate` and `ValueSet.compose.inactive` for FSH v1.
- Fix support of CodeSystems without identifier.
- Fix writing of designations in ClaML v3.
- Fix use of languages when writing ClaML v2.

## [1.1.0+20220315-beta]

### Added

- detection of retired concepts/codes
- manual integration test with a gilab ci/cd
- outdatedCsv v1 support
- function for oid gain from resource cannonical name

### Changed

- execution of sushi for newest sushi version
- encoding of propCsv and delimeters to excel friendly variant
- argument handling

### Fixed

- Zuppl generation
- gofsh trigger
- using python standard libraries only
- publisher & author handling
- empty description handling
- date management

## [1.0.1+20220131-beta]

### Fixed

- Zuppl management
- fsh1 hierarchy using all-codes instead of groups-only
- svsextelga1 returning status active

## [1.0.0+20211231-beta]

### Added

- Zuppl (codesystem supplement for valuesets, to save all attributes) handling
- SVSextELGA1 support

### Changed

- claml2 with facts from german claml experts
- sysout to print
- argument handling

### Fixed

- handling of empty and none values
- handling of paths for unix and windows machines

## [0.4.0+20211130-alpha]

### Changed

- args handling with empty or null output (convert to all known formats)
- args handling for fhir xml or json as in or out
- file prefixes from CS- and VS- to ValueSet- and CodeSystem-, to comply with IG publisher's naming convention
- argument handling

### Fixed

- handling of tables in claml (by igoring them at first)
- sushi's needed folder structure
- subprocesses calling

## [0.3.0+20211103-alpha]

### Added

- sushi support for converting from fsh to fhir json
- gofsh support for converting from fhir json to fsh
- fhirserver support for converting from fhir json to fhir xml and the possibility to upload fhir to a given server

## [0.2.0+20210813-alpha]

### Added

- fsh2 support
- claml2 support

### Changed

- malac_ct with simplified argument parsing and new dynamic module/class loading
- argument handling

### Fixed

- fsh1 with bugfixes
- claml3 with bugfixes

## [0.1.0+20210617-alpha]

### Added

- argument-handling with -i, -o, -oclass & -argsLang
- baseclass as a proprietary csv with all attributes of fhir and additional needed ones
- support for fsh v1 (fsh1)
- support for ClaMl v3 (claml3)
