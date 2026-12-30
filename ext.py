import prop_csv_and_master as pcam

# TODO check if this class could get removed
class ReplacedBy():
    extension_canonical = 'http://hl7.org/fhir/StructureDefinition/codesystem-replacedby'

    # elements the extension belongs to, like StructureDefinition.context in FHIR
    context = ('CodeSystem.concept',)

    # specify, if this extension may be exported more than once in the same place
    allow_export_multiple = False

    def add_extension(the_element, string):
        if not hasattr(the_element, 'extension'):
            the_element.extension = []

        the_extension = pcam.Extension()
        the_extension.url = ReplacedBy.extension_canonical
        the_extension.value = pcam.Coding(string)
        the_extension.type = pcam.ExtensionType.coding

        the_element.extension.append(the_extension)

class ConceptOrder():
    extension_canonical = 'http://hl7.org/fhir/StructureDefinition/valueset-conceptOrder'

    # elements the extension belongs to, like StructureDefinition.context in FHIR
    context = ('ValueSet.compose.include.concept', 'ValueSet.expansion.contains')

    # specify, if this extension may be exported more than once in the same place
    allow_export_multiple = True

    def add_extension(the_element, number):
        if not hasattr(the_element, 'extension'):
            the_element.extension = []

        the_extension = pcam.Extension()
        the_extension.url = ConceptOrder.extension_canonical
        the_extension.value = int(number)
        the_extension.type = pcam.ExtensionType.integer

        the_element.extension.append(the_extension)

class EffectivePeriod():
    """R5 effectivePeriod of CodeSystem, ValueSet and ConceptMap, carried in R4 by a standard extension of the resource.

    The value is start|end, as in the metadata of the tables.
    """
    extension_canonical = 'http://hl7.org/fhir/StructureDefinition/resource-effectivePeriod'

    # elements the extension belongs to, like StructureDefinition.context in FHIR
    context = ('CodeSystem', 'ValueSet', 'ConceptMap')

    def from_metadata(value, place):
        return pcam.parse_period(value, "effectivePeriod", place)

    def from_fhir(the_extension):
        if period := the_extension.get_valuePeriod():
            # start and end may exist without a value, if they only have an extension (e.g. data-absent-reason)
            start, end = ((tmp and tmp.get_value() or "").strip() for tmp in (period.get_start(), period.get_end()))
            return start + "|" + end if start or end else None

    def to_fhir(globals, the_extension, value):
        start, end = (globals.get('dateTimeSub')(value=tmp) if tmp else None for tmp in value.split("|"))
        the_extension.set_valuePeriod(globals.get('PeriodSub')(start=start, end=end))

class ConceptMapProperty():
    """R5 ConceptMap.property carried in R4 by the xver extension on ConceptMap.

    Not registered in extensions_dict, see ConceptMapTargetProperty.
    """
    extension_canonical = 'http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.property'

class ConceptMapTargetProperty():
    """R5 ConceptMap.group.element.target.property carried in R4 by the xver extension.

    Not registered in extensions_dict: it is a mandatory part of the ConceptMap spreadCT format,
    not an optional extension that may be switched on with -ext.
    """
    extension_canonical = 'http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.group.element.target.property'

class ConceptMapUnmappedRelationship():
    """R5 ConceptMap.group.unmapped.relationship carried in R4 by the xver modifierExtension.

    Not registered in extensions_dict, see ConceptMapTargetProperty.
    """
    extension_canonical = 'http://hl7.org/fhir/5.0/StructureDefinition/extension-ConceptMap.group.unmapped.relationship'
