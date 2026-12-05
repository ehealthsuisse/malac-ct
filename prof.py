import argparse
import sys

# keyword for -prof that activates the matching shareable profile of the processed resource type
SHAREABLE_ALIAS = "shareable"

CANONICAL_SHAREABLE_CODESYSTEM = "http://hl7.org/fhir/StructureDefinition/shareablecodesystem"
CANONICAL_SHAREABLE_VALUESET = "http://hl7.org/fhir/StructureDefinition/shareablevalueset"
CANONICAL_SHAREABLE_CONCEPTMAP = "http://hl7.org/fhir/StructureDefinition/shareableconceptmap"


class ShareableCSVSError(Exception):
    def __init__(self, keyword, profile=None):
        self.keyword = keyword
        self.profile = profile
        target = profile if profile else "ShareableCodeSystem/ShareableValueSet/ShareableConceptMap"
        super().__init__(f"Terminology is not compliant with the profile {target}, missing element : '{keyword}'")


class ProfileDefinition():
    """A profile that may be activated via -prof or via meta.profile of the input.

    canonical -- exact canonical incl. a possible version suffix, used as key
    resource_type -- the only resource type ('CodeSystem', 'ValueSet', 'ConceptMap') the profile applies to
    check -- function(input) that validates and completes the input
    """
    def __init__(self, canonical, resource_type, check=None):
        self.canonical = canonical
        self.resource_type = resource_type
        self.check = check


def _raise_for_missing_element(canonical, required_elements):
    """raises a ShareableCSVSError for the first missing element of the list of (element name, value)."""
    for element_name, value in required_elements:
        if not value:
            raise ShareableCSVSError(element_name, canonical)


def _complete_optional_elements(input):
    """completes the optional elements of a Shareable CodeSystem/ValueSet with defaults, if they are missing."""
    if not input.get_description():
        input.prof_set_description("-")
    if input.get_experimental() is None:
        input.prof_set_experimental(False)
    if not input.get_publisher():
        input.prof_set_publisher("Not specified")
    if not input.get_contact():
        input.prof_add_default_contact()


def _apply_shareable_codesystem_or_valueset(input, canonical):
    # validate first, so that an invalid input is not changed
    _raise_for_missing_element(canonical, [
        ("url", input.get_url()),
        ("status", input.get_status()),
        ("name", input.get_name()),
        ("version", input.get_version()),
        ("concept", input.get_concept()),
    ])
    _complete_optional_elements(input)
    input.prof_add_profile(canonical)


def check_shareable_codesystem(input):
    _apply_shareable_codesystem_or_valueset(input, CANONICAL_SHAREABLE_CODESYSTEM)


def check_shareable_valueset(input):
    _apply_shareable_codesystem_or_valueset(input, CANONICAL_SHAREABLE_VALUESET)


def check_shareable_conceptmap(input):
    """Shareable ConceptMap: url, version, title, status and at least one group are mandatory,
    description and experimental are completed. Publisher and contact are not part of the profile and stay untouched."""
    # validate first, so that an invalid input is not changed
    _raise_for_missing_element(CANONICAL_SHAREABLE_CONCEPTMAP, [
        ("url", input.get_url()),
        ("version", input.get_version()),
        ("title", input.get_title()),
        ("status", input.get_status()),
        ("group", input.get_group()),
    ])
    if not input.get_description():
        input.prof_set_description("-")
    if input.get_experimental() is None:
        input.prof_set_experimental(False)
    input.prof_add_profile(CANONICAL_SHAREABLE_CONCEPTMAP)


# all known profiles with their canonical as key, several profiles per resource type are allowed
PROFILE_REGISTRY = {
    CANONICAL_SHAREABLE_CODESYSTEM: ProfileDefinition(CANONICAL_SHAREABLE_CODESYSTEM, "CodeSystem", check_shareable_codesystem),
    CANONICAL_SHAREABLE_VALUESET: ProfileDefinition(CANONICAL_SHAREABLE_VALUESET, "ValueSet", check_shareable_valueset),
    CANONICAL_SHAREABLE_CONCEPTMAP: ProfileDefinition(CANONICAL_SHAREABLE_CONCEPTMAP, "ConceptMap", check_shareable_conceptmap),
}


def prof_argument(value):
    """argparse type for -prof: the keyword 'shareable' or the canonical of a known profile."""
    if value == SHAREABLE_ALIAS or value in PROFILE_REGISTRY:
        return value
    raise argparse.ArgumentTypeError(
        "unknown profile '" + value + "'. Allowed values: " + ", ".join([SHAREABLE_ALIAS] + list(PROFILE_REGISTRY)))


def _warn(message):
    print("WARNING: " + message, file=sys.stderr)


def resolve_active_profiles(cli_prof, resource_profiles, resource_type):
    """Return the profiles that are active for a resource of the given type.

    Active profiles are the CLI -prof values united with the meta.profile canonicals of the input resource,
    reduced to the profiles that apply to resource_type. Without request nothing is active.

    cli_prof -- list of -prof values or None
    resource_profiles -- list of meta.profile canonicals of the input resource or None
    resource_type -- 'CodeSystem', 'ValueSet' or 'ConceptMap', every other value activates nothing
    """
    active = {}
    if resource_type not in {one.resource_type for one in PROFILE_REGISTRY.values()}:
        return []

    for one_cli in cli_prof or []:
        if one_cli == SHAREABLE_ALIAS:
            for one_profile in PROFILE_REGISTRY.values():
                if one_profile.resource_type == resource_type:
                    active[one_profile.canonical] = one_profile
        elif one_cli in PROFILE_REGISTRY:
            if PROFILE_REGISTRY[one_cli].resource_type == resource_type:
                active[one_cli] = PROFILE_REGISTRY[one_cli]
            else:
                print("-prof " + one_cli + " is ignored, because the resource is a " + resource_type + ".")

    for one_meta in resource_profiles or []:
        one_meta = one_meta.strip() if one_meta else one_meta
        if one_meta in PROFILE_REGISTRY:
            if PROFILE_REGISTRY[one_meta].resource_type == resource_type:
                active[one_meta] = PROFILE_REGISTRY[one_meta]
            else:
                _warn("meta.profile " + one_meta + " does not apply to a " + resource_type + " and is not activated.")
        elif one_meta and "|" in one_meta and one_meta.split("|")[0] in PROFILE_REGISTRY:
            _warn("meta.profile " + one_meta + " has a version that is not supported, the compliance is not activated.")

    return list(active.values())


def apply_shareable_compliance(input, cli_prof):
    """Resolve the active profiles of the parsed input and run their checks.

    The checks are called after parsing, so that the CLI arguments and the meta.profile of the input are known.
    Without -prof and without a declared profile the input stays untouched.
    """
    resource_type = input.get_resource()
    resource_profiles = input.get_profiles()
    active = resolve_active_profiles(cli_prof, resource_profiles, resource_type)
    input.activated_profile_list = [one.canonical for one in active]
    for one_profile in active:
        if one_profile.check is not None:
            one_profile.check(input)
