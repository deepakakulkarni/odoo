import json

from odoo import api, fields, models, SUPERUSER_ID, _
from odoo.fields import Datetime

import logging

_logger = logging.getLogger(__name__)


class MailScheduledMessage(models.Model):
    _inherit = 'mail.scheduled.message'

    from_move_send_wizard = fields.Boolean(compute='_compute_from_move_send_wizard')

    # ------------------------------------------------------
    # Compute Methods
    # ------------------------------------------------------

    @api.depends('notification_parameters')
    def _compute_from_move_send_wizard(self):
        for scheduled_message in self:
            notification_parameters = json.loads(scheduled_message.notification_parameters or '{}')
            scheduled_message.from_move_send_wizard = notification_parameters.get('from_move_send_wizard')

    # ------------------------------------------------------
    # Actions
    # ------------------------------------------------------

    def _post_message(self, raise_exception=True):
        # OVERRIDE
        # To handle scheduled messages from account.move.send.wizard specifically
        remained_scheduled_messages = self.env['mail.scheduled.message']

        for scheduled_message in self:
            notification_parameters = json.loads(scheduled_message.notification_parameters or '{}')
            payload = notification_parameters.get('scheduled_send_payload')
            sending_settings_whitelist = self._sending_settings_whitelist()

            if not (payload and scheduled_message.model == 'account.move'):
                remained_scheduled_messages += scheduled_message
                continue

            move_id = self.env['account.move'].browse(scheduled_message.res_id)
            if not move_id:
                scheduled_message.unlink()
                continue

            sending_settings = {
                **{k: v for k, v in payload.items() if k in sending_settings_whitelist},
                'pdf_report': self.env['ir.actions.report'].browse(payload['pdf_report']),
                'mail_template': self.env['mail.template'].browse(payload['mail_template']),
            }
            if payload['sending_methods'] and 'email' in payload['sending_methods']:
                payload_attachments_widget = payload.get('mail_attachments_widget', [])
                attachments_name_from_payload = [d.get('name') for d in payload_attachments_widget]
                manual_attachments_widget_data = [
                    {
                        'id': attachment.id,
                        'name': attachment.name,
                        'mimetype': attachment.mimetype,
                        'placeholder': False,
                        'manual': True,
                    }
                    for attachment in scheduled_message.attachment_ids
                    if attachment.name not in attachments_name_from_payload
                ]
                sending_settings = {
                    **{k: v for k, v in sending_settings.items() if k in sending_settings_whitelist},
                    'mail_partner_ids': scheduled_message.partner_ids.ids,
                    'mail_subject': scheduled_message.subject,
                    'mail_body': scheduled_message.body,
                    'mail_attachments_widget': payload_attachments_widget + manual_attachments_widget_data,
                }

            # The generate and send invoice logic (including any EDI sending methods) with extra manual attachment if any
            attachments = self.env['account.move.send']._generate_and_send_invoices(
                move_id,
                payload.get('allow_fallback_pdf'),
                **{k: v for k, v in sending_settings.items() if k in sending_settings_whitelist},
            )
            if attachments and notification_parameters.get('from_move_send_wizard') and scheduled_message.is_note:
                body = scheduled_message.body.replace('scheduled to send', _('sent'))
                move_id.message_post(
                    subject=scheduled_message.subject,
                    body=body,
                    subtype_xmlid='mail.mt_note',
                )
            scheduled_message.unlink()

        if remained_scheduled_messages:
            super(MailScheduledMessage, remained_scheduled_messages)._post_message(raise_exception)

    # ------------------------------------------------------
    # Business Methods
    # ------------------------------------------------------

    @api.model
    def _sending_settings_whitelist(self):
        """ Sending Settings that can be used when generating and sending invoices.
        """
        return {
            'sending_methods',
            'invoice_edi_format',
            'extra_edis',
            'pdf_report',
            'author_user_id',
            'author_partner_id',
            'mail_template',
            'mail_lang',
            'mail_body',
            'mail_subject',
            'mail_partner_ids',
            'mail_attachments_widget',
            'allow_fallback_pdf',
        }

    @api.model
    def _post_messages_cron(self, limit=50):
        # OVERRIDE
        # To set OdooBot as a author of the messages from account.move.send.wizard
        domain = [('scheduled_date', '<=', fields.Datetime.now())]
        messages = self.search(domain, limit=limit)
        messages_from_move = messages.filtered(lambda m: json.loads(m.notification_parameters or '{}').get('from_move_send_wizard'))
        if messages_from_move:
            _logger.info("Posting %s scheduled messages", len(messages_from_move))
            messages_from_move.with_context(mail_notify_force_send=True).with_user(SUPERUSER_ID)._post_message(raise_exception=False)

        super(MailScheduledMessage, messages - messages_from_move)._post_messages_cron(limit=limit)

    def get_sending_method_and_edi_data(self):
        """ This method used to determine if there any messages already scheduled to send
            with EDI or sending methods other than 'email' for Invoice
            :return: A dict with the following keys:
                - sending_methods: A set of sending methods used in scheduled messages
                - extra_edis:      A set of EDI methods used in scheduled messages
        """
        payloads = []
        sending_methods = set()
        extra_edis = set()

        for scheduled_message in self:
            if scheduled_send_payload := json.loads(scheduled_message.notification_parameters or '{}').get('scheduled_send_payload'):
                payloads.append(scheduled_send_payload)

        for payload in payloads:
            # Exclude 'email' as it is necessary to allow scheduling multiple emails at once
            sending_methods.update(sending_method for sending_method in payload.get('sending_methods', []) if sending_method != 'email')
            extra_edis.update(payload.get('extra_edis', []))

        return {
            'sending_methods': sending_methods,
            'extra_edis': extra_edis,
        }

    def post_log_note_at_unlink(self):
        """ Post a log note on the move when the scheduled messages with "EDI or by Post" methods are cancelled by user. """
        for scheduled_message in self:
            if scheduled_message.is_note and \
                    json.loads(scheduled_message.notification_parameters or '{}').get('from_move_send_wizard'):
                move_id = self.env['account.move'].browse(scheduled_message.res_id)
                user = self.env.user
                create_date = Datetime.context_timestamp(user, Datetime.from_string(scheduled_message.create_date)).strftime('%Y-%m-%d %H:%M:%S')
                now = Datetime.context_timestamp(user, Datetime.now()).strftime('%Y-%m-%d %H:%M:%S')
                replace_body = _('scheduled by %(author)s at %(create_date)s is cancelled by %(current_user)s at %(now)s',
                    author=scheduled_message.author_id.name,
                    create_date=create_date,
                    current_user=user.name,
                    now=now,
                )
                body = scheduled_message.body.replace('is scheduled to send', replace_body)
                move_id.message_post(
                    author_id=scheduled_message.author_id.id,
                    body=body,
                    subtype_xmlid='mail.mt_note',
                )
