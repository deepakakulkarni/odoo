# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.addons.pos_restaurant.tests.test_frontend import TestFrontend
from odoo.tests import tagged
from odoo import Command


@tagged("post_install", "-at_install")
class TestPoSRestaurantLoyalty(TestFrontend):
    def test_change_table_rewards_stay(self):
        """
        Test that make sure that rewards stay on the order when leaving the table
        """
        self.env['loyalty.program'].search([]).write({'active': False})
        self.env['loyalty.program'].create({
            'name': 'My super program',
            'program_type': 'promotion',
            'trigger': 'auto',
            'applies_on': 'current',
            'rule_ids': [Command.create({
                'minimum_qty': 1,
            })],
            'reward_ids': [Command.create({
                'reward_type': 'discount',
                'discount': 10,
                'discount_mode': 'percent',
                'discount_applicability': 'order',
            })],
            'pos_config_ids': [Command.link(self.pos_config.id)],
        })
        self.pos_config.with_user(self.pos_admin).open_ui()
        self.start_tour(
            "/pos/web?config_id=%d" % self.pos_config.id,
            "PosRestaurantRewardStay",
            login="pos_admin",
        )
        order = self.env['pos.order'].search([])
        self.assertEqual(order.currency_id.round(order.amount_total), 1.98)

    def test_coupon_code_stays_set(self):
        """
        Tests that the custom code stays when leaving a table and coming back
        to it after buying a physical gift card and setting a custom code
        """
        self.main_pos_config.with_user(self.pos_user).open_ui()
        LoyaltyProgram = self.env['loyalty.program']
        (LoyaltyProgram.search([])).write({'pos_ok': False})
        self.env.ref('loyalty.gift_card_product_50').write({'active': True})

        program_id = LoyaltyProgram.create_from_template('gift_card')['res_id']
        gift_card_program = LoyaltyProgram.browse(program_id)
        gift_card_program.write({'name': 'Test Gift Card Program'})
        self.start_tour(
            "/pos/web?config_id=%d" % self.pos_config.id,
            "test_coupon_code_stays_set",
            login="pos_admin"
        )
        gift_card = self.env['loyalty.card'].search([('program_id', '=', gift_card_program.id)], limit=1)
        self.assertEqual(gift_card.code, 'Card Name')
