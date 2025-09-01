from odoo import models, api


class AccountJournal(models.Model):
    _inherit = 'account.journal'

<<<<<<< 1194b43e339a2c3c9a47277d5647c64ac18e2c28
    @api.depends('is_nilvera_journal', 'l10n_tr_nilvera_api_key', 'type')
    def _compute_show_fetch_in_einvoices_button(self):
        # EXTENDS 'account'
        super()._compute_show_fetch_in_einvoices_button()
        self.filtered(
            lambda j: j.is_nilvera_journal and
                      j.l10n_tr_nilvera_api_key and
                      j.type == 'purchase'
        ).show_fetch_in_einvoices_button = True

    @api.depends('l10n_tr_nilvera_api_key', 'type')
    def _compute_show_refresh_out_einvoices_status_button(self):
        # EXTENDS 'account'
        super()._compute_show_refresh_out_einvoices_status_button()
        self.filtered(
            lambda j: j.l10n_tr_nilvera_api_key and
                      j.type == 'sale'
        ).show_refresh_out_einvoices_status_button = True

    def button_fetch_in_einvoices(self):
        # EXTENDS 'account'
        super().button_fetch_in_einvoices()
        self.env['account.move']._l10n_tr_nilvera_get_documents()
||||||| 21ee747099921d1a01596142555b7053b21ae511
    def l10n_tr_nilvera_get_documents(self):
        self.env['account.move']._l10n_tr_nilvera_get_documents()
=======
    def l10n_tr_nilvera_get_documents(self):
        """ Fetches bills from Nilvera."""
        self.env['account.move']._cron_nilvera_get_new_einvoice_purchase_documents()
>>>>>>> 1a112df8d04424c9f6e96aaf1570133fc37abb25

<<<<<<< 1194b43e339a2c3c9a47277d5647c64ac18e2c28
    def button_refresh_out_einvoices_status(self):
        # EXTENDS 'account'
        """ Gets the status from Nilvera for all processing invoices in this journal. """
        super().button_refresh_out_einvoices_status()
||||||| 21ee747099921d1a01596142555b7053b21ae511
    def l10n_tr_nilvera_get_message_status(self):
        """ Gets the status from Nilvera for all processing invoices in this journal. """
=======
    def l10n_tr_nilvera_get_message_status(self):
        """Gets the status from Nilvera for all processing invoices in
        this journal and fetches E-Invoice, & E-Archive invoices from nilvera
        """
>>>>>>> 1a112df8d04424c9f6e96aaf1570133fc37abb25
        invoices_to_update = self.env['account.move'].search([
            ('journal_id', '=', self.id),
            ('l10n_tr_nilvera_send_status', 'in', ['waiting', 'sent']),
        ])
        invoices_to_update._l10n_tr_nilvera_get_submitted_document_status()
        self.env['account.move']._cron_nilvera_get_new_einvoice_sale_documents()
        self.env['account.move']._cron_nilvera_get_new_earchive_sale_documents()
