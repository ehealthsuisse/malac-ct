import argparse
from datetime import datetime
import os
import sys
import time
import prof

# malac directly convertable classes as dictionary with fileending as key, first element value with module and second element with official name
listOClasses = {
    ".1.propcsv.csv": ["prop_csv_and_master", "PropCsvAndMaster"],
    ".1.propcsv.xlsx": ["prop_csv_and_master", "PropCsvAsXLSX"],
    # management decision: no spreadct csvs
    #".data.1.spreadct.csv": ["prop_csv_and_master", "SpreadCT"], # additionally a special check is beeing made, if the mandatory .meta.1.spreadct.csv file does exist
    ".1.spreadct.xlsx": ["prop_csv_and_master", "SpreadCTasXLSX"],
    ".1.outdatedcsv.csv": ["outdated_csv", "OutdatedCsv1"],
    ".2.outdatedcsv.csv": ["outdated_csv", "OutdatedCsv2"],
    ".2.claml.xml":["claml2", "ClaML2Sub"],
    ".3.claml.xml":["claml3", "ClaML3Sub"],
    ".1.fsh":["fsh1", "Fsh1"],
    ".2.fsh":["fsh2", "Fsh2"],
    ".1.svsextelga.xml":["svsextelga", "SVSextELGA1Sub"],
    ".2.svsextelga.xml":["svsextelga", "SVSextELGA2Sub"],
    ".4.fhir.xml":["fhir4_cs_vs_cm", "FHIR4CsVsCm"],
    ".4.fhir.json":["fhir4_cs_vs_cm", "FHIR4CsVsCmJson"]
    }
listIClasses = listOClasses | {
    ".icd.mdb":["ext_aut", "BMGICD"],
    ".lkf.mdb":["ext_aut", "BMGLKF"]
    }

# file endings that are supported for ConceptMaps, all other formats only support CodeSystems and ValueSets
conceptMapSupportedClasses = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx", ".4.fhir.xml", ".4.fhir.json"]

# dictionary of the known extensions, they are always kept, if they are part of the input. "-ext" only adds a missing SystemOid
# the class contains everything else, e.g. the elements the extension belongs to (context), its name is also the name in tables
extensions_dict = {
    "http://hl7.at/fhir/HL7ATCoreProfiles/4.0.1/StructureDefinition/at-core-ext-valueset-systemoid":["ext_aut", "SystemOid"],
    "http://hl7.org/fhir/StructureDefinition/codesystem-replacedby":["ext","ReplacedBy"], #TODO specific FHIR version?
    "http://hl7.org/fhir/StructureDefinition/valueset-conceptOrder":["ext","ConceptOrder"],
    "http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod":["ext","EffectivePeriod"]
    }

# file endings that keep every extension of a concept, the other formats write at most the known ones
allExtensionsSupportedClasses = [".1.propcsv.csv", ".1.propcsv.xlsx", ".1.spreadct.xlsx", ".2.claml.xml"]

def get_extension_class(url):
    """Return the class of a known extension. Only the module of this extension is loaded."""
    module_name, class_name = extensions_dict[url]
    return getattr(__import__(module_name), class_name)

def get_extension_context(url):
    """Return the elements a known extension belongs to, for an unknown extension there are none."""
    return get_extension_class(url).context if url in extensions_dict else ()

def get_easy_extension(name, of_resource=False):
    """Return the class of the known extension with this name in a table, or None.

    of_resource -- True for the metadata (e.g. effectivePeriod), False for the columns of the concepts (e.g. conceptOrder)
    """
    for url, (_, class_name) in extensions_dict.items():
        # only the element of a concept has a dot, e.g. ValueSet.compose.include
        if class_name.lower() == name.lower() and of_resource == ("." not in get_extension_context(url)[0]):
            return get_extension_class(url)

def get_extension_urls(concept, element):
    """Return the URLs of all extensions of the concept that have to be written to the element.

    element -- e.g. ValueSet.compose.include.concept, compose.exclude has the same extensions as compose.include
    """
    used_urls = {extension.url for extension in getattr(concept, "extension", None) or []}
    return [url for url in extensions_dict if url in used_urls and element in get_extension_context(url)]

def get_unsupported_extensions(input):
    """Return the names of all extensions of concepts that are not known for this resource, only allExtensionsSupportedClasses can keep them."""
    resource = input.get_resource()
    if resource not in ("CodeSystem", "ValueSet"):
        return []
    urls = dict.fromkeys(extension.url for concept in input.get_concept() for extension in getattr(concept, "extension", None) or [])
    return ["concept.extension (" + str(url) + ")" for url in urls
            if not any(element.startswith(resource + ".") for element in get_extension_context(url))]

def ext_argument(value):
    """argparse type for -ext: only canonicals of the known extensions are allowed."""
    if value in extensions_dict:
        return value
    if value in prof.PROFILE_REGISTRY:
        raise argparse.ArgumentTypeError("'" + value + "' is a profile and not an extension, use -prof instead.")
    raise argparse.ArgumentTypeError("unknown extension '" + value + "'. Allowed values: " + ", ".join(extensions_dict))

descriptionText = "This is the MArkup LAnguage Converter for Clinical Terminologies, short MaLaC-CT. See arguments for more details."
versionNumber = "5.2.0+2026xxxx"

def default_conversion_timestamp():
    """Timestamp of the conversion, it is also the expansion timestamp of a ValueSet."""
    return datetime.now().strftime("%Y-%m-%dT%X.0000Z")

def init_argparse() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=descriptionText)
    parser.add_argument(
        "-i", "--input", help='the input file, classification is detected automaticly', required=True
    )
    parser.add_argument(
        "-o", "--output", help='the output file, if none is given MaLaC-CT will convert into all other known formats.', required=False
    )
    parser.add_argument(
        "-langArg", "--argumentLanguage", help='a fixed language for the output classification ClaML v3, use offical language codes only, see http://www.ietf.org/rfc/rfc3066.txt.', required=False
    )
    parser.add_argument(
        "-up2addlServer", "--uploadToAdditionalFHIRServer", action='append', help="Upload the FHIR JSON to an additional FHIR Server", required=False
    )
    parser.add_argument(
        "-url", "--fhirIgUrl", help="the home adress of the FHIR IG Publisher URL, to fill a predefined url in the resource", required=False
    )
    parser.add_argument(
        "-appndProcTermTo", "--appendProcessedTerminologyTo", action='append', help="Appends the processed terminology to a given csv", required=False
    )
    parser.add_argument(
        "-incHierarchyExt4VS", "--includeHierarchyExtension4ValueSet", action='store_true', help="Includes the hierarchy extension wenn creating ValueSets", required=False
    )
    parser.add_argument(
        "-turnOffVerif", "--turnOffVerification", action="store_false", help='Do not use this argument, if you dont know what it does! Only for private networks! Turns of the verification of the certificate. There will also be ssl-warnings from urllib3.', required=False
    )
    parser.add_argument(
        "-convTs", "--conversionTimestamp", help="Specify the conversion timestamp which is also used as expansion timestamp in case of value set resources.", required=False
    )
    parser.add_argument(
        '-ext', '--extension', action='append', type=ext_argument, help='Specify the canonical URL of the FHIR extension that shall be activated.', required=False
    )
    parser.add_argument(
        '-prof', '--profile', action='append', type=prof.prof_argument, help="Activate the compliance with a FHIR profile. Use 'shareable' to activate the matching Shareable profile (ShareableCodeSystem, ShareableValueSet or ShareableConceptMap) of the processed resource, or specify the canonical URL of one profile. Profiles may also be activated by meta.profile of the input.", required=False
    )
    parser.add_argument(
        '-rtI', '--roundtripInput', action='store_true', help="Overwrite the input with the input written again in its own format (e.g. trimmed and sorted), if the round trip check over .4.fhir.json (for FHIR inputs over .1.propcsv.csv) shows no difference.", required=False
    )
    parser.add_argument(
        '-rtDir', '--roundtripDirectory', help="the directory for the artefacts of the round trip check, default is a directory <name>.roundtrip next to the output or the input, that only remains if there are differences.", required=False
    )
    parser.add_argument(
        '-rtSkip', '--roundtripSkip', action='store_true', help="Do not run the round trip check after the conversion. The check shows what a conversion loses, but it takes a lot of time for large terminologies. It can not be used together with -rtI.", required=False
    )
    parser.add_argument(
        '-rtPrint', '--roundtripPrint', action='store_true', help="Print the content of the diffs of the round trip check on the console: the differences of every format and, if -rtI rewrites the input, the changes made to the input. It can not be used together with -rtSkip.", required=False
    )
    return parser

def detectClassByEnding(filename):
    for iclass in listIClasses:
        if filename.endswith(iclass):
            return listIClasses[iclass],iclass
    sys.exit("The classification could not be detected from the file name. \n %s" % descriptionText)

def upload_to_fhir_server(input, iClass, FHIRServer, FHIRServerUser, FHIRServerUserPassword, FHIRServerTergiTunnelToken, verification, failIfUploadGoesWrong=False):
    import requests
    import os
    import time

    headers={ 'Content-Type' : 'application/fhir+json; charset=utf-8' }
    if (FHIRServerTergiTunnelToken):
        headers['tergi-tunnel-token'] = FHIRServerTergiTunnelToken

    auth = None
    if (FHIRServerUser and FHIRServerUserPassword):
        auth = (FHIRServerUser, FHIRServerUserPassword)

    if ("CodeSystem-" in input):
        FHIRServer += "CodeSystem/"+os.path.basename(input.replace(iClass,"").replace("CodeSystem-","")).lower()
    elif ("ValueSet-" in input):
        FHIRServer += "ValueSet/"+os.path.basename(input.replace(iClass,"").replace("ValueSet-","")).lower()
    else:
        sys.exit("The FHIR Ressource Type could not be detected from the file name. \n %s" % descriptionText)

    with open(input.replace(iClass,".4.fhir.json"), 'rb') as json_format_file:
        # retry 3 times
        for attempt in range(3):
            try:
                json_format_file.seek(0)  # reset file pointer for retry
                if auth is None:
                    res = requests.put(FHIRServer, headers=headers, data=json_format_file, verify=verification, timeout=(30, 900))  # timeout(connect, read/response)
                else:
                    res = requests.put(FHIRServer, headers=headers, auth=auth, data=json_format_file, verify=verification, timeout=(30, 900))  # timeout(connect, read/response)
                break

            except requests.exceptions.ConnectionError as e:
                if attempt < 2:  # still some retries left
                    print(f"Connection error (attempt {attempt + 1}/3), retrying in 60 seconds...")
                    time.sleep(60)
                    
                    continue
                else:  # last try failed
                    print(f"Connection failed after 3 attempts: {e}")
                    raise
            
            except requests.exceptions.Timeout as e:
                print(f"Timeout after 900 seconds: {e}")
                raise  # no retry for a timeout (server is too slow)


    if failIfUploadGoesWrong:
        try:
            res.raise_for_status()
        except requests.exceptions.HTTPError as e:
            print(f"ERROR: HTTP {res.status_code} - {res.text}")
            raise

def main() -> None:
    start = time.time()
    print("-------------------- MaLaC-CT "+versionNumber+" started --------------------")

    parser = init_argparse()
    args = parser.parse_args()
    if args.roundtripSkip and args.roundtripInput:
        parser.error("-rtI (--roundtripInput) needs the round trip check, it can not be used together with -rtSkip (--roundtripSkip).")
    if args.roundtripPrint and args.roundtripSkip:
        parser.error("-rtPrint (--roundtripPrint) prints the result of the round trip check, it can not be used together with -rtSkip (--roundtripSkip).")

    print("converted "+args.input+" to")

    # look at the name of the input file and load the classification,
    iClassValue,iClass = detectClassByEnding(args.input)

    # ConceptMaps are only supported in a subset of the formats, see conceptMapSupportedClasses
    isConceptMap = args.input.replace("\\", "/").rpartition("/")[2].startswith("ConceptMap-")
    if isConceptMap and iClass not in conceptMapSupportedClasses:
        sys.exit("A ConceptMap is only supported as input in the formats: " + ", ".join(conceptMapSupportedClasses) + ".")

    # management decision: no spreadct csvs
    # special handling of .data.1.spreadct.csv, check if *.meta.1.spreadct.csv exists
    #if iClass == ".data.1.spreadct.csv":
    #    import os
    #    if not os.path.exists(args.input.replace(".data.1.spreadct.csv",".meta.1.spreadct.csv")):
    #        sys.exit("The spreadCT format requires beside the *.data.1.spreadct.csv a mandatory *.meta.1.spreadct.csv in the same folder! \n %s" % descriptionText)

    # does the same as 'from [modulename/iClass[0]] import [classname/iClass[1]] as inputClass]'
    iModule = __import__(iClassValue[0])
    inputClass = getattr(iModule, iClassValue[1])

    # add globalUrl as class variable for outdatedcsv - would not be able to access it otherwise
    inputClass.globalUrl = args.fhirIgUrl
    # serialize the input file
    input = inputClass.parse(args.input)
    input.globalUrl = args.fhirIgUrl
    input.filename = args.input

    # read activated extensions
    input.activated_extension_dict = {}
    input.applied_extension_list = []
    if args.extension:
        for extension in args.extension:
            if extension in extensions_dict:
                input.activated_extension_dict[extension] = extensions_dict[extension]

    # activate the requested profiles (-prof and meta.profile of the input) and apply their checks
    prof.apply_shareable_compliance(input, args.profile)

    # append to all processedTerminology lists, an unchanged terminology keeps its timestamp
    timestamp = args.conversionTimestamp if args.conversionTimestamp else default_conversion_timestamp()
    if args.appendProcessedTerminologyTo:
        input.processedTerminologies = args.appendProcessedTerminologyTo[0]
        for csv2AppendTo in args.appendProcessedTerminologyTo:
            timestamp = input.appendMetaDataTo(csv2AppendTo, timestamp)

    # the expansion timestamp of a ValueSet is needed in any case. An expansion of the input is only copied, so it keeps its timestamp
    if not getattr(input, "metadata_change_timestamp", None):
        input.metadata_change_timestamp = args.conversionTimestamp or input.get_expansion_timestamp() or timestamp

    # sort the input
    if 'CodeSystem-' in input.filename:
        input.sortConceptsExpandStyle()
    elif 'ValueSet-' in input.filename:
        input.sort_VS_concepts_by_conceptOrder()

    # the written outputs are needed for the round trip check
    written_outputs = {}
    # the formats that did not get the filters and whole code systems of a ValueSet, see get_concept_with_code
    outputs_without_definition = []

    # do the converting for every class known, or if fixed in output, once and break out the loop
    for oClass in listOClasses:
        if not args.input.endswith(oClass):
            # without a fixed output, a ConceptMap is only converted into the supported formats
            if isConceptMap and args.output == None and oClass not in conceptMapSupportedClasses:
                continue
            oClassValue = listOClasses[oClass]
            if args.output != None: # overwrite output variables if there is an fixed output
                oClassValue,oClass = detectClassByEnding(args.output)
                if isConceptMap and oClass not in conceptMapSupportedClasses:
                    sys.exit("A ConceptMap is only supported as output in the formats: " + ", ".join(conceptMapSupportedClasses) + ".")
            # does the same as 'from [modulename/iClass[0]] import [classname/iClass[1]] as outputClass]'
            oModule = __import__(oClassValue[0])
            outputClass = getattr(oModule, oClassValue[1])

            # open a new file and export to output file
            output_path = args.output if args.output else args.input.replace(iClass,oClass)
            try:
                with open(output_path, 'w', newline='', encoding='utf-8') as outfile:
                    startFormat = time.time()
                    outputClass.exporto(input, outfile, outputClass, args.argumentLanguage, args.includeHierarchyExtension4ValueSet)
                    print("*"+oClass+" (in "+str(round(time.time()-startFormat,3))+" seconds)")
            except (Exception, SystemExit):
                # do not leave an empty or incomplete output file
                if os.path.exists(output_path):
                    os.remove(output_path)
                raise
            written_outputs[oClass] = output_path
            if getattr(input, "definition_left_out", False):
                outputs_without_definition.append(oClass)
                input.definition_left_out = False

            if args.output != None: # if there is an fixed output, do the loop just once
                break

    if (unsupported_extensions := get_unsupported_extensions(input)) \
            and (endings := [ending for ending in written_outputs if ending not in allExtensionsSupportedClasses]):
        print("WARNING: the following extensions are not supported and were not written to " + ", ".join(endings) + ": "
              + ", ".join(unsupported_extensions), file=sys.stderr)

    if outputs_without_definition:
        print("WARNING: filters and whole code systems are not supported and were not written to " + ", ".join(outputs_without_definition)
              + ", only the concepts of the ValueSet.", file=sys.stderr)

    # round trip check of the input and optional rewrite of the input, it must never break the conversion
    if not args.roundtripSkip:
        try:
            import roundtrip
            roundtrip.check_input(input, args.input, written_outputs, args.argumentLanguage, args.includeHierarchyExtension4ValueSet,
                                args.roundtripDirectory, args.output, args.roundtripInput, args.roundtripPrint)
        except (Exception, SystemExit) as error:
            print("WARNING: the round trip check failed: " + str(error.code if isinstance(error, SystemExit) else error), file=sys.stderr)

    if args.uploadToAdditionalFHIRServer:
        for addlServer in args.uploadToAdditionalFHIRServer:
            startUpload = time.time()
            import json
            addlServerDict = json.loads(addlServer)
            upload_to_fhir_server(args.input, iClass, addlServerDict["FHIRServer"], addlServerDict["FHIRServerUser"], addlServerDict["FHIRServerUserPassword"], addlServerDict["FHIRServerTergiTunnelToken"], args.turnOffVerification)
            print("uploaded to additional FHIR server named "+ addlServerDict["FHIRServer"]+" (in "+str(round(time.time()-startUpload,3))+" seconds)")

    print("altogether in "+str(round(time.time()-start,2))+" seconds.")
    print("-------------------- MaLaC-CT ended --------------------")

if __name__ == "__main__":
    # a message may contain characters that the console or a log file does not know, e.g. with cp1252 on Windows
    sys.stdout.reconfigure(errors="backslashreplace")
    main()
