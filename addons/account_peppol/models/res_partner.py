# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
import re
import requests
from lxml import etree
from markupsafe import Markup
from hashlib import md5
from urllib import parse

from odoo import api, fields, models
from odoo.addons.account_peppol.tools.demo_utils import handle_demo
from odoo.addons.account.models.company import PEPPOL_LIST

TIMEOUT = 10
_logger = logging.getLogger(__name__)

PEPPOL_DOCUMENT_TYPE_IDENTIFIER_REGEX = re.compile(r'^(?P<scheme>busdox-docid-qns|peppol-doctype-wildcard)::(?P<xmlns>.*)::(?P<ubl_document_type>.*)##(?P<customization_id>.*)::(?P<ubl_version>.*)$')


class ResPartner(models.Model):
    _inherit = 'res.partner'

    invoice_sending_method = fields.Selection(
        selection_add=[('peppol', 'by Peppol')],
    )
    peppol_eas = fields.Selection(selection_add=[('odemo', 'Odoo Demo ID')])  # Not a real EAS, used for demonstration.
    available_peppol_sending_methods = fields.Json(compute='_compute_available_peppol_sending_methods')
    available_peppol_edi_formats = fields.Json(compute='_compute_available_peppol_edi_formats')
    peppol_verification_state = fields.Selection(
        selection=[
            ('not_verified', 'Not verified yet'),
            ('not_valid', 'Not on Peppol'),  # does not exist on Peppol at all
            ('not_valid_format', 'Cannot receive this format'),  # registered on Peppol but cannot receive the selected document type
            ('valid', 'Valid'),
        ],
        string='Peppol endpoint verification',
        company_dependent=True,
    )

    # -------------------------------------------------------------------------
    # COMPUTE METHODS
    # -------------------------------------------------------------------------

    @api.depends_context('company')
    @api.depends('company_id')
    def _compute_available_peppol_sending_methods(self):
        methods = dict(self._fields['invoice_sending_method'].selection)
        if self.env.company.country_code not in PEPPOL_LIST:
            methods.pop('peppol')
        self.available_peppol_sending_methods = list(methods)

    @api.depends_context('company')
    @api.depends('invoice_sending_method')
    def _compute_available_peppol_edi_formats(self):
        for partner in self:
            if partner.invoice_sending_method == 'peppol':
                partner.available_peppol_edi_formats = self._get_peppol_formats()
            else:
                partner.available_peppol_edi_formats = list(dict(self._fields['invoice_edi_format'].selection))

    def _compute_available_peppol_eas(self):
        # EXTENDS 'account_edi_ubl_cii'
        super()._compute_available_peppol_eas()
        eas_codes = set(self[:1].available_peppol_eas)
        if self.env.company._get_peppol_edi_mode() != 'demo' and 'odemo' in eas_codes:
            eas_codes.remove('odemo')
            self.available_peppol_eas = list(eas_codes)

    # -------------------------------------------------------------------------
    # HELPERS
    # -------------------------------------------------------------------------

    def _log_verification_state_update(self, company, old_value, new_value):
        # log the update of the peppol verification state
        # we do this instead of regular tracking because of the customized message
        # and because we want to log the change for every company in the db
        if old_value == new_value:
            return

        peppol_verification_state_field = self._fields['peppol_verification_state']
        selection_values = dict(peppol_verification_state_field.selection)
        old_label = selection_values[old_value] if old_value else False  # get translated labels
        new_label = selection_values[new_value] if new_value else False

        body = Markup("""
            <ul>
                <li>
                    <span class='o-mail-Message-trackingOld me-1 px-1 text-muted fw-bold'>{old}</span>
                    <i class='o-mail-Message-trackingSeparator fa fa-long-arrow-right mx-1 text-600'/>
                    <span class='o-mail-Message-trackingNew me-1 fw-bold text-info'>{new}</span>
                    <span class='o-mail-Message-trackingField ms-1 fst-italic text-muted'>({field})</span>
                    <span class='o-mail-Message-trackingCompany ms-1 fst-italic text-muted'>({company})</span>
                </li>
            </ul>
        """).format(
            old=old_label,
            new=new_label,
            field=peppol_verification_state_field.string,
            company=company.display_name,
        )
        self._message_log(body=body)

    # -------------------------------------------------------------------------
    # Helpers: Peppol participants
    # See SMP specification, section 5
    # https://docs.peppol.eu/edelivery/smp/Peppol-EDN-Service-Metadata-Publishing-1.4.0-2025-02-06.pdf
    # -------------------------------------------------------------------------

    @api.model
    def _get_peppol_participant_id(self, peppol_eas, peppol_endpoint):
        """ Construct a Participant ID from EAS and endpoint. """
        return f"{peppol_eas}:{peppol_endpoint}".lower()

    @api.model
    @handle_demo
    def _get_peppol_participant_service_group_response(self, peppol_participant_id):
        """ Given a Peppol participant ID, query the SMP to obtain the ServiceGroup XML response.
        The ServiceGroup contains the list of document types that the participant can receive.
        """
        hash_participant = md5(peppol_participant_id.lower().encode()).hexdigest()
        endpoint_participant = parse.quote_plus(f"iso6523-actorid-upis::{peppol_participant_id}")
        edi_mode = self.env.company._get_peppol_edi_mode()
        sml_zone = 'acc.edelivery' if edi_mode == 'test' else 'edelivery'
        smp_url = f"http://B-{hash_participant}.iso6523-actorid-upis.{sml_zone}.tech.ec.europa.eu/{endpoint_participant}"

        try:
            response = requests.get(smp_url, timeout=TIMEOUT)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            _logger.debug(e)
            return None

        service_group_response = etree.fromstring(response.content)

        # The SMP should return the queried participant ID in the ParticipantIdentifier field.
        if peppol_participant_id != service_group_response.findtext('{*}ParticipantIdentifier'):
            _logger.warning("SMP response at %s contained an inconsistent ParticipantIdentifier, ignoring.", smp_url)
            return None

        return service_group_response

    @api.model
    @handle_demo
    def _check_peppol_participant_is_valid(self, service_group_response):
        """ Check whether a Peppol participant for which a ServiceGroup response was obtained
        is actually a valid participant.

        For example, all Belgian companies are pre-registered on hermes-belgium, so they will
        technically have an existing SMP url but they are not real Peppol participants.
        """
        service_metadata = service_group_response.find('.//{*}ServiceMetadataReference')
        service_href = ''
        if service_metadata is not None:
            service_href = service_metadata.attrib.get('href', '')

        # all Belgian companies are pre-registered on hermes-belgium, so they will
        # technically have an existing SMP url but they are not real Peppol participants
        return 'hermes-belgium' not in service_href

    # -------------------------------------------------------------------------
    # Helpers: Peppol document types
    # See Policy for use of identifiers section 5.1
    # https://docs.peppol.eu/edelivery/policies/PEPPOL-EDN-Policy-for-use-of-identifiers-4.3.0-2024-10-03.pdf
    # -------------------------------------------------------------------------

    @api.model
    def _get_peppol_accepted_document_types(self, service_group_response):
        """ From a Peppol ServiceGroup XML, extract the list of Peppol Document Type Identifiers
        that the participant can receive.
        """
        service_references = service_group_response.findall(
            '{*}ServiceMetadataReferenceCollection/{*}ServiceMetadataReference'
        )

        accepted_document_types = {}
        for service in service_references:
            url = parse.unquote_plus(service.attrib.get('href', ''))
            document_type = url.rpartition('/')[2]

            accepted_document_types[document_type] = {
                'url': url,
            }

        return accepted_document_types

    @api.model
    @handle_demo
    def _get_best_accepted_document_type(self, document_type_to_check, document_types_to_match):
        """ Given a Peppol Document Type Identifier to check,
        and a list of Peppol Document Type Identifiers to match against,
        return the best matching Peppol Document Type Identifier,
        according to the rules set out in the Policy for use of identifiers, section 5.1.2.2.
        """
        best_match = None
        best_match_score = 0
        for document_type in document_types_to_match:
            match = self._is_peppol_document_type_match(document_type_to_check, document_type)
            if match:
                if match['is_exact_match']:
                    return document_type
                elif match['num_matched_parts'] > best_match_score:
                    best_match = document_type
                    best_match_score = match['num_matched_parts']
        return best_match

    @api.model
    def _parse_peppol_document_type(self, document_type):
        """ Decompose a Peppol Document Type Identifer into its components:
        - scheme: busdox-docid-qns or peppol-doctype-wildcard
        - xmlns: the XML namespace of the document type
        - ubl_document_type: the UBL document type (e.g. Invoice or CreditNote)
        - customization_id: the customization ID of the document type
        - ubl_version: the UBL version of the document type (e.g. 2.1)
        """
        match = PEPPOL_DOCUMENT_TYPE_IDENTIFIER_REGEX.match(document_type)
        if match is None:
            _logger.debug("Invalid Peppol document type identifier: %s", document_type)
            return None
        return match.groupdict()

    @api.model
    def _is_peppol_document_type_match(self, document_type_to_check, document_type_to_match):
        """ Check if a first given Peppol Document Type Identifier matches the second given identifier.
        This implements the wildcard matching specified in Policy for use of identifiers section 5.1.2
        """
        # Exact matching for busdox-docid-qns and peppol-doctype-wildcard with non-wildcard document types
        if (
            document_type_to_check.startswith('busdox-docid-qns')
            or document_type_to_match.startswith('busdox-docid-qns')
            or document_type_to_match.startswith('peppol-doctype-wildcard') and '*' not in document_type_to_match
        ):
            if document_type_to_check == document_type_to_match:
                return {
                    'is_exact_match': True,
                }
        elif document_type_to_match.startswith('peppol-doctype-wildcard'):
            # Check the scheme, xmlns, ubl_document_type, and ubl_version
            parsed_to_check = self._parse_peppol_document_type(document_type_to_check)
            parsed_to_match = self._parse_peppol_document_type(document_type_to_match)
            if not all(
                parsed_to_check[key] == parsed_to_match[key]
                for key in ['scheme', 'xmlns', 'ubl_document_type', 'ubl_version']
            ):
                return False
            # Check the customization ID, implementing wildcard matching
            num_matched_parts = self._get_customization_id_num_matched_parts(
                parsed_to_check['customization_id'],
                parsed_to_match['customization_id'],
            )
            if num_matched_parts > 0:
                return {
                    'is_exact_match': False,
                    'num_matched_parts': num_matched_parts,
                }

    def _get_customization_id_num_matched_parts(self, customization_id_to_check, customization_id_to_match):
        """ Implements the wildcard matching specification in Policy for use of identifiers section 5.1.2.2
        Returns the number of parts that match between the two customization IDs.
        """
        num_matched_parts = 0
        is_wildcard = False
        for part_to_check, part_to_match in zip(customization_id_to_check.split('@'), customization_id_to_match.split('@')):
            if part_to_match.endswith('*'):
                part_to_match = part_to_match[:-1]
                is_wildcard = True
            if part_to_match != part_to_check:
                break
            num_matched_parts += 1
            if is_wildcard:
                break
        return num_matched_parts

    @api.model
    def _construct_peppol_document_type(self, scheme, xmlns, ubl_document_type, customization_id, ubl_version):
        """ Construct a Peppol Document Type Identifier from its components. """
        return f"{scheme}::{xmlns}::{ubl_document_type}##{customization_id}::{ubl_version}"

    def _get_peppol_document_type_identifier(self, ubl_cii_format, is_credit_note=False, is_self_billed=False):
        xmlns = self.env['account.edi.xml.ubl_21']._get_document_nsmap({
            'is_self_billed': is_self_billed,
            'document_type': 'credit_note' if is_credit_note else 'invoice',
        })[None]

        ubl_document_type = 'CreditNote' if is_credit_note else 'Invoice'

        edi_builder = self._get_edi_builder(ubl_cii_format)
        customization_id = edi_builder._get_customization_id(is_self_billed=is_self_billed)

        return self._construct_peppol_document_type(
            scheme='busdox-docid-qns',
            xmlns=xmlns,
            ubl_document_type=ubl_document_type,
            customization_id=customization_id,
            ubl_version='2.1',
        )

    def _update_peppol_state_per_company(self, vals=None):
        partners = self.env['res.partner']
        if vals is None:
            partners = self.filtered(lambda p: all([p.peppol_eas, p.peppol_endpoint, p.is_ubl_format, p.country_code in PEPPOL_LIST]))
        elif {'peppol_eas', 'peppol_endpoint', 'invoice_edi_format'}.intersection(vals.keys()):
            partners = self.filtered(lambda p: p.country_code in PEPPOL_LIST)

        all_companies = None
        for partner in partners.sudo():
            if partner.company_id:
                partner.button_account_peppol_check_partner_endpoint(company=partner.company_id)
                continue

            if all_companies is None:
                # We only check it for companies that are actually using Peppol.
                can_send = self.env['account_edi_proxy_client.user']._get_can_send_domain()
                all_companies = self.env['res.company'].sudo().search([
                    ('account_peppol_proxy_state', 'in', can_send),
                ])

            for company in all_companies:
                partner.button_account_peppol_check_partner_endpoint(company=company)

    # -------------------------------------------------------------------------
    # LOW-LEVEL METHODS
    # -------------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        if res:
            res._update_peppol_state_per_company()
        return res

    # -------------------------------------------------------------------------
    # BUSINESS ACTIONS
    # -------------------------------------------------------------------------

    def button_account_peppol_check_partner_endpoint(self, company=None):
        """ A basic check for whether a participant is reachable at the given
        Peppol participant ID - peppol_eas:peppol_endpoint (ex: '9999:test')
        The SML (Service Metadata Locator) assigns a DNS name to each peppol participant.
        This DNS name resolves into the SMP (Service Metadata Publisher) of the participant.
        The DNS address is of the following form:
        - "http://B-" + hexstring(md5(lowercase(ID-VALUE))) + "." + ID-SCHEME + "." + SML-ZONE-NAME + "/" + url_encoded(ID-SCHEME + "::" + ID-VALUE)
        (ref:https://peppol.helger.com/public/locale-en_US/menuitem-docs-doc-exchange)
        """
        self.ensure_one()
        if not company:
            company = self.env.company

        self_partner = self.with_company(company)
        old_value = self_partner.peppol_verification_state
        new_value = self._get_peppol_verification_state(
            self.peppol_endpoint,
            self.peppol_eas,
            self_partner._get_peppol_edi_format(),
        )

        if old_value != new_value:
            self_partner.peppol_verification_state = new_value
            self._log_verification_state_update(company, old_value, self_partner.peppol_verification_state)
        return False

    @api.model
    @handle_demo
    def _get_peppol_verification_state(self, peppol_endpoint, peppol_eas, invoice_edi_format):
        if not (peppol_eas and peppol_endpoint) or invoice_edi_format not in self._get_peppol_formats():
            return 'not_verified'

        participant_id = self._get_peppol_participant_id(peppol_eas, peppol_endpoint)
        service_group_response = self._get_peppol_participant_service_group_response(participant_id)
        if service_group_response is None:
            return 'not_valid'
        else:
            is_participant_on_network = self._check_peppol_participant_is_valid(service_group_response)
            if is_participant_on_network:
                accepted_document_types = self._get_peppol_accepted_document_types(service_group_response)
                # Just check that the participant is able to receive Invoice documents
                document_type_to_check = self._get_peppol_document_type_identifier(invoice_edi_format, is_credit_note=False, is_self_billed=False)
                best_accepted_document_type = self._get_best_accepted_document_type(document_type_to_check, accepted_document_types)
                if best_accepted_document_type:
                    return 'valid'
                else:
                    return 'not_valid_format'
            else:
                return 'not_valid'

    def _get_frontend_writable_fields(self):
        frontend_writable_fields = super()._get_frontend_writable_fields()
        frontend_writable_fields.update({'peppol_eas', 'peppol_endpoint'})

        return frontend_writable_fields
