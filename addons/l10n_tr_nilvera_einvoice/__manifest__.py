{
    'name': 'Türkiye - Nilvera E-Invoice',
    'version': '1.0',
    'category': 'Accounting/Accounting',
    'description': """
For sending and receiving electronic invoices to Nilvera.
    """,
    'depends': ['l10n_tr_nilvera', 'account_edi_ubl_cii'],
    'data': [
        'data/cron.xml',
        'data/ubl_tr_templates.xml',
<<<<<<< bf4159e47d002021be37737c628ad3cf322b995d
||||||| 84e16388016471a914e154daa36e4bb0a737a9a4
        'views/account_journal_dashboard_views.xml',
=======
        'data/res_partner_category_data.xml',
        'views/account_journal_dashboard_views.xml',
>>>>>>> 31e63926b5a7de2bfeda960f6a7b411a40a06482
        'views/account_move_views.xml',
    ],
    'auto_install': ['l10n_tr_nilvera'],
    'author': 'Odoo S.A.',
    'license': 'LGPL-3',
}
