# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import Command
from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install', 'is_tour')
class TestTranslation(HttpCase):

    def single_language_fr_user_fr_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_single_language_fr_user_fr_site', login='admin')

    def single_language_en_user_fr_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_single_language_en_user_fr_site', login='admin')

    def single_language_fr_user_en_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_single_language_fr_user_en_site', login='admin')

    def multi_language_fr_user_fr_en_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_multi_language_fr_user_fr_en_site', login='admin', timeout=250)

    def multi_language_fr_user_en_fr_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_multi_language_fr_user_en_fr_site', login='admin', timeout=250)

    def multi_language_en_user_fr_en_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_multi_language_en_user_fr_en_site', login='admin', timeout=250)

    def multi_language_en_user_en_fr_site(self):
        self.start_tour(self.env['website'].get_client_action_url('/'), 'translation_multi_language_en_user_en_fr_site', login='admin', timeout=250)

    def fr_db(self):
        self.fr_en_db()
        lang_en = self.env.ref('base.lang_en')
        lang_en.active = False

    def fr_en_db(self):
        lang_en = self.env.ref('base.lang_en')
        lang_fr = self.env.ref('base.lang_fr')
        self.env["base.language.install"].create({
            'overwrite': True,
            'lang_ids': [(6, 0, [lang_fr.id])]
        }).lang_install()
        for website in self.env['website'].search([]):
            website.language_ids += lang_fr
            website.default_lang_id = lang_fr
            website.language_ids -= lang_en
        self.env['website'].create({
            'sequence': 1,
            'name': 'Test FR Website',
            'language_ids': [
                Command.link(lang_fr.id),
            ],
            'default_lang_id': lang_fr.id,
        })

        for user in self.env['res.users'].search([]):
            user.lang = lang_fr.code
        for partner in self.env['res.partner'].search([]):
            partner.lang = lang_fr.code
        for user in self.env['res.users'].with_context(active_test=False).search([]):
            user.lang = lang_fr.code

    def en_fr_db(self):
        lang_fr = self.env.ref('base.lang_fr')
        self.env["base.language.install"].create({
            'overwrite': True,
            'lang_ids': [(6, 0, [lang_fr.id])]
        }).lang_install()

    def test_fr_db_fr_site(self):
        self.fr_db()
        self.single_language_fr_user_fr_site()

    def test_fr_en_db_fr_site(self):
        self.fr_en_db()
        self.single_language_fr_user_fr_site()

    def test_fr_en_db_en_site(self):
        self.fr_en_db()
        lang_en = self.env.ref('base.lang_en')
        lang_fr = self.env.ref('base.lang_fr')
        for website in self.env['website'].search([]):
            website.language_ids += lang_en
            website.default_lang_id = lang_en
            website.language_ids -= lang_fr
        self.single_language_fr_user_en_site()

    def test_fr_en_db_fr_en_site(self):
        self.fr_en_db()
        lang_en = self.env.ref('base.lang_en')
        for website in self.env['website'].search([]):
            website.language_ids += lang_en
        self.multi_language_fr_user_fr_en_site()

    def test_fr_en_db_en_fr_site(self):
        self.fr_en_db()
        lang_en = self.env.ref('base.lang_en')
        for website in self.env['website'].search([]):
            website.language_ids += lang_en
            website.default_lang_id = lang_en
        self.multi_language_fr_user_en_fr_site()

    def test_en_fr_db_fr_site(self):
        self.en_fr_db()
        lang_en = self.env.ref('base.lang_en')
        lang_fr = self.env.ref('base.lang_fr')
        self.env["base.language.install"].create({
            'overwrite': True,
            'lang_ids': [(6, 0, [lang_fr.id])]
        }).lang_install()
        for website in self.env['website'].search([]):
            website.language_ids += lang_fr
            website.default_lang_id = lang_fr
            website.language_ids -= lang_en
        self.single_language_en_user_fr_site()

    def test_en_fr_db_fr_en_site(self):
        self.en_fr_db()
        lang_fr = self.env.ref('base.lang_fr')
        for website in self.env['website'].search([]):
            website.language_ids += lang_fr
            website.default_lang_id = lang_fr
        self.multi_language_en_user_fr_en_site()

    def test_en_fr_db_en_fr_site(self):
        self.en_fr_db()
        lang_fr = self.env.ref('base.lang_fr')
        for website in self.env['website'].search([]):
            website.language_ids += lang_fr
        self.multi_language_en_user_en_fr_site()
