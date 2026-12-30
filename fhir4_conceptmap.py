#!/usr/bin/env python

#
# Generated Sun Nov 29 15:03:59 2026 by generateDS.py version 2.43.3.
# Python 3.12.6 (tags/v3.12.6:a4a2d2b, Sep  6 2024, 20:11:23) [MSC v.1940 64 bit (AMD64)]
#
# Command line options:
#   ('--no-questions', '')
#   ('-f', '')
#   ('--export', 'write json')
#   ('--use-namespacedef-instead-of-namespaceprefix-for', 'xhtml')
#   ('--super', 'fhir4_conceptmap_super')
#   ('-o', 'fhir4_conceptmap_super.py')
#   ('-s', 'fhir4_conceptmap.py')
#
# Command line arguments:
#   conceptmap.xsd
#
# Command line:
#   generateDS.py --no-questions -f --export="write json" --use-namespacedef-instead-of-namespaceprefix-for="xhtml" --super="fhir4_conceptmap_super" -o "fhir4_conceptmap_super.py" -s "fhir4_conceptmap.py" conceptmap.xsd
#
# Current working directory (os.getcwd()):
#   generateds
#

import os
import sys
from lxml import etree as etree_
from typing import List as List_

import fhir4_conceptmap_super as supermod
import prop_csv_and_master as pcam
import fhir4_cs_vs_cm as f4csvscm

import ext

# Cross-version extensions (hl7.fhir.uv.xver-r5.r4) used to carry R5-only elements in R4
CM_XVER_PROPERTY_URL = ext.ConceptMapProperty.extension_canonical
CM_XVER_TARGET_PROPERTY_URL = ext.ConceptMapTargetProperty.extension_canonical
CM_XVER_UNMAPPED_RELATIONSHIP_URL = ext.ConceptMapUnmappedRelationship.extension_canonical

def cm_build_property_declaration_extension(property_code, property_type, property_uri=None, property_description=None):
    """Build the xver extension that declares a ConceptMap.property (code, uri, description, type)."""
    the_code_extension = ExtensionSub(url="code")
    the_code_extension.set_valueCode(codeSub(value=property_code))

    the_type_extension = ExtensionSub(url="type")
    the_type_extension.set_valueCode(codeSub(value=property_type))

    the_property_extension = ExtensionSub(url=CM_XVER_PROPERTY_URL)
    the_property_extension.add_extension(the_code_extension)

    if property_uri:
        the_uri_extension = ExtensionSub(url="uri")
        the_uri_extension.set_valueUri(uriSub(value=property_uri))
        the_property_extension.add_extension(the_uri_extension)

    if property_description:
        the_description_extension = ExtensionSub(url="description")
        the_description_extension.set_valueString(stringSub(value=property_description))
        the_property_extension.add_extension(the_description_extension)

    the_property_extension.add_extension(the_type_extension)
    return the_property_extension


def cm_parse_property_declaration_extension(one_extension):
    """Transform the xver ConceptMap.property extension into a pcam.Property (None if incomplete)."""
    property_code = None
    property_uri = None
    property_description = None
    property_type = None

    for one_sub_extension in one_extension.get_extension() or []:
        sub_url = cm_get_extension_url(one_sub_extension)

        if sub_url == "code":
            if tmp := one_sub_extension.get_valueCode():
                property_code = tmp.get_value()
        elif sub_url == "uri":
            if tmp := one_sub_extension.get_valueUri():
                property_uri = tmp.get_value()
        elif sub_url == "description":
            if tmp := one_sub_extension.get_valueString():
                property_description = tmp.get_value()
        elif sub_url == "type":
            if tmp := one_sub_extension.get_valueCode():
                property_type = tmp.get_value()

    if not property_code or not property_type:
        return None

    try:
        the_type = pcam.PropertyCodeType(property_type)
    except ValueError:
        sys.exit(
            "Invalid ConceptMap.property type '"
            + str(property_type)
            + "' for property '"
            + str(property_code)
            + "'."
        )

    return pcam.Property(code=property_code, uri=property_uri, description=property_description, type=the_type)

def cm_get_extension_url(one_extension):
    """Return the url of an extension as plain string."""
    tmp = one_extension.get_url()
    if tmp is not None and hasattr(tmp, "get_value"):
        return tmp.get_value()
    return tmp


def cm_build_target_property_extension(target_property):
    """Transform a pcam.CMTargetProperty into the xver extension for ConceptMap.group.element.target.property.

    Structure: extension(url=...property)
                 extension(url="code", valueCode)
                 extension(url="value", value[x])
    """
    property_type = target_property.type
    property_value = target_property.value

    value_extension = ExtensionSub(url="value")

    if property_type == "code":
        value_extension.set_valueCode(codeSub(value=property_value))
    elif property_type == "string":
        value_extension.set_valueString(stringSub(value=property_value))
    elif property_type == "boolean":
        value_extension.set_valueBoolean(booleanSub(value=bool(property_value)))
    elif property_type == "integer":
        value_extension.set_valueInteger(integerSub(value=int(property_value)))
    elif property_type == "decimal":
        value_extension.set_valueDecimal(decimalSub(value=float(property_value)))
    elif property_type == "dateTime":
        value_extension.set_valueDateTime(dateTimeSub(value=property_value))
    elif property_type == "Coding":
        the_coding = CodingSub()
        if property_value.codesystem:
            the_coding.set_system(uriSub(value=property_value.codesystem))
        if property_value.version:
            the_coding.set_version(stringSub(value=property_value.version))
        if property_value.code:
            the_coding.set_code(codeSub(value=property_value.code))
        if property_value.display:
            the_coding.set_display(stringSub(value=property_value.display))
        if property_value.userSelected:
            the_coding.set_userSelected(
                booleanSub(value=str(property_value.userSelected).strip().lower() == "true")
            )
        value_extension.set_valueCoding(the_coding)
    else:
        sys.exit(
            "Unsupported ConceptMap target property type '"
            + str(property_type)
            + "' for property '"
            + str(target_property.code)
            + "'."
        )

    the_code_extension = ExtensionSub(url="code")
    the_code_extension.set_valueCode(codeSub(value=target_property.code))

    the_property_extension = ExtensionSub(url=CM_XVER_TARGET_PROPERTY_URL)
    the_property_extension.add_extension(the_code_extension)
    the_property_extension.add_extension(value_extension)
    return the_property_extension


def cm_parse_target_property_extension(one_extension):
    """Transform the xver target.property extension into a pcam.CMTargetProperty (None if incomplete)."""
    import decimal

    property_code = None
    property_type = None
    property_value = None

    for one_sub_extension in one_extension.get_extension() or []:
        sub_url = cm_get_extension_url(one_sub_extension)

        if sub_url == "code":
            if tmp := one_sub_extension.get_valueCode():
                property_code = tmp.get_value()

        elif sub_url == "value":
            if tmp := one_sub_extension.get_valueCode():
                property_type, property_value = "code", tmp.get_value()
            elif tmp := one_sub_extension.get_valueString():
                property_type, property_value = "string", tmp.get_value()
            elif tmp := one_sub_extension.get_valueBoolean():
                raw_value = tmp.get_value()
                property_type = "boolean"
                property_value = raw_value if isinstance(raw_value, bool) else str(raw_value).strip().lower() == "true"
            elif tmp := one_sub_extension.get_valueInteger():
                property_type, property_value = "integer", int(tmp.get_value())
            elif tmp := one_sub_extension.get_valueDecimal():
                property_type, property_value = "decimal", decimal.Decimal(str(tmp.get_value()))
            elif tmp := one_sub_extension.get_valueDateTime():
                property_type, property_value = "dateTime", tmp.get_value()
            elif tmp := one_sub_extension.get_valueCoding():
                the_coding = pcam.Coding()
                if tmp_part := tmp.get_system():
                    the_coding.codesystem = tmp_part.get_value()
                if tmp_part := tmp.get_version():
                    the_coding.version = tmp_part.get_value()
                if tmp_part := tmp.get_code():
                    the_coding.code = tmp_part.get_value()
                if tmp_part := tmp.get_display():
                    the_coding.display = tmp_part.get_value()
                if tmp_part := tmp.get_userSelected():
                    the_coding.userSelected = str(tmp_part.get_value()).strip().lower()
                property_type, property_value = "Coding", the_coding

    if property_code is None or property_type is None:
        return None

    the_property = pcam.CMGroup.CMElement.CMTarget.CMTargetProperty()
    the_property.code = property_code
    the_property.type = property_type
    the_property.value = property_value
    return the_property

def parsexml_(infile, parser=None, **kwargs):
    if parser is None:
        # Use the lxml ElementTree compatible parser so that, e.g.,
        #   we ignore comments.
        parser = etree_.ETCompatXMLParser()
    try:
        if isinstance(infile, os.PathLike):
            infile = os.path.join(infile)
    except AttributeError:
        pass
    doc = etree_.parse(infile, parser=parser, **kwargs)
    return doc

def parsexmlstring_(instring, parser=None, **kwargs):
    if parser is None:
        # Use the lxml ElementTree compatible parser so that, e.g.,
        #   we ignore comments.
        try:
            parser = etree_.ETCompatXMLParser()
        except AttributeError:
            # fallback to xml.etree
            parser = etree_.XMLParser()
    element = etree_.fromstring(instring, parser=parser, **kwargs)
    return element

#
# Globals
#

ExternalEncoding = ''
SaveElementTreeNode = True
SaveNodeDict = True

#
# Data representation classes
#

class ConceptMap(supermod.ConceptMap, pcam.PropCsvAndMaster):
    def __init__(self, id=None, meta=None, implicitRules=None, language=None, extension=None, modifierExtension=None, url=None, identifier=None, version=None, name=None, title=None, status=None, experimental=None, date=None, publisher=None, contact=None, description=None, useContext=None, jurisdiction=None, purpose=None, copyright=None, sourceUri=None, sourceCanonical=None, targetUri=None, targetCanonical=None, group=None, **kwargs_):
        super(ConceptMap, self).__init__(id, meta, implicitRules, language, extension, modifierExtension, url, identifier, version, name, title, status, experimental, date, publisher, contact, description, useContext, jurisdiction, purpose, copyright, sourceUri, sourceCanonical, targetUri, targetCanonical, group, **kwargs_)

    @pcam.trim_output
    def get_resource(self):
        """Return resource type.
        """
        return pcam.Resource.ConceptMap.value

    @pcam.trim_output
    def get_id(self):
        return f4csvscm.get_id(super())

    @pcam.trim_output
    def get_profiles(self):
        return f4csvscm.get_profiles(super())

    @pcam.trim_output
    def get_implicitrules(self):
        return f4csvscm.get_implicitrules(super())

    @pcam.trim_output
    def get_language(self):
        return f4csvscm.get_language(super())

    @pcam.trim_output
    def get_text(self):
        return f4csvscm.get_text(super())

    @pcam.trim_output
    def get_contained(self):
        return f4csvscm.get_contained(super())

    @pcam.trim_output
    def get_extension(self):
        return f4csvscm.get_extension(super())

    @pcam.trim_output
    def get_modifierextension(self):
        return f4csvscm.get_modifierextension(super())

    @pcam.trim_output
    def get_url(self):
        return f4csvscm.get_url(super())

    @pcam.trim_output
    def get_identifier(self):
        return f4csvscm.get_identifier(super())

    @pcam.trim_output
    def get_version(self):
        return f4csvscm.get_version(super())

    @pcam.trim_output(collapse=True)
    def get_name(self):
        return f4csvscm.get_name(super())

    @pcam.trim_output(collapse=True)
    def get_title(self):
        return f4csvscm.get_title(super())

    @pcam.trim_output
    def get_status(self):
        return f4csvscm.get_status(super())

    @pcam.trim_output
    def get_experimental(self):
        return f4csvscm.get_experimental(super())

    @pcam.trim_output
    def get_date(self):
        return f4csvscm.get_date(super())

    @pcam.trim_output(collapse=True)
    def get_publisher(self):
        return f4csvscm.get_publisher(super())

    @pcam.trim_output
    def get_contact(self):
        return f4csvscm.get_contact(super())

    @pcam.trim_output
    def get_description(self):
        return f4csvscm.get_description(super())

    @pcam.trim_output
    def get_usecontext(self):
        return f4csvscm.get_usecontext(super())

    @pcam.trim_output
    def get_jurisdiction(self):
        return f4csvscm.get_jurisdiction(super())

    @pcam.trim_output
    def get_purpose(self):
        return f4csvscm.get_purpose(super())

    @pcam.trim_output
    def get_copyright(self):
        return f4csvscm.get_copyright(super())

    def get_resource_extension(self):
        return f4csvscm.get_resource_extension(super(), "ConceptMap")

    @pcam.trim_output
    def get_immutable(self):
        """Return ConceptMap.immutable. Field from ValueSet.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_casesensitive(self):
        """Return ConceptMap.caseSensitive. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_valueset(self):
        """Return ConceptMap.valueSet. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_hierarchymeaning(self):
        """Return ConceptMap.hierarchyMeaning. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_compositional(self):
        """Return ConceptMap.compositional. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_versionneeded(self):
        """Return ConceptMap.versionNeeded. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_content(self):
        """Return ConceptMap.content. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_supplements(self):
        """Return ConceptMap.supplements. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_count(self):
        """Return ConceptMap.count. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_filter(self):
        """Return ConceptMap.filter. Field from CodeSystem.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return []

    @pcam.trim_output
    def get_property(self):
        """Return ConceptMap.property (R5, read from the xver extension) as list of pcam.Property.
        """
        the_property_list = []

        # super() is needed: the overridden get_extension() of this class returns None (not supported)
        if tmp := super().get_extension():
            for one_extension in tmp:
                if cm_get_extension_url(one_extension) == CM_XVER_PROPERTY_URL:
                    if the_property := cm_parse_property_declaration_extension(one_extension):
                        the_property_list.append(the_property)

        return the_property_list

    @pcam.trim_output
    def get_lockeddate(self):
        """Return ConceptMap.lockedDate. Field from ValueSet.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_inactive(self):
        """Return ConceptMap.inactive. Field from ValueSet.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return None

    @pcam.trim_output
    def get_concept(self):
        """Return ConceptMap.concept. Field from CodeSystem/ValueSet.

        Required because some exporto() (e.g. in prop_csv_and_master.py) do not check if resource is a CodeSystem or ValueSet.
        """
        return []
    
    @pcam.trim_output
    def get_sourcecanonical(self):
        """Return ConceptMap.sourceCanonical.
        """
        if tmp := super().get_sourceCanonical():
            return tmp.get_value()
        return None

    @pcam.trim_output
    def get_targetcanonical(self):
        """Return ConceptMap.targetCanonical.
        """
        if tmp := super().get_targetCanonical():
            return tmp.get_value()
        return None

    @pcam.trim_output
    @pcam.normalize_groups_output
    def get_group(self):
        """Return ConceptMap.group as list of pcam.CMGroup.
        """
        the_group_list = []

        if tmp := super().get_group():
            group_list = tmp
            for one_group in group_list:
                the_group = pcam.CMGroup()

                if tmp := one_group.get_source():
                    the_group.source = tmp.get_value()

                if tmp := one_group.get_target():
                    the_group.target = tmp.get_value()

                if tmp := one_group.get_unmapped():
                    the_unmapped = pcam.CMGroup.CMUnmapped()

                    if tmp_mode := tmp.get_mode():
                        the_unmapped.mode = tmp_mode.get_value()

                    if tmp_code := tmp.get_code():
                        the_unmapped.code = tmp_code.get_value()

                    if tmp_display := tmp.get_display():
                        the_unmapped.display = tmp_display.get_value()

                    if tmp_url := tmp.get_url():
                        the_unmapped.url = tmp_url.get_value()

                    # R4 has no unmapped.relationship; it is carried by an xver modifierExtension
                    if tmp_modifier_extensions := tmp.get_modifierExtension():
                        for one_modifier_extension in tmp_modifier_extensions:
                            if cm_get_extension_url(one_modifier_extension) == CM_XVER_UNMAPPED_RELATIONSHIP_URL:
                                if tmp_relationship := one_modifier_extension.get_valueCode():
                                    the_unmapped.relationship = tmp_relationship.get_value()

                    the_group.unmapped = the_unmapped

                if tmp := one_group.get_element():
                    element_list = tmp
                    for one_element in element_list:
                        the_element = pcam.CMGroup.CMElement()

                        if tmp := one_element.get_code():
                            the_element.code = tmp.get_value()

                        if tmp := one_element.get_display():
                            the_element.display = tmp.get_value()

                        if tmp := one_element.get_target():
                            target_list = tmp
                            for one_target in target_list:
                                the_target = pcam.CMGroup.CMElement.CMTarget()

                                if tmp := one_target.get_code():
                                    the_target.code = tmp.get_value()

                                if tmp := one_target.get_display():
                                    the_target.display = tmp.get_value()

                                if tmp := one_target.get_equivalence():
                                    the_target.equivalence = tmp.get_value()

                                if tmp := one_target.get_comment():
                                    the_target.comment = tmp.get_value()

                                if tmp := one_target.get_extension():
                                    for one_extension in tmp:
                                        if cm_get_extension_url(one_extension) == CM_XVER_TARGET_PROPERTY_URL:
                                            if the_property := cm_parse_target_property_extension(one_extension):
                                                the_target.property.append(the_property)

                                if tmp := one_target.get_dependsOn():
                                    depends_on_list = tmp
                                    for one_depends_on in depends_on_list:
                                        the_depends_on = pcam.CMGroup.CMElement.CMTarget.CMTargetDependsOn()

                                        if tmp := one_depends_on.get_property():
                                            the_depends_on.property = tmp.get_value()

                                        if tmp := one_depends_on.get_system():
                                            the_depends_on.system = tmp.get_value()

                                        if tmp := one_depends_on.get_value():
                                            the_depends_on.value = tmp.get_value()

                                        if tmp := one_depends_on.get_display():
                                            the_depends_on.display = tmp.get_value()

                                        the_target.dependsOn.append(the_depends_on)

                                the_element.target.append(the_target)

                        the_group.element.append(the_element)

                the_group_list.append(the_group)

        return the_group_list

    # used by prof.py to complete the metadata, if a profile is active
    def prof_add_profile(self, canonical):
        f4csvscm.prof_add_profile(self, globals(), canonical)

    def prof_set_description(self, description):
        f4csvscm.prof_set_description(self, globals(), description)

    def prof_set_experimental(self, experimental):
        f4csvscm.prof_set_experimental(self, globals(), experimental)

    def prof_set_publisher(self, publisher):
        f4csvscm.prof_set_publisher(self, globals(), publisher)

    def prof_add_default_contact(self):
        f4csvscm.prof_add_default_contact(self, globals())

    def exporto(self, outfile, json=False):
        """Write information to a FHIR ConceptMap.

        self -- Object holding the information that should be written to the FHIR ConceptMap.

        outfile -- File the information will be written to.
        """
        conceptmap = ConceptMap()

        # export general metadata
        f4csvscm.exporto(self, globals(), conceptmap)

        if tmp := self.get_sourcecanonical():
            conceptmap.set_sourceCanonical(canonicalSub(value=tmp))

        if tmp := self.get_targetcanonical():
            conceptmap.set_targetCanonical(canonicalSub(value=tmp))

        # declare every used property (R5 ConceptMap.property) on the root by the xver extension:
        # first the declared ones (meta), then the ones only used in targets, in order of first occurrence
        cm_groups = self.get_group()

        property_declarations = {}
        for one_declared_property in self.get_property() or []:
            property_declarations[one_declared_property.code] = (
                one_declared_property.type.value,
                one_declared_property.uri,
                one_declared_property.description,
            )

        for one_group in cm_groups or []:
            for one_element in one_group.element:
                for one_target in one_element.target:
                    for one_used_property in one_target.property:
                        if one_used_property.code not in property_declarations:
                            property_declarations[one_used_property.code] = (one_used_property.type, None, None)
                        elif property_declarations[one_used_property.code][0] != one_used_property.type:
                            sys.exit(
                                "ConceptMap property '"
                                + str(one_used_property.code)
                                + "' is declared with type '"
                                + str(property_declarations[one_used_property.code][0])
                                + "' but used with type '"
                                + str(one_used_property.type)
                                + "'."
                            )

        for declared_code, (declared_type, declared_uri, declared_description) in property_declarations.items():
            conceptmap.add_extension(
                cm_build_property_declaration_extension(declared_code, declared_type, declared_uri, declared_description)
            )

        if tmp := cm_groups:
            group_list = tmp
            for one_group in group_list:
                the_group = ConceptMap_GroupSub()

                if tmp := one_group.source:
                    the_group.set_source(uriSub(value=tmp))

                if tmp := one_group.target:
                    the_group.set_target(uriSub(value=tmp))

                if tmp := one_group.unmapped:
                    if tmp.mode or tmp.code or tmp.display or tmp.url or tmp.relationship:
                        the_unmapped = ConceptMap_UnmappedSub()

                        if tmp.mode:
                            the_unmapped.set_mode(
                                ConceptMapGroupUnmappedModeSub(value=tmp.mode)
                            )

                        if tmp.code:
                            the_unmapped.set_code(codeSub(value=tmp.code))

                        if tmp.display:
                            the_unmapped.set_display(stringSub(value=tmp.display))

                        if tmp.url:
                            the_unmapped.set_url(canonicalSub(value=tmp.url))

                        # R4 has no unmapped.relationship: write it as xver modifierExtension.
                        # Only R4 ConceptMapEquivalence codes are accepted.
                        if tmp.relationship:
                            if tmp.relationship not in pcam.CMGroup.CMElement.CMTarget.equivalence_values:
                                sys.exit(
                                    "Invalid ConceptMap unmapped.relationship '"
                                    + tmp.relationship
                                    + "'. Expected one of: "
                                    + ", ".join(pcam.CMGroup.CMElement.CMTarget.equivalence_values)
                                    + "."
                                )
                            the_relationship_extension = ExtensionSub(url=CM_XVER_UNMAPPED_RELATIONSHIP_URL)
                            the_relationship_extension.set_valueCode(codeSub(value=tmp.relationship))
                            the_unmapped.add_modifierExtension(the_relationship_extension)

                        the_group.set_unmapped(the_unmapped)

                if tmp := one_group.element:
                    element_list = tmp
                    for one_element in element_list:
                        the_element = ConceptMap_ElementSub()

                        if tmp := one_element.code:
                            the_element.set_code(codeSub(value=tmp))

                        if tmp := one_element.display:
                            the_element.set_display(stringSub(value=tmp))

                        if tmp := one_element.target:
                            target_list = tmp
                            for one_target in target_list:
                                the_target = ConceptMap_TargetSub()

                                if tmp := one_target.code:
                                    the_target.set_code(codeSub(value=tmp))

                                if tmp := one_target.display:
                                    the_target.set_display(stringSub(value=tmp))

                                if tmp := one_target.equivalence:
                                    the_target.set_equivalence(
                                        ConceptMapEquivalenceSub(value=tmp)
                                    )

                                if tmp := one_target.comment:
                                    the_target.set_comment(stringSub(value=tmp))

                                # R5-only target.property is carried by an xver extension
                                if tmp := one_target.property:
                                    for one_property in tmp:
                                        the_target.add_extension(
                                            cm_build_target_property_extension(one_property)
                                        )

                                if tmp := one_target.dependsOn:
                                    depends_on_list = tmp
                                    for one_depends_on in depends_on_list:
                                        the_depends_on = ConceptMap_DependsOnSub()

                                        if tmp := one_depends_on.property:
                                            the_depends_on.set_property(
                                                uriSub(value=tmp)
                                            )

                                        if tmp := one_depends_on.system:
                                            the_depends_on.set_system(
                                                canonicalSub(value=tmp)
                                            )

                                        if tmp := one_depends_on.value:
                                            the_depends_on.set_value(
                                                stringSub(value=tmp)
                                            )

                                        if tmp := one_depends_on.display:
                                            the_depends_on.set_display(
                                                stringSub(value=tmp)
                                            )

                                        the_target.add_dependsOn(the_depends_on)

                                the_element.add_target(the_target)

                        the_group.add_element(the_element)

                conceptmap.add_group(the_group)

        # export profiles this late because it may depend on the actual application of an extension if a profile may be added or not
        f4csvscm.exporto_profiles(self, globals(), conceptmap)

        # export the FHIR ConceptMap resource to the outfile
        if json:
            import json
            json.dump(conceptmap.exportJson(), outfile, indent=2)
        else:
            conceptmap.export(outfile=outfile, level=0, namespacedef_='xmlns=\"http://hl7.org/fhir\"')

supermod.ConceptMap.subclass = ConceptMap
# end class ConceptMap


class ElementSub(supermod.Element):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, extensiontype_=None, **kwargs_):
        super(ElementSub, self).__init__(id, extension, extensiontype_,  **kwargs_)
supermod.Element.subclass = ElementSub
# end class ElementSub


class MetaSub(supermod.Meta):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, versionId: 'id' = None, lastUpdated: 'instant' = None, source: 'uri' = None, profile: List_['canonical'] = None, security: List_['Coding'] = None, tag: List_['Coding'] = None, **kwargs_):
        super(MetaSub, self).__init__(id, extension, versionId, lastUpdated, source, profile, security, tag,  **kwargs_)
supermod.Meta.subclass = MetaSub
# end class MetaSub


class AddressSub(supermod.Address):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, use: 'AddressUse' = None, type_: 'AddressType' = None, text: 'string' = None, line: List_['string'] = None, city: 'string' = None, district: 'string' = None, state: 'string' = None, postalCode: 'string' = None, country: 'string' = None, period: 'Period' = None, **kwargs_):
        super(AddressSub, self).__init__(id, extension, use, type_, text, line, city, district, state, postalCode, country, period,  **kwargs_)
supermod.Address.subclass = AddressSub
# end class AddressSub


class AddressUseSub(supermod.AddressUse):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'AddressUse_list' = None, **kwargs_):
        super(AddressUseSub, self).__init__(id, extension, value,  **kwargs_)
supermod.AddressUse.subclass = AddressUseSub
# end class AddressUseSub


class AddressTypeSub(supermod.AddressType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'AddressType_list' = None, **kwargs_):
        super(AddressTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.AddressType.subclass = AddressTypeSub
# end class AddressTypeSub


class ContributorSub(supermod.Contributor):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, type_: 'ContributorType' = None, name: 'string' = None, contact: List_['ContactDetail'] = None, **kwargs_):
        super(ContributorSub, self).__init__(id, extension, type_, name, contact,  **kwargs_)
supermod.Contributor.subclass = ContributorSub
# end class ContributorSub


class ContributorTypeSub(supermod.ContributorType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ContributorType_list' = None, **kwargs_):
        super(ContributorTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ContributorType.subclass = ContributorTypeSub
# end class ContributorTypeSub


class AttachmentSub(supermod.Attachment):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, contentType: 'code' = None, language: 'code' = None, data: 'base64Binary' = None, url: 'url' = None, size: 'unsignedInt' = None, hash: 'base64Binary' = None, title: 'string' = None, creation: 'dateTime' = None, **kwargs_):
        super(AttachmentSub, self).__init__(id, extension, contentType, language, data, url, size, hash, title, creation,  **kwargs_)
supermod.Attachment.subclass = AttachmentSub
# end class AttachmentSub


class DataRequirementSub(supermod.DataRequirement):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, type_: 'code' = None, profile: List_['canonical'] = None, subjectCodeableConcept: 'CodeableConcept' = None, subjectReference: 'Reference' = None, mustSupport: List_['string'] = None, codeFilter: List_['DataRequirement.CodeFilter'] = None, dateFilter: List_['DataRequirement.DateFilter'] = None, limit: 'positiveInt' = None, sort: List_['DataRequirement.Sort'] = None, **kwargs_):
        super(DataRequirementSub, self).__init__(id, extension, type_, profile, subjectCodeableConcept, subjectReference, mustSupport, codeFilter, dateFilter, limit, sort,  **kwargs_)
supermod.DataRequirement.subclass = DataRequirementSub
# end class DataRequirementSub


class DataRequirement_CodeFilterSub(supermod.DataRequirement_CodeFilter):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, path: 'string' = None, searchParam: 'string' = None, valueSet: 'canonical' = None, code: List_['Coding'] = None, **kwargs_):
        super(DataRequirement_CodeFilterSub, self).__init__(id, extension, path, searchParam, valueSet, code,  **kwargs_)
supermod.DataRequirement_CodeFilter.subclass = DataRequirement_CodeFilterSub
# end class DataRequirement_CodeFilterSub


class DataRequirement_DateFilterSub(supermod.DataRequirement_DateFilter):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, path: 'string' = None, searchParam: 'string' = None, valueDateTime: 'dateTime' = None, valuePeriod: 'Period' = None, valueDuration: 'Duration' = None, **kwargs_):
        super(DataRequirement_DateFilterSub, self).__init__(id, extension, path, searchParam, valueDateTime, valuePeriod, valueDuration,  **kwargs_)
supermod.DataRequirement_DateFilter.subclass = DataRequirement_DateFilterSub
# end class DataRequirement_DateFilterSub


class DataRequirement_SortSub(supermod.DataRequirement_Sort):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, path: 'string' = None, direction: 'SortDirection' = None, **kwargs_):
        super(DataRequirement_SortSub, self).__init__(id, extension, path, direction,  **kwargs_)
supermod.DataRequirement_Sort.subclass = DataRequirement_SortSub
# end class DataRequirement_SortSub


class SortDirectionSub(supermod.SortDirection):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'SortDirection_list' = None, **kwargs_):
        super(SortDirectionSub, self).__init__(id, extension, value,  **kwargs_)
supermod.SortDirection.subclass = SortDirectionSub
# end class SortDirectionSub


class MoneySub(supermod.Money):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, currency: 'code' = None, **kwargs_):
        super(MoneySub, self).__init__(id, extension, value, currency,  **kwargs_)
supermod.Money.subclass = MoneySub
# end class MoneySub


class HumanNameSub(supermod.HumanName):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, use: 'NameUse' = None, text: 'string' = None, family: 'string' = None, given: List_['string'] = None, prefix: List_['string'] = None, suffix: List_['string'] = None, period: 'Period' = None, **kwargs_):
        super(HumanNameSub, self).__init__(id, extension, use, text, family, given, prefix, suffix, period,  **kwargs_)
supermod.HumanName.subclass = HumanNameSub
# end class HumanNameSub


class NameUseSub(supermod.NameUse):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'NameUse_list' = None, **kwargs_):
        super(NameUseSub, self).__init__(id, extension, value,  **kwargs_)
supermod.NameUse.subclass = NameUseSub
# end class NameUseSub


class ContactPointSub(supermod.ContactPoint):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, system: 'ContactPointSystem' = None, value: 'string' = None, use: 'ContactPointUse' = None, rank: 'positiveInt' = None, period: 'Period' = None, **kwargs_):
        super(ContactPointSub, self).__init__(id, extension, system, value, use, rank, period,  **kwargs_)
supermod.ContactPoint.subclass = ContactPointSub
# end class ContactPointSub


class ContactPointSystemSub(supermod.ContactPointSystem):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ContactPointSystem_list' = None, **kwargs_):
        super(ContactPointSystemSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ContactPointSystem.subclass = ContactPointSystemSub
# end class ContactPointSystemSub


class ContactPointUseSub(supermod.ContactPointUse):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ContactPointUse_list' = None, **kwargs_):
        super(ContactPointUseSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ContactPointUse.subclass = ContactPointUseSub
# end class ContactPointUseSub


class IdentifierSub(supermod.Identifier):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, use: 'IdentifierUse' = None, type_: 'CodeableConcept' = None, system: 'uri' = None, value: 'string' = None, period: 'Period' = None, assigner: 'Reference' = None, **kwargs_):
        super(IdentifierSub, self).__init__(id, extension, use, type_, system, value, period, assigner,  **kwargs_)
supermod.Identifier.subclass = IdentifierSub
# end class IdentifierSub


class IdentifierUseSub(supermod.IdentifierUse):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'IdentifierUse_list' = None, **kwargs_):
        super(IdentifierUseSub, self).__init__(id, extension, value,  **kwargs_)
supermod.IdentifierUse.subclass = IdentifierUseSub
# end class IdentifierUseSub


class CodingSub(supermod.Coding):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, system: 'uri' = None, version: 'string' = None, code: 'code' = None, display: 'string' = None, userSelected: 'boolean' = None, **kwargs_):
        super(CodingSub, self).__init__(id, extension, system, version, code, display, userSelected,  **kwargs_)
supermod.Coding.subclass = CodingSub
# end class CodingSub


class SampledDataSub(supermod.SampledData):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, origin: 'Quantity' = None, period: 'decimal' = None, factor: 'decimal' = None, lowerLimit: 'decimal' = None, upperLimit: 'decimal' = None, dimensions: 'positiveInt' = None, data: 'SampledDataDataType' = None, **kwargs_):
        super(SampledDataSub, self).__init__(id, extension, origin, period, factor, lowerLimit, upperLimit, dimensions, data,  **kwargs_)
supermod.SampledData.subclass = SampledDataSub
# end class SampledDataSub


class SampledDataDataTypeSub(supermod.SampledDataDataType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'SampledDataDataType_primitive' = None, **kwargs_):
        super(SampledDataDataTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.SampledDataDataType.subclass = SampledDataDataTypeSub
# end class SampledDataDataTypeSub


class RatioSub(supermod.Ratio):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, numerator: 'Quantity' = None, denominator: 'Quantity' = None, **kwargs_):
        super(RatioSub, self).__init__(id, extension, numerator, denominator,  **kwargs_)
supermod.Ratio.subclass = RatioSub
# end class RatioSub


class ReferenceSub(supermod.Reference):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, reference: 'string' = None, type_: 'uri' = None, identifier: 'Identifier' = None, display: 'string' = None, **kwargs_):
        super(ReferenceSub, self).__init__(id, extension, reference, type_, identifier, display,  **kwargs_)
supermod.Reference.subclass = ReferenceSub
# end class ReferenceSub


class TriggerDefinitionSub(supermod.TriggerDefinition):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, type_: 'TriggerType' = None, name: 'string' = None, timingTiming: 'Timing' = None, timingReference: 'Reference' = None, timingDate: 'date' = None, timingDateTime: 'dateTime' = None, data: List_['DataRequirement'] = None, condition: 'Expression' = None, **kwargs_):
        super(TriggerDefinitionSub, self).__init__(id, extension, type_, name, timingTiming, timingReference, timingDate, timingDateTime, data, condition,  **kwargs_)
supermod.TriggerDefinition.subclass = TriggerDefinitionSub
# end class TriggerDefinitionSub


class TriggerTypeSub(supermod.TriggerType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'TriggerType_list' = None, **kwargs_):
        super(TriggerTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.TriggerType.subclass = TriggerTypeSub
# end class TriggerTypeSub


class QuantitySub(supermod.Quantity):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, comparator: 'QuantityComparator' = None, unit: 'string' = None, system: 'uri' = None, code: 'code' = None, extensiontype_=None, **kwargs_):
        super(QuantitySub, self).__init__(id, extension, value, comparator, unit, system, code, extensiontype_,  **kwargs_)
supermod.Quantity.subclass = QuantitySub
# end class QuantitySub


class QuantityComparatorSub(supermod.QuantityComparator):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'QuantityComparator_list' = None, **kwargs_):
        super(QuantityComparatorSub, self).__init__(id, extension, value,  **kwargs_)
supermod.QuantityComparator.subclass = QuantityComparatorSub
# end class QuantityComparatorSub


class PeriodSub(supermod.Period):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, start: 'dateTime' = None, end: 'dateTime' = None, **kwargs_):
        super(PeriodSub, self).__init__(id, extension, start, end,  **kwargs_)
supermod.Period.subclass = PeriodSub
# end class PeriodSub


class DurationSub(supermod.Duration):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, comparator: 'QuantityComparator' = None, unit: 'string' = None, system: 'uri' = None, code: 'code' = None, **kwargs_):
        super(DurationSub, self).__init__(id, extension, value, comparator, unit, system, code,  **kwargs_)
supermod.Duration.subclass = DurationSub
# end class DurationSub


class RangeSub(supermod.Range):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, low: 'Quantity' = None, high: 'Quantity' = None, **kwargs_):
        super(RangeSub, self).__init__(id, extension, low, high,  **kwargs_)
supermod.Range.subclass = RangeSub
# end class RangeSub


class RelatedArtifactSub(supermod.RelatedArtifact):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, type_: 'RelatedArtifactType' = None, label: 'string' = None, display: 'string' = None, citation: 'markdown' = None, url: 'url' = None, document: 'Attachment' = None, resource: 'canonical' = None, **kwargs_):
        super(RelatedArtifactSub, self).__init__(id, extension, type_, label, display, citation, url, document, resource,  **kwargs_)
supermod.RelatedArtifact.subclass = RelatedArtifactSub
# end class RelatedArtifactSub


class RelatedArtifactTypeSub(supermod.RelatedArtifactType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'RelatedArtifactType_list' = None, **kwargs_):
        super(RelatedArtifactTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.RelatedArtifactType.subclass = RelatedArtifactTypeSub
# end class RelatedArtifactTypeSub


class AnnotationSub(supermod.Annotation):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, authorReference: 'Reference' = None, authorString: 'string' = None, time: 'dateTime' = None, text: 'markdown' = None, **kwargs_):
        super(AnnotationSub, self).__init__(id, extension, authorReference, authorString, time, text,  **kwargs_)
supermod.Annotation.subclass = AnnotationSub
# end class AnnotationSub


class ContactDetailSub(supermod.ContactDetail):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, name: 'string' = None, telecom: List_['ContactPoint'] = None, **kwargs_):
        super(ContactDetailSub, self).__init__(id, extension, name, telecom,  **kwargs_)
supermod.ContactDetail.subclass = ContactDetailSub
# end class ContactDetailSub


class UsageContextSub(supermod.UsageContext):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, code: 'Coding' = None, valueCodeableConcept: 'CodeableConcept' = None, valueQuantity: 'Quantity' = None, valueRange: 'Range' = None, valueReference: 'Reference' = None, **kwargs_):
        super(UsageContextSub, self).__init__(id, extension, code, valueCodeableConcept, valueQuantity, valueRange, valueReference,  **kwargs_)
supermod.UsageContext.subclass = UsageContextSub
# end class UsageContextSub


class ExpressionSub(supermod.Expression):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, description: 'string' = None, name: 'id' = None, language: 'ExpressionLanguage' = None, expression: 'string' = None, reference: 'uri' = None, **kwargs_):
        super(ExpressionSub, self).__init__(id, extension, description, name, language, expression, reference,  **kwargs_)
supermod.Expression.subclass = ExpressionSub
# end class ExpressionSub


class ExpressionLanguageSub(supermod.ExpressionLanguage):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ExpressionLanguage_list' = None, **kwargs_):
        super(ExpressionLanguageSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ExpressionLanguage.subclass = ExpressionLanguageSub
# end class ExpressionLanguageSub


class SignatureSub(supermod.Signature):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, type_: List_['Coding'] = None, when: 'instant' = None, who: 'Reference' = None, onBehalfOf: 'Reference' = None, targetFormat: 'code' = None, sigFormat: 'code' = None, data: 'base64Binary' = None, **kwargs_):
        super(SignatureSub, self).__init__(id, extension, type_, when, who, onBehalfOf, targetFormat, sigFormat, data,  **kwargs_)
supermod.Signature.subclass = SignatureSub
# end class SignatureSub


class UnitsOfTimeSub(supermod.UnitsOfTime):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'UnitsOfTime_list' = None, **kwargs_):
        super(UnitsOfTimeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.UnitsOfTime.subclass = UnitsOfTimeSub
# end class UnitsOfTimeSub


class EventTimingSub(supermod.EventTiming):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'EventTiming_list' = None, **kwargs_):
        super(EventTimingSub, self).__init__(id, extension, value,  **kwargs_)
supermod.EventTiming.subclass = EventTimingSub
# end class EventTimingSub


class CodeableConceptSub(supermod.CodeableConcept):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, coding: List_['Coding'] = None, text: 'string' = None, **kwargs_):
        super(CodeableConceptSub, self).__init__(id, extension, coding, text,  **kwargs_)
supermod.CodeableConcept.subclass = CodeableConceptSub
# end class CodeableConceptSub


class ParameterDefinitionSub(supermod.ParameterDefinition):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, name: 'code' = None, use: 'code' = None, min: 'integer' = None, max: 'string' = None, documentation: 'string' = None, type_: 'code' = None, profile: 'canonical' = None, **kwargs_):
        super(ParameterDefinitionSub, self).__init__(id, extension, name, use, min, max, documentation, type_, profile,  **kwargs_)
supermod.ParameterDefinition.subclass = ParameterDefinitionSub
# end class ParameterDefinitionSub


class PropertyRepresentationSub(supermod.PropertyRepresentation):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'PropertyRepresentation_list' = None, **kwargs_):
        super(PropertyRepresentationSub, self).__init__(id, extension, value,  **kwargs_)
supermod.PropertyRepresentation.subclass = PropertyRepresentationSub
# end class PropertyRepresentationSub


class ConstraintSeveritySub(supermod.ConstraintSeverity):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ConstraintSeverity_list' = None, **kwargs_):
        super(ConstraintSeveritySub, self).__init__(id, extension, value,  **kwargs_)
supermod.ConstraintSeverity.subclass = ConstraintSeveritySub
# end class ConstraintSeveritySub


class AggregationModeSub(supermod.AggregationMode):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'AggregationMode_list' = None, **kwargs_):
        super(AggregationModeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.AggregationMode.subclass = AggregationModeSub
# end class AggregationModeSub


class ReferenceVersionRulesSub(supermod.ReferenceVersionRules):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ReferenceVersionRules_list' = None, **kwargs_):
        super(ReferenceVersionRulesSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ReferenceVersionRules.subclass = ReferenceVersionRulesSub
# end class ReferenceVersionRulesSub


class SlicingRulesSub(supermod.SlicingRules):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'SlicingRules_list' = None, **kwargs_):
        super(SlicingRulesSub, self).__init__(id, extension, value,  **kwargs_)
supermod.SlicingRules.subclass = SlicingRulesSub
# end class SlicingRulesSub


class BindingStrengthSub(supermod.BindingStrength):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'BindingStrength_list' = None, **kwargs_):
        super(BindingStrengthSub, self).__init__(id, extension, value,  **kwargs_)
supermod.BindingStrength.subclass = BindingStrengthSub
# end class BindingStrengthSub


class DiscriminatorTypeSub(supermod.DiscriminatorType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'DiscriminatorType_list' = None, **kwargs_):
        super(DiscriminatorTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.DiscriminatorType.subclass = DiscriminatorTypeSub
# end class DiscriminatorTypeSub


class ResourceSub(supermod.Resource):
    def __init__(self, id: 'id' = None, meta: 'Meta' = None, implicitRules: 'uri' = None, language: 'code' = None, extensiontype_=None, **kwargs_):
        super(ResourceSub, self).__init__(id, meta, implicitRules, language, extensiontype_,  **kwargs_)
supermod.Resource.subclass = ResourceSub
# end class ResourceSub


class PublicationStatusSub(supermod.PublicationStatus):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'PublicationStatus_list' = None, **kwargs_):
        super(PublicationStatusSub, self).__init__(id, extension, value,  **kwargs_)
supermod.PublicationStatus.subclass = PublicationStatusSub
# end class PublicationStatusSub


class SearchParamTypeSub(supermod.SearchParamType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'SearchParamType_list' = None, **kwargs_):
        super(SearchParamTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.SearchParamType.subclass = SearchParamTypeSub
# end class SearchParamTypeSub


class AdministrativeGenderSub(supermod.AdministrativeGender):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'AdministrativeGender_list' = None, **kwargs_):
        super(AdministrativeGenderSub, self).__init__(id, extension, value,  **kwargs_)
supermod.AdministrativeGender.subclass = AdministrativeGenderSub
# end class AdministrativeGenderSub


class FHIRVersionSub(supermod.FHIRVersion):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'FHIRVersion_list' = None, **kwargs_):
        super(FHIRVersionSub, self).__init__(id, extension, value,  **kwargs_)
supermod.FHIRVersion.subclass = FHIRVersionSub
# end class FHIRVersionSub


class NoteTypeSub(supermod.NoteType):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'NoteType_list' = None, **kwargs_):
        super(NoteTypeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.NoteType.subclass = NoteTypeSub
# end class NoteTypeSub


class RemittanceOutcomeSub(supermod.RemittanceOutcome):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'RemittanceOutcome_list' = None, **kwargs_):
        super(RemittanceOutcomeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.RemittanceOutcome.subclass = RemittanceOutcomeSub
# end class RemittanceOutcomeSub


class ConceptMapEquivalenceSub(supermod.ConceptMapEquivalence):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ConceptMapEquivalence_list' = None, **kwargs_):
        super(ConceptMapEquivalenceSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ConceptMapEquivalence.subclass = ConceptMapEquivalenceSub
# end class ConceptMapEquivalenceSub


class DocumentReferenceStatusSub(supermod.DocumentReferenceStatus):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'DocumentReferenceStatus_list' = None, **kwargs_):
        super(DocumentReferenceStatusSub, self).__init__(id, extension, value,  **kwargs_)
supermod.DocumentReferenceStatus.subclass = DocumentReferenceStatusSub
# end class DocumentReferenceStatusSub


class DomainResourceSub(supermod.DomainResource):
    def __init__(self, id: 'id' = None, meta: 'Meta' = None, implicitRules: 'uri' = None, language: 'code' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, extensiontype_=None, **kwargs_):
        super(DomainResourceSub, self).__init__(id, meta, implicitRules, language, extension, modifierExtension, extensiontype_,  **kwargs_)
supermod.DomainResource.subclass = DomainResourceSub
# end class DomainResourceSub


class AgeSub(supermod.Age):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, comparator: 'QuantityComparator' = None, unit: 'string' = None, system: 'uri' = None, code: 'code' = None, **kwargs_):
        super(AgeSub, self).__init__(id, extension, value, comparator, unit, system, code,  **kwargs_)
supermod.Age.subclass = AgeSub
# end class AgeSub


class DistanceSub(supermod.Distance):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, comparator: 'QuantityComparator' = None, unit: 'string' = None, system: 'uri' = None, code: 'code' = None, **kwargs_):
        super(DistanceSub, self).__init__(id, extension, value, comparator, unit, system, code,  **kwargs_)
supermod.Distance.subclass = DistanceSub
# end class DistanceSub


class CountSub(supermod.Count):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal' = None, comparator: 'QuantityComparator' = None, unit: 'string' = None, system: 'uri' = None, code: 'code' = None, **kwargs_):
        super(CountSub, self).__init__(id, extension, value, comparator, unit, system, code,  **kwargs_)
supermod.Count.subclass = CountSub
# end class CountSub


class BackboneElementSub(supermod.BackboneElement):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, extensiontype_=None, **kwargs_):
        super(BackboneElementSub, self).__init__(id, extension, modifierExtension, extensiontype_,  **kwargs_)
supermod.BackboneElement.subclass = BackboneElementSub
# end class BackboneElementSub


class ExtensionSub(supermod.Extension):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, url: 'uri_primitive' = None, valueBase64Binary: 'base64Binary' = None, valueBoolean: 'boolean' = None, valueCanonical: 'canonical' = None, valueCode: 'code' = None, valueDate: 'date' = None, valueDateTime: 'dateTime' = None, valueDecimal: 'decimal' = None, valueId: 'id' = None, valueInstant: 'instant' = None, valueInteger: 'integer' = None, valueMarkdown: 'markdown' = None, valueOid: 'oid' = None, valuePositiveInt: 'positiveInt' = None, valueString: 'string' = None, valueTime: 'time' = None, valueUnsignedInt: 'unsignedInt' = None, valueUri: 'uri' = None, valueUrl: 'url' = None, valueUuid: 'uuid' = None, valueAddress: 'Address' = None, valueAge: 'Age' = None, valueAnnotation: 'Annotation' = None, valueAttachment: 'Attachment' = None, valueCodeableConcept: 'CodeableConcept' = None, valueCoding: 'Coding' = None, valueContactPoint: 'ContactPoint' = None, valueCount: 'Count' = None, valueDistance: 'Distance' = None, valueDuration: 'Duration' = None, valueHumanName: 'HumanName' = None, valueIdentifier: 'Identifier' = None, valueMoney: 'Money' = None, valuePeriod: 'Period' = None, valueQuantity: 'Quantity' = None, valueRange: 'Range' = None, valueRatio: 'Ratio' = None, valueReference: 'Reference' = None, valueSampledData: 'SampledData' = None, valueSignature: 'Signature' = None, valueTiming: 'Timing' = None, valueContactDetail: 'ContactDetail' = None, valueContributor: 'Contributor' = None, valueDataRequirement: 'DataRequirement' = None, valueExpression: 'Expression' = None, valueParameterDefinition: 'ParameterDefinition' = None, valueRelatedArtifact: 'RelatedArtifact' = None, valueTriggerDefinition: 'TriggerDefinition' = None, valueUsageContext: 'UsageContext' = None, valueDosage: 'Dosage' = None, valueMeta: 'Meta' = None, **kwargs_):
        super(ExtensionSub, self).__init__(id, extension, url, valueBase64Binary, valueBoolean, valueCanonical, valueCode, valueDate, valueDateTime, valueDecimal, valueId, valueInstant, valueInteger, valueMarkdown, valueOid, valuePositiveInt, valueString, valueTime, valueUnsignedInt, valueUri, valueUrl, valueUuid, valueAddress, valueAge, valueAnnotation, valueAttachment, valueCodeableConcept, valueCoding, valueContactPoint, valueCount, valueDistance, valueDuration, valueHumanName, valueIdentifier, valueMoney, valuePeriod, valueQuantity, valueRange, valueRatio, valueReference, valueSampledData, valueSignature, valueTiming, valueContactDetail, valueContributor, valueDataRequirement, valueExpression, valueParameterDefinition, valueRelatedArtifact, valueTriggerDefinition, valueUsageContext, valueDosage, valueMeta,  **kwargs_)
supermod.Extension.subclass = ExtensionSub
# end class ExtensionSub


class decimalSub(supermod.decimal):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'decimal_primitive' = None, valueOf_=None, **kwargs_):
        super(decimalSub, self).__init__(id, extension, value,  **kwargs_)
supermod.decimal.subclass = decimalSub
# end class decimalSub


class positiveIntSub(supermod.positiveInt):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'positiveInt_primitive' = None, **kwargs_):
        super(positiveIntSub, self).__init__(id, extension, value,  **kwargs_)
supermod.positiveInt.subclass = positiveIntSub
# end class positiveIntSub


class idSub(supermod.id):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'id_primitive' = None, **kwargs_):
        super(idSub, self).__init__(id, extension, value,  **kwargs_)
supermod.id.subclass = idSub
# end class idSub


class timeSub(supermod.time):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'time_primitive' = None, valueOf_=None, **kwargs_):
        super(timeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.time.subclass = timeSub
# end class timeSub


class markdownSub(supermod.markdown):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'markdown_primitive' = None, **kwargs_):
        super(markdownSub, self).__init__(id, extension, value,  **kwargs_)
supermod.markdown.subclass = markdownSub
# end class markdownSub


class unsignedIntSub(supermod.unsignedInt):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'unsignedInt_primitive' = None, valueOf_=None, **kwargs_):
        super(unsignedIntSub, self).__init__(id, extension, value,  **kwargs_)
supermod.unsignedInt.subclass = unsignedIntSub
# end class unsignedIntSub


class base64BinarySub(supermod.base64Binary):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'base64Binary_primitive' = None, valueOf_=None, **kwargs_):
        super(base64BinarySub, self).__init__(id, extension, value,  **kwargs_)
supermod.base64Binary.subclass = base64BinarySub
# end class base64BinarySub


class booleanSub(supermod.boolean):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'boolean_primitive' = None, valueOf_=None, **kwargs_):
        super(booleanSub, self).__init__(id, extension, value,  **kwargs_)
supermod.boolean.subclass = booleanSub
# end class booleanSub


class instantSub(supermod.instant):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'instant_primitive' = None, **kwargs_):
        super(instantSub, self).__init__(id, extension, value,  **kwargs_)
supermod.instant.subclass = instantSub
# end class instantSub


class urlSub(supermod.url):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'url_primitive' = None, **kwargs_):
        super(urlSub, self).__init__(id, extension, value,  **kwargs_)
supermod.url.subclass = urlSub
# end class urlSub


class uuidSub(supermod.uuid):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'uuid_primitive' = None, **kwargs_):
        super(uuidSub, self).__init__(id, extension, value,  **kwargs_)
supermod.uuid.subclass = uuidSub
# end class uuidSub


class uriSub(supermod.uri):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'uri_primitive' = None, **kwargs_):
        super(uriSub, self).__init__(id, extension, value,  **kwargs_)
supermod.uri.subclass = uriSub
# end class uriSub


class canonicalSub(supermod.canonical):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'canonical_primitive' = None, **kwargs_):
        super(canonicalSub, self).__init__(id, extension, value,  **kwargs_)
supermod.canonical.subclass = canonicalSub
# end class canonicalSub


class oidSub(supermod.oid):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'oid_primitive' = None, **kwargs_):
        super(oidSub, self).__init__(id, extension, value,  **kwargs_)
supermod.oid.subclass = oidSub
# end class oidSub


class integerSub(supermod.integer):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'integer_primitive' = None, valueOf_=None, **kwargs_):
        super(integerSub, self).__init__(id, extension, value,  **kwargs_)
supermod.integer.subclass = integerSub
# end class integerSub


class stringSub(supermod.string):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'string_primitive' = None, valueOf_=None, **kwargs_):
        super(stringSub, self).__init__(id, extension, value,  **kwargs_)
supermod.string.subclass = stringSub
# end class stringSub


class codeSub(supermod.code):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'code_primitive' = None, **kwargs_):
        super(codeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.code.subclass = codeSub
# end class codeSub


class dateTimeSub(supermod.dateTime):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'dateTime_primitive' = None, valueOf_=None, **kwargs_):
        super(dateTimeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.dateTime.subclass = dateTimeSub
# end class dateTimeSub


class dateSub(supermod.date):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'date_primitive' = None, valueOf_=None, **kwargs_):
        super(dateSub, self).__init__(id, extension, value,  **kwargs_)
supermod.date.subclass = dateSub
# end class dateSub


class ConceptMapGroupUnmappedModeSub(supermod.ConceptMapGroupUnmappedMode):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, value: 'ConceptMapGroupUnmappedMode_list' = None, **kwargs_):
        super(ConceptMapGroupUnmappedModeSub, self).__init__(id, extension, value,  **kwargs_)
supermod.ConceptMapGroupUnmappedMode.subclass = ConceptMapGroupUnmappedModeSub
# end class ConceptMapGroupUnmappedModeSub


class ConceptMap_UnmappedSub(supermod.ConceptMap_Unmapped):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, mode: 'ConceptMapGroupUnmappedMode' = None, code: 'code' = None, display: 'string' = None, url: 'canonical' = None, **kwargs_):
        super(ConceptMap_UnmappedSub, self).__init__(id, extension, modifierExtension, mode, code, display, url,  **kwargs_)
supermod.ConceptMap_Unmapped.subclass = ConceptMap_UnmappedSub
# end class ConceptMap_UnmappedSub


class ConceptMap_DependsOnSub(supermod.ConceptMap_DependsOn):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, property: 'uri' = None, system: 'canonical' = None, value: 'string' = None, display: 'string' = None, **kwargs_):
        super(ConceptMap_DependsOnSub, self).__init__(id, extension, modifierExtension, property, system, value, display,  **kwargs_)
supermod.ConceptMap_DependsOn.subclass = ConceptMap_DependsOnSub
# end class ConceptMap_DependsOnSub


class ConceptMap_TargetSub(supermod.ConceptMap_Target):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, code: 'code' = None, display: 'string' = None, equivalence: 'ConceptMapEquivalence' = None, comment: 'string' = None, dependsOn: List_['ConceptMap.DependsOn'] = None, product: List_['ConceptMap.DependsOn'] = None, **kwargs_):
        super(ConceptMap_TargetSub, self).__init__(id, extension, modifierExtension, code, display, equivalence, comment, dependsOn, product,  **kwargs_)
supermod.ConceptMap_Target.subclass = ConceptMap_TargetSub
# end class ConceptMap_TargetSub


class ConceptMap_ElementSub(supermod.ConceptMap_Element):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, code: 'code' = None, display: 'string' = None, target: List_['ConceptMap.Target'] = None, **kwargs_):
        super(ConceptMap_ElementSub, self).__init__(id, extension, modifierExtension, code, display, target,  **kwargs_)
supermod.ConceptMap_Element.subclass = ConceptMap_ElementSub
# end class ConceptMap_ElementSub


class ConceptMap_GroupSub(supermod.ConceptMap_Group):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, source: 'uri' = None, sourceVersion: 'string' = None, target: 'uri' = None, targetVersion: 'string' = None, element: List_['ConceptMap.Element'] = None, unmapped: 'ConceptMap.Unmapped' = None, **kwargs_):
        super(ConceptMap_GroupSub, self).__init__(id, extension, modifierExtension, source, sourceVersion, target, targetVersion, element, unmapped,  **kwargs_)
supermod.ConceptMap_Group.subclass = ConceptMap_GroupSub
# end class ConceptMap_GroupSub


class ElementDefinition_DiscriminatorSub(supermod.ElementDefinition_Discriminator):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, type_: 'DiscriminatorType' = None, path: 'string' = None, **kwargs_):
        super(ElementDefinition_DiscriminatorSub, self).__init__(id, extension, modifierExtension, type_, path,  **kwargs_)
supermod.ElementDefinition_Discriminator.subclass = ElementDefinition_DiscriminatorSub
# end class ElementDefinition_DiscriminatorSub


class ElementDefinition_BindingSub(supermod.ElementDefinition_Binding):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, strength: 'BindingStrength' = None, description: 'string' = None, valueSet: 'canonical' = None, **kwargs_):
        super(ElementDefinition_BindingSub, self).__init__(id, extension, modifierExtension, strength, description, valueSet,  **kwargs_)
supermod.ElementDefinition_Binding.subclass = ElementDefinition_BindingSub
# end class ElementDefinition_BindingSub


class ElementDefinition_SlicingSub(supermod.ElementDefinition_Slicing):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, discriminator: List_['ElementDefinition.Discriminator'] = None, description: 'string' = None, ordered: 'boolean' = None, rules: 'SlicingRules' = None, **kwargs_):
        super(ElementDefinition_SlicingSub, self).__init__(id, extension, modifierExtension, discriminator, description, ordered, rules,  **kwargs_)
supermod.ElementDefinition_Slicing.subclass = ElementDefinition_SlicingSub
# end class ElementDefinition_SlicingSub


class ElementDefinition_ExampleSub(supermod.ElementDefinition_Example):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, label: 'string' = None, valueBase64Binary: 'base64Binary' = None, valueBoolean: 'boolean' = None, valueCanonical: 'canonical' = None, valueCode: 'code' = None, valueDate: 'date' = None, valueDateTime: 'dateTime' = None, valueDecimal: 'decimal' = None, valueId: 'id' = None, valueInstant: 'instant' = None, valueInteger: 'integer' = None, valueMarkdown: 'markdown' = None, valueOid: 'oid' = None, valuePositiveInt: 'positiveInt' = None, valueString: 'string' = None, valueTime: 'time' = None, valueUnsignedInt: 'unsignedInt' = None, valueUri: 'uri' = None, valueUrl: 'url' = None, valueUuid: 'uuid' = None, valueAddress: 'Address' = None, valueAge: 'Age' = None, valueAnnotation: 'Annotation' = None, valueAttachment: 'Attachment' = None, valueCodeableConcept: 'CodeableConcept' = None, valueCoding: 'Coding' = None, valueContactPoint: 'ContactPoint' = None, valueCount: 'Count' = None, valueDistance: 'Distance' = None, valueDuration: 'Duration' = None, valueHumanName: 'HumanName' = None, valueIdentifier: 'Identifier' = None, valueMoney: 'Money' = None, valuePeriod: 'Period' = None, valueQuantity: 'Quantity' = None, valueRange: 'Range' = None, valueRatio: 'Ratio' = None, valueReference: 'Reference' = None, valueSampledData: 'SampledData' = None, valueSignature: 'Signature' = None, valueTiming: 'Timing' = None, valueContactDetail: 'ContactDetail' = None, valueContributor: 'Contributor' = None, valueDataRequirement: 'DataRequirement' = None, valueExpression: 'Expression' = None, valueParameterDefinition: 'ParameterDefinition' = None, valueRelatedArtifact: 'RelatedArtifact' = None, valueTriggerDefinition: 'TriggerDefinition' = None, valueUsageContext: 'UsageContext' = None, valueDosage: 'Dosage' = None, valueMeta: 'Meta' = None, **kwargs_):
        super(ElementDefinition_ExampleSub, self).__init__(id, extension, modifierExtension, label, valueBase64Binary, valueBoolean, valueCanonical, valueCode, valueDate, valueDateTime, valueDecimal, valueId, valueInstant, valueInteger, valueMarkdown, valueOid, valuePositiveInt, valueString, valueTime, valueUnsignedInt, valueUri, valueUrl, valueUuid, valueAddress, valueAge, valueAnnotation, valueAttachment, valueCodeableConcept, valueCoding, valueContactPoint, valueCount, valueDistance, valueDuration, valueHumanName, valueIdentifier, valueMoney, valuePeriod, valueQuantity, valueRange, valueRatio, valueReference, valueSampledData, valueSignature, valueTiming, valueContactDetail, valueContributor, valueDataRequirement, valueExpression, valueParameterDefinition, valueRelatedArtifact, valueTriggerDefinition, valueUsageContext, valueDosage, valueMeta,  **kwargs_)
supermod.ElementDefinition_Example.subclass = ElementDefinition_ExampleSub
# end class ElementDefinition_ExampleSub


class ElementDefinition_TypeSub(supermod.ElementDefinition_Type):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, code: 'uri' = None, profile: List_['canonical'] = None, targetProfile: List_['canonical'] = None, aggregation: List_['AggregationMode'] = None, versioning: 'ReferenceVersionRules' = None, **kwargs_):
        super(ElementDefinition_TypeSub, self).__init__(id, extension, modifierExtension, code, profile, targetProfile, aggregation, versioning,  **kwargs_)
supermod.ElementDefinition_Type.subclass = ElementDefinition_TypeSub
# end class ElementDefinition_TypeSub


class ElementDefinition_BaseSub(supermod.ElementDefinition_Base):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, path: 'string' = None, min: 'unsignedInt' = None, max: 'string' = None, **kwargs_):
        super(ElementDefinition_BaseSub, self).__init__(id, extension, modifierExtension, path, min, max,  **kwargs_)
supermod.ElementDefinition_Base.subclass = ElementDefinition_BaseSub
# end class ElementDefinition_BaseSub


class ElementDefinition_MappingSub(supermod.ElementDefinition_Mapping):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, identity: 'id' = None, language: 'code' = None, map: 'string' = None, comment: 'string' = None, **kwargs_):
        super(ElementDefinition_MappingSub, self).__init__(id, extension, modifierExtension, identity, language, map, comment,  **kwargs_)
supermod.ElementDefinition_Mapping.subclass = ElementDefinition_MappingSub
# end class ElementDefinition_MappingSub


class ElementDefinition_ConstraintSub(supermod.ElementDefinition_Constraint):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, key: 'id' = None, requirements: 'string' = None, severity: 'ConstraintSeverity' = None, human: 'string' = None, expression: 'string' = None, xpath: 'string' = None, source: 'canonical' = None, **kwargs_):
        super(ElementDefinition_ConstraintSub, self).__init__(id, extension, modifierExtension, key, requirements, severity, human, expression, xpath, source,  **kwargs_)
supermod.ElementDefinition_Constraint.subclass = ElementDefinition_ConstraintSub
# end class ElementDefinition_ConstraintSub


class ElementDefinitionSub(supermod.ElementDefinition):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, path: 'string' = None, representation: List_['PropertyRepresentation'] = None, sliceName: 'string' = None, sliceIsConstraining: 'boolean' = None, label: 'string' = None, code: List_['Coding'] = None, slicing: 'ElementDefinition.Slicing' = None, short: 'string' = None, definition: 'markdown' = None, comment: 'markdown' = None, requirements: 'markdown' = None, alias: List_['string'] = None, min: 'unsignedInt' = None, max: 'string' = None, base: 'ElementDefinition.Base' = None, contentReference: 'uri' = None, type_: List_['ElementDefinition.Type'] = None, defaultValueBase64Binary: 'base64Binary' = None, defaultValueBoolean: 'boolean' = None, defaultValueCanonical: 'canonical' = None, defaultValueCode: 'code' = None, defaultValueDate: 'date' = None, defaultValueDateTime: 'dateTime' = None, defaultValueDecimal: 'decimal' = None, defaultValueId: 'id' = None, defaultValueInstant: 'instant' = None, defaultValueInteger: 'integer' = None, defaultValueMarkdown: 'markdown' = None, defaultValueOid: 'oid' = None, defaultValuePositiveInt: 'positiveInt' = None, defaultValueString: 'string' = None, defaultValueTime: 'time' = None, defaultValueUnsignedInt: 'unsignedInt' = None, defaultValueUri: 'uri' = None, defaultValueUrl: 'url' = None, defaultValueUuid: 'uuid' = None, defaultValueAddress: 'Address' = None, defaultValueAge: 'Age' = None, defaultValueAnnotation: 'Annotation' = None, defaultValueAttachment: 'Attachment' = None, defaultValueCodeableConcept: 'CodeableConcept' = None, defaultValueCoding: 'Coding' = None, defaultValueContactPoint: 'ContactPoint' = None, defaultValueCount: 'Count' = None, defaultValueDistance: 'Distance' = None, defaultValueDuration: 'Duration' = None, defaultValueHumanName: 'HumanName' = None, defaultValueIdentifier: 'Identifier' = None, defaultValueMoney: 'Money' = None, defaultValuePeriod: 'Period' = None, defaultValueQuantity: 'Quantity' = None, defaultValueRange: 'Range' = None, defaultValueRatio: 'Ratio' = None, defaultValueReference: 'Reference' = None, defaultValueSampledData: 'SampledData' = None, defaultValueSignature: 'Signature' = None, defaultValueTiming: 'Timing' = None, defaultValueContactDetail: 'ContactDetail' = None, defaultValueContributor: 'Contributor' = None, defaultValueDataRequirement: 'DataRequirement' = None, defaultValueExpression: 'Expression' = None, defaultValueParameterDefinition: 'ParameterDefinition' = None, defaultValueRelatedArtifact: 'RelatedArtifact' = None, defaultValueTriggerDefinition: 'TriggerDefinition' = None, defaultValueUsageContext: 'UsageContext' = None, defaultValueDosage: 'Dosage' = None, defaultValueMeta: 'Meta' = None, meaningWhenMissing: 'markdown' = None, orderMeaning: 'string' = None, fixedBase64Binary: 'base64Binary' = None, fixedBoolean: 'boolean' = None, fixedCanonical: 'canonical' = None, fixedCode: 'code' = None, fixedDate: 'date' = None, fixedDateTime: 'dateTime' = None, fixedDecimal: 'decimal' = None, fixedId: 'id' = None, fixedInstant: 'instant' = None, fixedInteger: 'integer' = None, fixedMarkdown: 'markdown' = None, fixedOid: 'oid' = None, fixedPositiveInt: 'positiveInt' = None, fixedString: 'string' = None, fixedTime: 'time' = None, fixedUnsignedInt: 'unsignedInt' = None, fixedUri: 'uri' = None, fixedUrl: 'url' = None, fixedUuid: 'uuid' = None, fixedAddress: 'Address' = None, fixedAge: 'Age' = None, fixedAnnotation: 'Annotation' = None, fixedAttachment: 'Attachment' = None, fixedCodeableConcept: 'CodeableConcept' = None, fixedCoding: 'Coding' = None, fixedContactPoint: 'ContactPoint' = None, fixedCount: 'Count' = None, fixedDistance: 'Distance' = None, fixedDuration: 'Duration' = None, fixedHumanName: 'HumanName' = None, fixedIdentifier: 'Identifier' = None, fixedMoney: 'Money' = None, fixedPeriod: 'Period' = None, fixedQuantity: 'Quantity' = None, fixedRange: 'Range' = None, fixedRatio: 'Ratio' = None, fixedReference: 'Reference' = None, fixedSampledData: 'SampledData' = None, fixedSignature: 'Signature' = None, fixedTiming: 'Timing' = None, fixedContactDetail: 'ContactDetail' = None, fixedContributor: 'Contributor' = None, fixedDataRequirement: 'DataRequirement' = None, fixedExpression: 'Expression' = None, fixedParameterDefinition: 'ParameterDefinition' = None, fixedRelatedArtifact: 'RelatedArtifact' = None, fixedTriggerDefinition: 'TriggerDefinition' = None, fixedUsageContext: 'UsageContext' = None, fixedDosage: 'Dosage' = None, fixedMeta: 'Meta' = None, patternBase64Binary: 'base64Binary' = None, patternBoolean: 'boolean' = None, patternCanonical: 'canonical' = None, patternCode: 'code' = None, patternDate: 'date' = None, patternDateTime: 'dateTime' = None, patternDecimal: 'decimal' = None, patternId: 'id' = None, patternInstant: 'instant' = None, patternInteger: 'integer' = None, patternMarkdown: 'markdown' = None, patternOid: 'oid' = None, patternPositiveInt: 'positiveInt' = None, patternString: 'string' = None, patternTime: 'time' = None, patternUnsignedInt: 'unsignedInt' = None, patternUri: 'uri' = None, patternUrl: 'url' = None, patternUuid: 'uuid' = None, patternAddress: 'Address' = None, patternAge: 'Age' = None, patternAnnotation: 'Annotation' = None, patternAttachment: 'Attachment' = None, patternCodeableConcept: 'CodeableConcept' = None, patternCoding: 'Coding' = None, patternContactPoint: 'ContactPoint' = None, patternCount: 'Count' = None, patternDistance: 'Distance' = None, patternDuration: 'Duration' = None, patternHumanName: 'HumanName' = None, patternIdentifier: 'Identifier' = None, patternMoney: 'Money' = None, patternPeriod: 'Period' = None, patternQuantity: 'Quantity' = None, patternRange: 'Range' = None, patternRatio: 'Ratio' = None, patternReference: 'Reference' = None, patternSampledData: 'SampledData' = None, patternSignature: 'Signature' = None, patternTiming: 'Timing' = None, patternContactDetail: 'ContactDetail' = None, patternContributor: 'Contributor' = None, patternDataRequirement: 'DataRequirement' = None, patternExpression: 'Expression' = None, patternParameterDefinition: 'ParameterDefinition' = None, patternRelatedArtifact: 'RelatedArtifact' = None, patternTriggerDefinition: 'TriggerDefinition' = None, patternUsageContext: 'UsageContext' = None, patternDosage: 'Dosage' = None, patternMeta: 'Meta' = None, example: List_['ElementDefinition.Example'] = None, minValueDate: 'date' = None, minValueDateTime: 'dateTime' = None, minValueInstant: 'instant' = None, minValueTime: 'time' = None, minValueDecimal: 'decimal' = None, minValueInteger: 'integer' = None, minValuePositiveInt: 'positiveInt' = None, minValueUnsignedInt: 'unsignedInt' = None, minValueQuantity: 'Quantity' = None, maxValueDate: 'date' = None, maxValueDateTime: 'dateTime' = None, maxValueInstant: 'instant' = None, maxValueTime: 'time' = None, maxValueDecimal: 'decimal' = None, maxValueInteger: 'integer' = None, maxValuePositiveInt: 'positiveInt' = None, maxValueUnsignedInt: 'unsignedInt' = None, maxValueQuantity: 'Quantity' = None, maxLength: 'integer' = None, condition: List_['id'] = None, constraint: List_['ElementDefinition.Constraint'] = None, mustSupport: 'boolean' = None, isModifier: 'boolean' = None, isModifierReason: 'string' = None, isSummary: 'boolean' = None, binding: 'ElementDefinition.Binding' = None, mapping: List_['ElementDefinition.Mapping'] = None, **kwargs_):
        super(ElementDefinitionSub, self).__init__(id, extension, modifierExtension, path, representation, sliceName, sliceIsConstraining, label, code, slicing, short, definition, comment, requirements, alias, min, max, base, contentReference, type_, defaultValueBase64Binary, defaultValueBoolean, defaultValueCanonical, defaultValueCode, defaultValueDate, defaultValueDateTime, defaultValueDecimal, defaultValueId, defaultValueInstant, defaultValueInteger, defaultValueMarkdown, defaultValueOid, defaultValuePositiveInt, defaultValueString, defaultValueTime, defaultValueUnsignedInt, defaultValueUri, defaultValueUrl, defaultValueUuid, defaultValueAddress, defaultValueAge, defaultValueAnnotation, defaultValueAttachment, defaultValueCodeableConcept, defaultValueCoding, defaultValueContactPoint, defaultValueCount, defaultValueDistance, defaultValueDuration, defaultValueHumanName, defaultValueIdentifier, defaultValueMoney, defaultValuePeriod, defaultValueQuantity, defaultValueRange, defaultValueRatio, defaultValueReference, defaultValueSampledData, defaultValueSignature, defaultValueTiming, defaultValueContactDetail, defaultValueContributor, defaultValueDataRequirement, defaultValueExpression, defaultValueParameterDefinition, defaultValueRelatedArtifact, defaultValueTriggerDefinition, defaultValueUsageContext, defaultValueDosage, defaultValueMeta, meaningWhenMissing, orderMeaning, fixedBase64Binary, fixedBoolean, fixedCanonical, fixedCode, fixedDate, fixedDateTime, fixedDecimal, fixedId, fixedInstant, fixedInteger, fixedMarkdown, fixedOid, fixedPositiveInt, fixedString, fixedTime, fixedUnsignedInt, fixedUri, fixedUrl, fixedUuid, fixedAddress, fixedAge, fixedAnnotation, fixedAttachment, fixedCodeableConcept, fixedCoding, fixedContactPoint, fixedCount, fixedDistance, fixedDuration, fixedHumanName, fixedIdentifier, fixedMoney, fixedPeriod, fixedQuantity, fixedRange, fixedRatio, fixedReference, fixedSampledData, fixedSignature, fixedTiming, fixedContactDetail, fixedContributor, fixedDataRequirement, fixedExpression, fixedParameterDefinition, fixedRelatedArtifact, fixedTriggerDefinition, fixedUsageContext, fixedDosage, fixedMeta, patternBase64Binary, patternBoolean, patternCanonical, patternCode, patternDate, patternDateTime, patternDecimal, patternId, patternInstant, patternInteger, patternMarkdown, patternOid, patternPositiveInt, patternString, patternTime, patternUnsignedInt, patternUri, patternUrl, patternUuid, patternAddress, patternAge, patternAnnotation, patternAttachment, patternCodeableConcept, patternCoding, patternContactPoint, patternCount, patternDistance, patternDuration, patternHumanName, patternIdentifier, patternMoney, patternPeriod, patternQuantity, patternRange, patternRatio, patternReference, patternSampledData, patternSignature, patternTiming, patternContactDetail, patternContributor, patternDataRequirement, patternExpression, patternParameterDefinition, patternRelatedArtifact, patternTriggerDefinition, patternUsageContext, patternDosage, patternMeta, example, minValueDate, minValueDateTime, minValueInstant, minValueTime, minValueDecimal, minValueInteger, minValuePositiveInt, minValueUnsignedInt, minValueQuantity, maxValueDate, maxValueDateTime, maxValueInstant, maxValueTime, maxValueDecimal, maxValueInteger, maxValuePositiveInt, maxValueUnsignedInt, maxValueQuantity, maxLength, condition, constraint, mustSupport, isModifier, isModifierReason, isSummary, binding, mapping,  **kwargs_)
supermod.ElementDefinition.subclass = ElementDefinitionSub
# end class ElementDefinitionSub


class ProdCharacteristicSub(supermod.ProdCharacteristic):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, height: 'Quantity' = None, width: 'Quantity' = None, depth: 'Quantity' = None, weight: 'Quantity' = None, nominalVolume: 'Quantity' = None, externalDiameter: 'Quantity' = None, shape: 'string' = None, color: List_['string'] = None, imprint: List_['string'] = None, image: List_['Attachment'] = None, scoring: 'CodeableConcept' = None, **kwargs_):
        super(ProdCharacteristicSub, self).__init__(id, extension, modifierExtension, height, width, depth, weight, nominalVolume, externalDiameter, shape, color, imprint, image, scoring,  **kwargs_)
supermod.ProdCharacteristic.subclass = ProdCharacteristicSub
# end class ProdCharacteristicSub


class Timing_RepeatSub(supermod.Timing_Repeat):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, boundsDuration: 'Duration' = None, boundsRange: 'Range' = None, boundsPeriod: 'Period' = None, count: 'positiveInt' = None, countMax: 'positiveInt' = None, duration: 'decimal' = None, durationMax: 'decimal' = None, durationUnit: 'UnitsOfTime' = None, frequency: 'positiveInt' = None, frequencyMax: 'positiveInt' = None, period: 'decimal' = None, periodMax: 'decimal' = None, periodUnit: 'UnitsOfTime' = None, dayOfWeek: List_['code'] = None, timeOfDay: List_['time'] = None, when: List_['EventTiming'] = None, offset: 'unsignedInt' = None, **kwargs_):
        super(Timing_RepeatSub, self).__init__(id, extension, modifierExtension, boundsDuration, boundsRange, boundsPeriod, count, countMax, duration, durationMax, durationUnit, frequency, frequencyMax, period, periodMax, periodUnit, dayOfWeek, timeOfDay, when, offset,  **kwargs_)
supermod.Timing_Repeat.subclass = Timing_RepeatSub
# end class Timing_RepeatSub


class TimingSub(supermod.Timing):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, event: List_['dateTime'] = None, repeat: 'Timing.Repeat' = None, code: 'CodeableConcept' = None, **kwargs_):
        super(TimingSub, self).__init__(id, extension, modifierExtension, event, repeat, code,  **kwargs_)
supermod.Timing.subclass = TimingSub
# end class TimingSub


class ProductShelfLifeSub(supermod.ProductShelfLife):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, identifier: 'Identifier' = None, type_: 'CodeableConcept' = None, period: 'Quantity' = None, specialPrecautionsForStorage: List_['CodeableConcept'] = None, **kwargs_):
        super(ProductShelfLifeSub, self).__init__(id, extension, modifierExtension, identifier, type_, period, specialPrecautionsForStorage,  **kwargs_)
supermod.ProductShelfLife.subclass = ProductShelfLifeSub
# end class ProductShelfLifeSub


class PopulationSub(supermod.Population):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, ageRange: 'Range' = None, ageCodeableConcept: 'CodeableConcept' = None, gender: 'CodeableConcept' = None, race: 'CodeableConcept' = None, physiologicalCondition: 'CodeableConcept' = None, **kwargs_):
        super(PopulationSub, self).__init__(id, extension, modifierExtension, ageRange, ageCodeableConcept, gender, race, physiologicalCondition,  **kwargs_)
supermod.Population.subclass = PopulationSub
# end class PopulationSub


class SubstanceAmount_ReferenceRangeSub(supermod.SubstanceAmount_ReferenceRange):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, lowLimit: 'Quantity' = None, highLimit: 'Quantity' = None, **kwargs_):
        super(SubstanceAmount_ReferenceRangeSub, self).__init__(id, extension, modifierExtension, lowLimit, highLimit,  **kwargs_)
supermod.SubstanceAmount_ReferenceRange.subclass = SubstanceAmount_ReferenceRangeSub
# end class SubstanceAmount_ReferenceRangeSub


class SubstanceAmountSub(supermod.SubstanceAmount):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, amountQuantity: 'Quantity' = None, amountRange: 'Range' = None, amountString: 'string' = None, amountType: 'CodeableConcept' = None, amountText: 'string' = None, referenceRange: 'SubstanceAmount.ReferenceRange' = None, **kwargs_):
        super(SubstanceAmountSub, self).__init__(id, extension, modifierExtension, amountQuantity, amountRange, amountString, amountType, amountText, referenceRange,  **kwargs_)
supermod.SubstanceAmount.subclass = SubstanceAmountSub
# end class SubstanceAmountSub


class MarketingStatusSub(supermod.MarketingStatus):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, country: 'CodeableConcept' = None, jurisdiction: 'CodeableConcept' = None, status: 'CodeableConcept' = None, dateRange: 'Period' = None, restoreDate: 'dateTime' = None, **kwargs_):
        super(MarketingStatusSub, self).__init__(id, extension, modifierExtension, country, jurisdiction, status, dateRange, restoreDate,  **kwargs_)
supermod.MarketingStatus.subclass = MarketingStatusSub
# end class MarketingStatusSub


class Dosage_DoseAndRateSub(supermod.Dosage_DoseAndRate):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, type_: 'CodeableConcept' = None, doseRange: 'Range' = None, doseQuantity: 'Quantity' = None, rateRatio: 'Ratio' = None, rateRange: 'Range' = None, rateQuantity: 'Quantity' = None, **kwargs_):
        super(Dosage_DoseAndRateSub, self).__init__(id, extension, modifierExtension, type_, doseRange, doseQuantity, rateRatio, rateRange, rateQuantity,  **kwargs_)
supermod.Dosage_DoseAndRate.subclass = Dosage_DoseAndRateSub
# end class Dosage_DoseAndRateSub


class DosageSub(supermod.Dosage):
    def __init__(self, id: 'string_primitive' = None, extension: List_['Extension'] = None, modifierExtension: List_['Extension'] = None, sequence: 'integer' = None, text: 'string' = None, additionalInstruction: List_['CodeableConcept'] = None, patientInstruction: 'string' = None, timing: 'Timing' = None, asNeededBoolean: 'boolean' = None, asNeededCodeableConcept: 'CodeableConcept' = None, site: 'CodeableConcept' = None, route: 'CodeableConcept' = None, method: 'CodeableConcept' = None, doseAndRate: List_['Dosage.DoseAndRate'] = None, maxDosePerPeriod: 'Ratio' = None, maxDosePerAdministration: 'Quantity' = None, maxDosePerLifetime: 'Quantity' = None, **kwargs_):
        super(DosageSub, self).__init__(id, extension, modifierExtension, sequence, text, additionalInstruction, patientInstruction, timing, asNeededBoolean, asNeededCodeableConcept, site, route, method, doseAndRate, maxDosePerPeriod, maxDosePerAdministration, maxDosePerLifetime,  **kwargs_)
supermod.Dosage.subclass = DosageSub
# end class DosageSub


def get_root_tag(node):
    tag = supermod.Tag_pattern_.match(node.tag).groups()[-1]
    rootClass = None
    rootClass = supermod.GDSClassesMapping.get(tag)
    if rootClass is None and hasattr(supermod, tag):
        rootClass = getattr(supermod, tag)
    return tag, rootClass


def parse(inFilename, silence=False):
    parser = None
    doc = parsexml_(inFilename, parser)
    rootNode = doc.getroot()
    rootTag, rootClass = get_root_tag(rootNode)
    if rootClass is None:
        rootTag = 'ConceptMap'
        rootClass = supermod.ConceptMap
    rootObj = rootClass.factory()
    rootObj.build(rootNode)
    # Enable Python to collect the space used by the DOM.
    if not SaveElementTreeNode:
        doc = None
        rootNode = None
    if not silence:
        sys.stdout.write('<?xml version="1.0" ?>\n')
        rootObj.export(
            sys.stdout, 0, name_=rootTag,
            namespacedef_='',
            pretty_print=True)
    return rootObj


def parseEtree(inFilename, silence=False):
    parser = None
    doc = parsexml_(inFilename, parser)
    rootNode = doc.getroot()
    rootTag, rootClass = get_root_tag(rootNode)
    if rootClass is None:
        rootTag = 'ConceptMap'
        rootClass = supermod.ConceptMap
    rootObj = rootClass.factory()
    rootObj.build(rootNode)
    mapping = {}
    rootElement = rootObj.to_etree(None, name_=rootTag, mapping_=mapping)
    reverse_mapping = rootObj.gds_reverse_node_mapping(mapping)
    # Enable Python to collect the space used by the DOM.
    if not SaveElementTreeNode:
        doc = None
        rootNode = None
    if not silence:
        content = etree_.tostring(
            rootElement, pretty_print=True,
            xml_declaration=True, encoding="utf-8")
        sys.stdout.write(content)
        sys.stdout.write('\n')
    return rootObj, rootElement, mapping, reverse_mapping


def parseString(inString, silence=False):
    if sys.version_info.major == 2:
        from StringIO import StringIO
    else:
        from io import BytesIO as StringIO
    parser = None
    rootNode= parsexmlstring_(inString, parser)
    rootTag, rootClass = get_root_tag(rootNode)
    if rootClass is None:
        rootTag = 'ConceptMap'
        rootClass = supermod.ConceptMap
    rootObj = rootClass.factory()
    rootObj.build(rootNode)
    # Enable Python to collect the space used by the DOM.
    if not SaveElementTreeNode:
        rootNode = None
    if not silence:
        sys.stdout.write('<?xml version="1.0" ?>\n')
        rootObj.export(
            sys.stdout, 0, name_=rootTag,
            namespacedef_='')
    return rootObj


def parseLiteral(inFilename, silence=False):
    parser = None
    doc = parsexml_(inFilename, parser)
    rootNode = doc.getroot()
    rootTag, rootClass = get_root_tag(rootNode)
    if rootClass is None:
        rootTag = 'ConceptMap'
        rootClass = supermod.ConceptMap
    rootObj = rootClass.factory()
    rootObj.build(rootNode)
    # Enable Python to collect the space used by the DOM.
    if not SaveElementTreeNode:
        doc = None
        rootNode = None
    if not silence:
        sys.stdout.write('#from fhir4_conceptmap_super import *\n\n')
        sys.stdout.write('import fhir4_conceptmap_super as model_\n\n')
        sys.stdout.write('rootObj = model_.rootClass(\n')
        rootObj.exportLiteral(sys.stdout, 0, name_=rootTag)
        sys.stdout.write(')\n')
    return rootObj


USAGE_TEXT = """
Usage: python ???.py <infilename>
"""


def usage():
    print(USAGE_TEXT)
    sys.exit(1)


def main():
    args = sys.argv[1:]
    if len(args) != 1:
        usage()
    infilename = args[0]
    parse(infilename)


if __name__ == '__main__':
    #import pdb; pdb.set_trace()
    main()
