import sys
from malac_ct import extensions_dict, get_easy_extension, get_extension_class, get_extension_context, get_extension_urls
import prop_csv_and_master as pcam
import fhir4_codesystem as f4cs
import fhir4_valueset as f4vs
import fhir4_conceptmap as f4cm
import malac_hd_fhir_utils as utils # imported directly, will be a own pypi package in the future

for mod in [f4cs.supermod, f4vs.supermod, f4cm.supermod]:
    mod.Resource.exportJsonAttributes = utils.exportJsonAttributesResource
    #mod.ResourceContainer.exportJsonResult = utils.exportJsonResultResourceContainer
    #mod.Narrative.exportJsonResult = utils.exportJsonResultNarrative
    mod.Element.exportJsonResult = utils.exportJsonResultElement
    mod.date.exportJsonAttributes = utils.exportJsonAttributesDateDateTime
    mod.dateTime.exportJsonAttributes = utils.exportJsonAttributesDateDateTime

####################################################################################
#
# GETTER
#
# The following getter-methods are used for retrieving the corresponding information
# of the underlying FHIR resource. These getter-methods may be used for CodeSystem
# and ValueSet resources alike.
#
####################################################################################

@pcam.trim_output
def get_id(self):
    """Return CodeSystem.id or ValueSet.id
    """
    if tmp := self.get_id():
        return tmp.get_value()
    return None

# NOT SUPPORTED:
#   CodeSystem.meta or ValueSet.meta in general
# def get_meta(resource):
@pcam.trim_output
def get_profiles(self):
    """Return CodeSytem.meta.profile or ValueSet.meta.profile.
    """
    the_profile_list = []

    if meta := self.get_meta():
        if profiles := meta.get_profile():
            for one_profile in profiles:
                if tmp := one_profile.get_value():
                    the_profile_list.append(tmp)

    return the_profile_list

@pcam.trim_output
def get_implicitrules(self):
    """Return CodeSytem.implicitRules or ValueSet.implicitRules.
    """
    if tmp := self.get_implicitRules():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_language(self):
    """Return CodeSystem.language or ValueSet.language.
    """
    if tmp := self.get_language():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_text(self):
    """NOT SUPPORTED: Return CodeSystem.text or ValueSet.text.

    Within fhir-base.xsd "text" has been removed from DomainResource.

    DomainResource.text is of type Narrative which itself allows a lot
    of further tags which eventually would result in two "class code()" definitions
    in the generated python files by generateDS.

    As DomainResource.text is not required it will not be supported
    by MaLaC-CT.
    """
    return None

@pcam.trim_output
def get_contained(self):
    """NOT SUPPORTED: Return CodeSystem.contained or ValueSet.contained.

    Within fhir-base.xsd "contained" has been removed from DomainResource.

    DomainResource.contained results in circular references which makes it
    difficult to create proper python classes with generateDS.

    As a result it has been decided that "contained" resources will not
    be supported by MaLaC-CT.
    """
    return None

@pcam.trim_output
def get_extension(self):
    """NOT SUPPORTED: Return CodeSystem.extension or ValueSet.extension.

    Extension is a complex datatype (http://www.hl7.org/fhir/extensibility.html#Extension), and there may be 0..*
    see http://www.hl7.org/fhir/domainresource.html

    Has to be implemented specifically for each extension. For converting resources MaLaC-CT would have to understand/interpret extensions
    accordingly.
    """
    return None

@pcam.trim_output
def get_modifierextension(self):
    """NOT SUPPORTED: Return CodeSystem.modifierExtension or ValueSet.modifierExtension.

    Extension is a complex datatype (http://www.hl7.org/fhir/extensibility.html#Extension), and there may be 0..*
    see http://www.hl7.org/fhir/domainresource.html

    Has to be implemented specifically for each extension. For converting resources MaLaC-CT would have to understand/interpret extensions
    accordingly.
    """
    return None

@pcam.trim_output
def get_url(self):
    """Return CodeSystem.url or ValueSet.url.
    """
    if tmp := self.get_url():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_identifier(self):
    """Return CodeSystem.identifier or ValueSet.identifier.

    Currently, only urn:oid: is supported. As a result only Identifier.value will be retrieved -
    even if there is more information available. See http://www.hl7.org/fhir/datatypes.html#Identifier
    """
    identifier_list = self.get_identifier()
    # ConceptMap.identifier has the cardinality 0..1 in FHIR R4, so there is a single Identifier instead of a list
    if identifier_list is not None and not isinstance(identifier_list, list):
        identifier_list = [identifier_list]
    the_identifier_list = []

    # A resource without identifiers may return None instead of an empty list.
    if identifier_list:
        for one_identifier in identifier_list:
            # NOT SUPPORTED one_identifier.get_use()

            # NOT SUPPORTED one_identifier.get_type()

            # NOT SUPPORTED one_identifier.get_system()

            # TODO same for FSH
            if (tmp := one_identifier.get_value()) and 'urn:oid:' in tmp.get_value():
                the_identifier_list.append(tmp.get_value().replace('urn:oid:', ''))

            # NOT SUPPORTED one_identifier.get_period()

            # NOT SUPPORTED one_identifier.get_assigner()

    return the_identifier_list

@pcam.trim_output
def get_version(self):
    """Return CodeSystem.version or ValueSet.version.
    """
    if tmp := self.get_version():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_name(self):
    """Return CodeSystem.name or ValueSet.name.
    """
    if tmp := self.get_name():
        # In case of FHIR CodeSystem or ValueSet get_name() returns an object which
        # has got a 'get_value' attribute.
        # In case of zuppl-creation self.name will be set within fsh1.py#exportoSuppl()
        # and will not have the 'get_value' attribute as it is a simple str object.
        if hasattr(tmp, 'get_value'):
            return tmp.get_value()
        else:
            return tmp
    return None

@pcam.trim_output
def get_title(self):
    """Return CodeSystem.title or ValueSet.title.
    """
    if tmp := self.get_title():
        # In case of FHIR CodeSystem or ValueSet get_title() returns an object which
        # has got a 'get_value' attribute.
        # In case of zuppl-creation self.title will be set within fsh1.py#exportoSuppl()
        # and will not have the 'get_value' attribute as it is a simple str object.
        if hasattr(tmp, 'get_value'):
            return tmp.get_value()
        else:
            return tmp
    return None

@pcam.trim_output
def get_status(self):
    """Return CodeSystem.status or ValueSet.status.
    """
    if tmp := self.get_status():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_experimental(self):
    """Return CodeSystem.experimental or ValueSet.experimental.
    """
    if tmp := self.get_experimental():
        return pcam.parse_boolean(tmp.get_value(), "experimental")
    return None

@pcam.trim_output
def get_date(self):
    """Return CodeSystem.date or ValueSet.date.
    """
    if tmp := self.get_date():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_publisher(self):
    """Return CodeSystem.publisher or ValueSet.publisher.
    """
    if (tmp := self.get_publisher()) and tmp.get_value() != 'see':
        return tmp.get_value()
    return None

@pcam.trim_output
def get_contact(self):
    """Return CodeSystem.contact or ValueSet.contact.
    """
    contact_list = self.get_contact()
    the_contact_list = []
    for one_contact in contact_list:
        the_contact_detail = pcam.ContactDetail()

        if tmp := one_contact.get_name():
            the_contact_detail.name = tmp.get_value()

        for one_contact_point in one_contact.get_telecom():
            the_contact_point = pcam.ContactDetail.ContactPoint()

            if tmp := one_contact_point.get_system():
                the_contact_point.system = pcam.ContactDetail.ContactPoint.ContactPointSystem(tmp.get_value())

            if tmp := one_contact_point.get_value():
                the_contact_point.value = tmp.get_value()

            if tmp := one_contact_point.get_use():
                the_contact_point.use = pcam.ContactDetail.ContactPoint.ContactPointUse(tmp.get_value())

            if tmp := one_contact_point.get_rank():
                the_contact_point.rank = tmp.get_value()

            if period := one_contact_point.get_period():
                if tmp := period.get_start():
                    the_contact_point.period_start = tmp.get_value()

                if tmp := period.get_end():
                    the_contact_point.period_end = tmp.get_value()

            the_contact_detail.telecom.append(the_contact_point)

        the_contact_list.append(the_contact_detail)

    return the_contact_list

@pcam.trim_output
def get_description(self):
    """Return CodeSystem.description or ValueSet.description.
    """
    if tmp := self.get_description():
        """A XML having &#10; will be loaded correctly by generateDS transforming the
        &#10; into \n.

        For the correct interpretation in all other formats it was assumed that \n would
        have to be replaced by \\n in order to be written properly. The return statement
        would have been as follows:

        return tmp.get_value().replace('\n', '\\n')

        However, code analysis revealed that this was not necessary. FSH for example handles
        real line feeds as well as \n in the description. Furthermore, if the FSH was subsequently
        processed by SUSHI the correct result was delivered in either cases. Hence the
        replace was found to be not necessary.
        """

        return tmp.get_value()
    return None

@pcam.trim_output
def get_usecontext(self):
    """Return CodeSystem.useContext or ValueSet.useContext as list of strings in the form of pcam.UsageContext.

    Only UsageContext.valueCodeableConcept is supported. A useContext with another value[x]
    (valueQuantity, valueRange or valueReference) ends the processing with an error, because
    dropping it silently would change the meaning of the resource.
    See http://www.hl7.org/fhir/metadatatypes.html#UsageContext
    """
    the_usecontext_list = []

    for one_usecontext in self.get_useContext() or []:
        the_usecontext = pcam.UsageContext()

        if tmp := one_usecontext.get_code():
            the_usecontext.code = parse_coding(tmp)
        else:
            the_usecontext.code = pcam.Coding()

        if tmp := one_usecontext.get_valueCodeableConcept():
            the_usecontext.type = "CodeableConcept"
            the_usecontext.value = parse_codeable_concept(tmp)
        else:
            import sys
            sys.exit("A useContext with a value other than valueCodeableConcept is not supported (valueQuantity, valueRange and valueReference).")

        the_usecontext_list.append(str(the_usecontext))

    return the_usecontext_list

@pcam.trim_output
def get_jurisdiction(self):
    """Return CodeSystem.jurisdiction or ValueSet.jurisdiction as list of strings in the form of pcam.CodeableConcept.
    See http://www.hl7.org/fhir/datatypes.html#CodeableConcept
    """
    return [str(parse_codeable_concept(one_jurisdiction)) for one_jurisdiction in self.get_jurisdiction() or []]

@pcam.trim_output
def get_purpose(self):
    """Return CodeSystem.purpose or ValueSet.purpose.
    """
    if tmp := self.get_purpose():
        return tmp.get_value()
    return None

@pcam.trim_output
def get_copyright(self):
    """Return CodeSystem.copyright or ValueSet.copyright.
    """
    if tmp := self.get_copyright():
        return tmp.get_value()
    return None

def get_resource_extension(self, resource):
    """Return name and value of the known extensions of the resource, e.g. effectivePeriod. The name is the same as in tables.
    """
    resource_extension = {}
    for one_extension in self.get_extension():
        if resource in get_extension_context(url := one_extension.get_url()):
            extension_class = get_extension_class(url)
            if value := extension_class.from_fhir(one_extension):
                resource_extension[pcam.first_char_to_lower(extension_class.__name__)] = value
    return resource_extension

def prof_add_profile(self, globals, canonical):
    """Add the canonical to meta.profile of the resource, if it is not yet part of it.

    self -- the resource, not a super() object
    globals -- Dictionary implementing the calling module namespace.
    """
    the_profile = globals.get('canonicalSub')(value=canonical)
    if not self.meta:
        self.set_meta(globals.get('MetaSub')(profile=[the_profile]))
    elif not any(one_profile == canonical for one_profile in self.get_profiles()):
        self.meta.add_profile(the_profile)

def prof_set_description(self, globals, description):
    self.set_description(globals.get('markdownSub')(value=description))

def prof_set_experimental(self, globals, experimental):
    self.set_experimental(globals.get('booleanSub')(value=experimental))

def prof_set_publisher(self, globals, publisher):
    self.set_publisher(globals.get('stringSub')(value=publisher))

def prof_add_default_contact(self, globals):
    the_contact = globals.get('ContactDetailSub')()
    the_contact.set_name(globals.get('stringSub')(value="Not specified"))
    the_contact_point = globals.get('ContactPointSub')()
    the_contact_point.set_system(globals.get('ContactPointSystemSub')(value="other"))
    the_contact_point.set_value(globals.get('stringSub')(value="Not specified"))
    the_contact.add_telecom(the_contact_point)
    self.add_contact(the_contact)

####################################################################################
#
# PARSER
#
# The following parser-methods are used for retrieving the corresponding information
# of the underlying FHIR resource. These parser-methods may be used for CodeSystem
# and ValueSet resources alike.
#
####################################################################################

def parse_concept_designation(designation_list):
    """Parse list of CodeSystem_Designations or ValueSet_Designations and transform them to pcam.ConceptDesignations.

    designation_list -- List of CodeSystem_Designations or ValueSet_Designations
    """
    the_designation_list = []

    for one_designation in designation_list:
        the_designation = pcam.ConceptDesignation()

        if tmp := one_designation.get_language():
            the_designation.language = tmp.get_value()

        if one_use := one_designation.get_use():
            the_use = pcam.Coding()

            if tmp := one_use.get_system():
                the_use.codesystem = tmp.get_value()

            if tmp := one_use.get_version():
                the_use.version = tmp.get_value()

            if tmp := one_use.get_code():
                the_use.code = tmp.get_value()

            if tmp := one_use.get_display():
                the_use.display = tmp.get_value()

            if tmp := one_use.get_userSelected():
                the_use.userSelected = tmp.get_value()

            the_designation.use = the_use

        if tmp := one_designation.get_value():
            the_designation.value = tmp.get_value()

        the_designation_list.append(the_designation)

    return the_designation_list

def parse_coding(one_coding):
    """Transform a FHIR Coding to a pcam.Coding. userSelected is stored as 'true' or 'false'.

    one_coding -- Coding of a FHIR resource
    """
    the_coding = pcam.Coding()

    if tmp := one_coding.get_system():
        the_coding.codesystem = tmp.get_value()

    if tmp := one_coding.get_version():
        the_coding.version = tmp.get_value()

    if tmp := one_coding.get_code():
        the_coding.code = tmp.get_value()

    if tmp := one_coding.get_display():
        the_coding.display = tmp.get_value()

    if tmp := one_coding.get_userSelected():
        the_coding.userSelected = str(tmp.get_value()).lower()

    return the_coding

def parse_codeable_concept(one_codeable_concept):
    """Transform a FHIR CodeableConcept to a pcam.CodeableConcept.

    one_codeable_concept -- CodeableConcept of a FHIR resource
    """
    the_codeable_concept = pcam.CodeableConcept()

    for one_coding in one_codeable_concept.get_coding() or []:
        the_codeable_concept.coding.append(parse_coding(one_coding))

    if tmp := one_codeable_concept.get_text():
        the_codeable_concept.text = tmp.get_value()

    return the_codeable_concept

####################################################################################
#
# EXPORTO
#
# The following exporto-methods are used for writing the corresponding information
# into a FHIR resource. These exporto-methods may be used for CodeSystem
# and ValueSet resources alike.
#
####################################################################################

def exporto(self, globals, fhir_resource):
    """Write information to a FHIR resource (CodeSystem or ValueSet) that is independent
    of the resource type.

    self -- Object holding the information that should be written to the FHIR resource.

    globals -- Dictionary implementing the calling module namespace.

    fhir_resource -- The FHIR resource the information will be written to.
    """

    if tmp := self.get_id():
        fhir_resource.set_id(globals.get('idSub')(value=tmp))

    # NOT SUPPORTED CodeSystem.meta or ValueSet.meta in general
    # but a part is supported by exporto_profiles()

    if tmp := self.get_implicitrules():
        fhir_resource.set_implicitRules(globals.get('uriSub')(value=tmp))

    if tmp := self.get_language():
        fhir_resource.set_language(globals.get('codeSub')(value=tmp))

    # NOT SUPPORTED CodeSystem.text or ValueSet.text

    # NOT SUPPORTED CodeSystem.contained or ValueSet.contained

    # NOT SUPPORTED CodeSystem.extension or ValueSet.extension

    # NOT SUPPORTED CodeSystem.modifierExtension or ValueSet.modifierExtension

    if tmp := self.get_url():
        fhir_resource.set_url(globals.get('uriSub')(value=tmp))

    if tmp := self.get_identifier():
        for one_identifier in tmp:
            the_identifier = globals.get('IdentifierSub')()

            # As only urn:oid: is supported the use will set to a fixed value
            the_identifier.set_use(globals.get('IdentifierUseSub')(value='official'))

            # NOT SUPPORTED the_identifier.set_type()

            # As only urn:oid: is supported the system will set to a fixed value
            the_identifier.set_system(globals.get('uriSub')(value='urn:ietf:rfc:3986'))

            # currently only urn:oid: supported
            the_identifier.set_value(globals.get('stringSub')(value='urn:oid:'+one_identifier))

            # NOT SUPPORTED the_identifier.set_period()

            # NOT SUPPORTED the_identifier.set_assigner()

            if hasattr(fhir_resource, "add_identifier"):
                fhir_resource.add_identifier(the_identifier)
            elif not fhir_resource.get_identifier():
                # ConceptMap.identifier has the cardinality 0..1 in FHIR R4, so only the first identifier can be written
                fhir_resource.set_identifier(the_identifier)

    if tmp := self.get_version():
        fhir_resource.set_version(globals.get('stringSub')(value=tmp))

    if tmp := self.get_name():
        fhir_resource.set_name(globals.get('stringSub')(value=tmp))

    if tmp := self.get_title():
        fhir_resource.set_title(globals.get('stringSub')(value=tmp))

    if tmp := self.get_status():
        fhir_resource.set_status(globals.get('PublicationStatusSub')(value=tmp))

    if (tmp := self.get_experimental()) is not None:
        bool_value = pcam.parse_boolean(tmp, "experimental")
        fhir_resource.set_experimental(globals.get('booleanSub')(value=bool_value))

    if tmp := self.get_date():
        fhir_resource.set_date(globals.get('dateTimeSub')(value=tmp))

    if tmp := self.get_publisher():
        fhir_resource.set_publisher(globals.get('stringSub')(value=tmp))
    # for the case, that there is no publisher but one or many contacts available, put in a default value
    elif (tmp := self.get_contact()) and len(tmp) > 0:
        fhir_resource.set_publisher(globals.get('stringSub')(value="see"))

    if tmp := self.get_contact():
        contact_list = tmp
        for one_contact in contact_list:
            the_contact = globals.get('ContactDetailSub')()

            if tmpConctactName := one_contact.name:
                the_contact.set_name(globals.get('stringSub')(value=tmpConctactName))

            if tmp := one_contact.telecom:
                contact_point_list = tmp
                for one_contact_point in contact_point_list:
                    the_contact_point = globals.get('ContactPointSub')()

                    if tmp := one_contact_point.system:
                        the_contact_point.set_system(globals.get('ContactPointSystemSub')(value=tmp.value))

                    if tmp := one_contact_point.value:
                        the_contact_point.set_value(globals.get('stringSub')(value=tmp))
                        # for the case, that there is no name in the contact but one or many telecom available, use first telecom value element as name
                        if not tmpConctactName:
                            the_contact.set_name(globals.get('stringSub')(value=tmp))
                            tmpConctactName = tmp

                    if tmp := one_contact_point.use:
                        the_contact_point.set_use(globals.get('ContactPointUseSub')(value=tmp.value))

                    if tmp := one_contact_point.rank:
                        the_contact_point.set_rank(globals.get('positiveIntSub')(value=tmp))

                    # both are read before the check, as "or" skips the second walrus assignment if the first one is set
                    period_start = one_contact_point.period_start
                    period_end = one_contact_point.period_end
                    if period_start or period_end:
                        the_period = globals.get('PeriodSub')()

                        if period_start:
                            the_period.set_start(globals.get('dateTimeSub')(value=period_start))

                        if period_end:
                            the_period.set_end(globals.get('dateTimeSub')(value=period_end))

                        the_contact_point.set_period(the_period)

                    the_contact.add_telecom(the_contact_point)

            fhir_resource.add_contact(the_contact)

    if tmp := self.get_description():
        fhir_resource.set_description(globals.get('markdownSub')(value=tmp))

    for one_usecontext in as_string_list(self.get_usecontext()):
        fhir_resource.add_useContext(exporto_usecontext(globals, pcam.UsageContext.from_string(one_usecontext)))

    for one_jurisdiction in as_string_list(self.get_jurisdiction()):
        fhir_resource.add_jurisdiction(exporto_codeable_concept(globals, pcam.CodeableConcept.from_string(one_jurisdiction, "jurisdiction")))

    if tmp := self.get_purpose():
        fhir_resource.set_purpose(globals.get('markdownSub')(value=tmp))

    if tmp := self.get_copyright():
        fhir_resource.set_copyright(globals.get('markdownSub')(value=tmp))

    for name, value in self.get_resource_extension().items():
        extension_class = get_easy_extension(name, of_resource=True)
        if self.get_resource() in extension_class.context:
            the_extension = globals.get('ExtensionSub')(url=extension_class.extension_canonical)
            extension_class.to_fhir(globals, the_extension, value)
            fhir_resource.add_extension(the_extension)

def exporto_profiles(self, globals, fhir_resource):
    # CodeSystem.meta.profile or ValueSet.meta.profile
    one_profile_list = []
    the_profile_list = []
    if one_profile_list := self.get_profiles():
        for one_profile in one_profile_list:
            the_profile_list.append(globals.get('canonicalSub')(value=one_profile))
    # make sure that profiles corresponding to activated and used extension are exported for sure
    for activated_extension in self.activated_extension_dict:
        if activated_extension in self.applied_extension_list:
            # retrieve python module and class
            module_class_list = self.activated_extension_dict[activated_extension]
            # not all extensions have a designated class
            if module_class_list:
                # import corresponding module and retrieve the class for the extension
                extension_module = __import__(module_class_list[0])
                extension_class = getattr(extension_module, module_class_list[1])
                # export profile's canonical if it has not yet been exported
                if hasattr(extension_class, "profile_canonical") and extension_class.profile_canonical not in one_profile_list:
                    the_profile_list.append(globals.get('canonicalSub')(value=extension_class.profile_canonical))

    # add the profiles if any
    if the_profile_list:
        fhir_resource.set_meta(globals.get('MetaSub')(profile=the_profile_list))

def exporto_concept_designation(globals, designation_class, designation_list):
    """Transform list of pcam.ConceptDesignations to list of CodeSystem_Designations or ValueSet_Designations depending on designation_class.

    globals -- Dictionary implementing the calling module namespace.

    designation_class -- Either CodeSystem_Designation or ValueSet_Designation.

    designation_list -- list of pcam.ConceptDesignations
    """
    the_designation_list = []

    for one_designation in designation_list:
        the_designation = designation_class()

        if tmp := one_designation.language:
            the_designation.set_language(globals.get('codeSub')(value=tmp))

        if (one_use := one_designation.use) and one_use.code:
            the_use = globals.get('CodingSub')()

            if tmp := one_use.codesystem:
                the_use.set_system(globals.get('uriSub')(value=tmp))

            if tmp := one_use.version:
                the_use.set_version(globals.get('stringSub')(value=tmp))

            if tmp := one_use.code:
                the_use.set_code(globals.get('codeSub')(value=tmp))

            if tmp := one_use.display:
                the_use.set_display(globals.get('stringSub')(value=tmp))

            if tmp := one_use.userSelected:
                the_use.set_userSelected(globals.get('booleanSub')(value=tmp))

            the_designation.set_use(the_use)

        if tmp := one_designation.value:
            the_designation.set_value(globals.get('stringSub')(value=tmp))

        the_designation_list.append(the_designation)

    return the_designation_list

def as_string_list(value):
    """Return the given value as list of strings without empty entries. Some formats return a single string instead of a list (e.g. ClaML)."""
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return [one_value for one_value in value if one_value]

def exporto_coding(globals, coding):
    """Transform a pcam.Coding to a FHIR Coding.

    globals -- Dictionary implementing the calling module namespace.

    coding -- pcam.Coding
    """
    the_coding = globals.get('CodingSub')()

    if tmp := coding.codesystem:
        the_coding.set_system(globals.get('uriSub')(value=tmp))

    if tmp := coding.version:
        the_coding.set_version(globals.get('stringSub')(value=tmp))

    if tmp := coding.code:
        the_coding.set_code(globals.get('codeSub')(value=tmp))

    if tmp := coding.display:
        the_coding.set_display(globals.get('stringSub')(value=tmp))

    if tmp := coding.userSelected:
        the_coding.set_userSelected(globals.get('booleanSub')(value=pcam.parse_boolean(tmp, "userSelected")))

    return the_coding

def exporto_codeable_concept(globals, codeable_concept):
    """Transform a pcam.CodeableConcept to a FHIR CodeableConcept.

    globals -- Dictionary implementing the calling module namespace.

    codeable_concept -- pcam.CodeableConcept
    """
    the_codeable_concept = globals.get('CodeableConceptSub')()

    for one_coding in codeable_concept.coding:
        the_codeable_concept.add_coding(exporto_coding(globals, one_coding))

    if tmp := codeable_concept.text:
        the_codeable_concept.set_text(globals.get('stringSub')(value=tmp))

    return the_codeable_concept

def exporto_usecontext(globals, usecontext):
    """Transform a pcam.UsageContext to a FHIR UsageContext, only the type CodeableConcept is supported.

    globals -- Dictionary implementing the calling module namespace.

    usecontext -- pcam.UsageContext
    """
    the_usecontext = globals.get('UsageContextSub')()
    the_usecontext.set_code(exporto_coding(globals, usecontext.code))
    the_usecontext.set_valueCodeableConcept(exporto_codeable_concept(globals, usecontext.value))
    return the_usecontext

def parse_extension(pcam_target, fhir_source, delete_extensions_in_target_with_same_urls=False):
    """Retrieve all extensions from the fhir_source and store them in the pcam_target.
    Open question: can the same extension (same url) be used on one fhir_source more than once (with differing values)?
    Attention: The pcam_target might collect extensions of different fhir_source elements. Beware, that currently only one value per extension url will be stored!

    pcam_target -- the object according to pcam that will store all extensions read from the fhir_source.

    fhir_source -- the element from the FHIR resource whose extensions are being retrieved.
    """

    # depends on where this method is used
    if not hasattr(pcam_target, 'extension'):
        pcam_target.extension = []

    if extension := fhir_source.get_extension():
        for one_extension in extension:
            if one_url := one_extension.get_url():

                if delete_extensions_in_target_with_same_urls:
                    pcam_target.extension = [item for item in pcam_target.extension if item.url != one_url]

                the_extension = pcam.Extension()
                the_extension.url = one_url

                if one_value := one_extension.get_valueOid(): #TODO support of further types
                    the_extension.value = one_value.get_value()
                    # if source file is XML 'Sub' classes will be used. In case of JSON, however, the datatypes will be used directly (without 'Sub')
                    the_extension.type = pcam.ExtensionType(pcam.first_char_to_lower(tmp if 'Sub' not in (tmp := type(one_value).__name__) else tmp.replace('Sub', '')))
                elif one_value := one_extension.get_valueInteger():
                    the_extension.value = int(one_value.get_value())
                    # if source file is XML 'Sub' classes will be used. In case of JSON, however, the datatypes will be used directly (without 'Sub')
                    the_extension.type = pcam.ExtensionType(pcam.first_char_to_lower(tmp if 'Sub' not in (tmp := type(one_value).__name__) else tmp.replace('Sub', '')))
                elif one_value := one_extension.get_valueCoding():
                    the_coding = pcam.Coding()
                    if tmp := one_value.get_system(): the_coding.codesystem = tmp.get_value()
                    if tmp := one_value.get_version(): the_coding.version = tmp.get_value()
                    if tmp := one_value.get_code(): the_coding.code= tmp.get_value()
                    if tmp := one_value.get_display(): the_coding.display = tmp.get_value()
                    if tmp := one_value.get_userSelected(): the_coding.userSelected = tmp.get_value()
                    the_extension.value = the_coding
                    # if source file is XML 'Sub' classes will be used. In case of JSON, however, the datatypes will be used directly (without 'Sub')
                    the_extension.type = pcam.ExtensionType(tmp if 'Sub' not in (tmp := type(one_value).__name__) else tmp.replace('Sub', ''))
                else:
                    # other types are not supported
                    continue

                pcam_target.extension.append(the_extension)

def exporto_extension(globals, fhir_target, pcam_source, extension_url, is_expansion=False):
    """Write the extension with the given extenstion_url from the pcam_source to the fhir_target.

    fhir_target -- the element from the FHIR resource where the extension will be written to.

    pcam_source -- the object whose extension according to the extension_url will be written to the fhir_target.

    extension_url -- identification of the extension to be written.

    is_expansion -- default false -- if the export of the extension is used for an expansion
    """
    if hasattr(pcam_source, 'extension'):
        for one_extension in pcam_source.extension:
            if one_extension.url == extension_url:
                the_extension = globals.get('ExtensionSub')(url=one_extension.url)

                if (value := one_extension.value) and (value_type := one_extension.type):
                    if value_type == pcam.ExtensionType.coding:
                        # the if else inside of params are checking, if ther string value is empty, else there would be e.g. <version/> elements
                        the_extension.set_valueCoding(globals.get('CodingSub')(
                                system=globals.get('urlSub')(value=value.codesystem) if value.codesystem else None,
                                version=globals.get('stringSub')(value=value.version) if value.version else None,
                                code=globals.get('codeSub')(value=value.code) if value.code else None,
                                display=globals.get('stringSub')(value=value.display) if value.display else None,
                                userSelected=globals.get('booleanSub')(value=value.userSelected) if value.userSelected else None))
                    else:
                        # determine class name (e.g. string -> stringSub)
                        value_type_class_name = value_type.value + 'Sub'
                        # determine proper setter method name (e.g. set_valueString)
                        setter_name = 'set_value' + pcam.first_char_to_upper(value_type.value)

                        # check if the_property has got a setter according to setter_name
                        #       if this module has got a datatype (i.e. class definition) according to value_type_class_name
                        if hasattr(the_extension, setter_name) and globals.get(value_type_class_name):
                            # for setter_name = 'set_valueString' and value_type_class_anme = 'stringSub' the following
                            # line could be rewritten as:
                            #
                            # the_property.set_valueString(stringSub(value=tmp))
                            getattr(the_extension, setter_name)(globals.get(value_type_class_name)(value=value))

                fhir_target.add_extension(the_extension)
                if not is_expansion and hasattr(pcam_source, "same_code_and_same_system"):
                    for same_concept in pcam_source.same_code_and_same_system:
                        for extension in same_concept.extension:
                            if extension.url == extension_url:
                                extensionValueModule, extensionValueClass = extensions_dict[extension.url]
                                extModule = __import__(extensionValueModule)
                                extClass = getattr(extModule, extensionValueClass)
                                if extClass.allow_export_multiple:
                                    exporto_extension(globals, fhir_target, same_concept, extension_url)
                # return true and break the loop once the extension has been written to the fhir_target
                return True
        # return false in case the extension with the given extension_url was not written to the fhir_target
        return False
    # in case no extensions could be written at all
    return False

def exporto_extensions(globals, fhir_target, pcam_source, element):
    """Write all extensions of the pcam_source that belong to the element to the fhir_target.

    element -- the element of the fhir_target, e.g. ValueSet.compose.include, see context of the extension classes
    """
    for url in get_extension_urls(pcam_source, element):
        exporto_extension(globals, fhir_target, pcam_source, url, is_expansion=element == "ValueSet.expansion.contains")

class FHIR4CsVsCm:
    """Class serves as entrypoint for properly parsing and writing
    FHIR CodeSystem and ValueSet resources.
    """

    def __init__(self) -> None:
        pass

    # just for calling the outer method (within )
    def parse(filename):
        """Parse given file. Depending on file's name either a CodeSystem
        or ValueSet is expected.

        filename -- Name of the file to be parsed.
        """
        if 'CodeSystem-' in filename:
            fhir_res = f4cs.parse(filename)
            return fhir_res
        elif 'ValueSet-' in filename:
            fhir_res = f4vs.parse(filename)
            return fhir_res
        elif 'ConceptMap-' in filename:
            fhir_res = f4cm.parse(filename)
            return fhir_res
        else:
            sys.exit('Filename does not comply with convention: either "CodeSystem-" or "ValueSet-"')

    def exporto(input, outfile, output_class, args_lang=None, include_hierarchy_extension_4_valueset=False):
        """Exports the given input and writes it to output file.

        input -- Object holding all the information that should be written to the output file.

        outfile -- File the information will be written to.

        output_class -- not required

        args_lang -- NOT SUPPORTED CLI parameter containing default language for resource.

        include_hierarchy_extension_4_valueset -- NOT SUPPORTED If true, extensions within ValueSet.compose will be included for specifying hierarchical ValueSets.
        """
        outfile.write('<?xml version="1.0" ?>\n')

        resource = input.get_resource()
        if resource == 'CodeSystem':
            f4cs.CodeSystem.exporto(input, outfile)
        elif resource == 'ValueSet':
            f4vs.ValueSet.exporto(input, outfile)
        elif resource == 'ConceptMap':
            f4cm.ConceptMap.exporto(input, outfile)

class FHIR4CsVsCmJson():
    """Class serves as entrypoint for properly parsing and writing
    FHIR CodeSystem and ValueSet resources as json.
    """
    def __init__(self) -> None:
        pass

    # just for calling the outer method (within )
    def parse(filename):
        import json
        if 'CodeSystem-' in filename:
            supermod = f4cs.supermod
        elif 'ValueSet-' in filename:
            supermod = f4vs.supermod
        elif 'ConceptMap-' in filename:
            supermod = f4cm.supermod
        else:
            sys.exit('Filename does not comply with convention: either "CodeSystem-" or "ValueSet-"')

        # FHIR JSON is always UTF-8, without an encoding Windows would use cp1252. A byte order mark is accepted.
        with open(filename, 'r', encoding='utf-8-sig') as f:
            return utils.parse_json(supermod, json.load(f))

    def exporto(input, outfile, output_class, args_lang=None, include_hierarchy_extension_4_valueset=False):
        resource = input.get_resource()
        if resource == 'CodeSystem':
            f4cs.CodeSystem.exporto(input, outfile, json=True)
        elif resource == 'ValueSet':
            f4vs.ValueSet.exporto(input, outfile, json=True)
        elif resource == 'ConceptMap':
            f4cm.ConceptMap.exporto(input, outfile, json=True)
        