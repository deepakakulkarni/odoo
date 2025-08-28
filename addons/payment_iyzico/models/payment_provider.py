# Part of Odoo. See LICENSE file for full copyright and licensing details.

import base64
import hashlib
import hmac
import json
import random
import string

from werkzeug import urls

from odoo import fields, models

from odoo.addons.payment_iyzico import const


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(
        selection_add=[('iyzico', "Iyzico")], ondelete={'iyzico': 'set default'}
    )
    iyzico_key_id = fields.Char(
        string="Iyzico Key Id",
        help="The key solely used to identify the account with Iyzico.",
        required_if_provider='iyzico',
    )
    iyzico_key_secret = fields.Char(
        string="Iyzico Key Secret",
        required_if_provider='iyzico',
        groups='base.group_system',
    )

    # === COMPUTE METHODS === #

    def _get_supported_currencies(self):
        """Override of `payment` to return the supported currencies. """
        supported_currencies = super()._get_supported_currencies()
        if self.code == 'iyzico':
            supported_currencies = supported_currencies.filtered(
                lambda c: c.name in const.SUPPORTED_CURRENCIES
            )
        return supported_currencies

    # === CRUD METHODS === #

    def _get_default_payment_method_codes(self):
        """Override of `payment` to return the default payment method codes. """
        self.ensure_one()
        if self.code != 'iyzico':
            return super()._get_default_payment_method_codes()
        return const.DEFAULT_PAYMENT_METHOD_CODES

    # === REQUEST HELPERS === #

    def _build_request_url(self, endpoint, **kwargs):
        if self.code != 'iyzico':
            return super()._build_request_url(endpoint, **kwargs)

        if self.state == 'enabled':
            api_url = 'https://api.iyzipay.com'
        else:
            api_url = 'https://sandbox-api.iyzipay.com'

        return urls.url_join(api_url, endpoint)

    def _build_request_headers(self, method, endpoint, payload, **kwargs):
        if self.code != 'iyzico':
            return super()._build_request_headers(method, endpoint, payload, **kwargs)

        payload_string = json.dumps(payload)
        random_string = self._iyzico_generate_random_string()
        data_string = f'{random_string}/{endpoint}{payload_string}'
        signature = self._iyzico_generate_signature(data_string)
        authorization_params = [
            'apiKey:' + self.iyzico_key_id,
            'randomKey:' + random_string,
            'signature:' + signature
        ]
        # Base64 encoding
        hash_base64 = base64.b64encode('&'.join(authorization_params).encode()).decode()

        return {
            'Authorization': f'IYZWSv2 {hash_base64}',
            'x-iyzi-client-version': 'iyzipay-python-1.0.45',
            'x-iyzi-rnd': random_string,
        }

    @staticmethod
    def _iyzico_generate_random_string(size=8):
        """Generate a random string of ASCII letters and digits of the given size.

        :param int size: Required size of the string.
        :return: Generated string of the given size.
        :rtype: str
        """
        return ''.join(
            random.SystemRandom().choice(string.ascii_letters + string.digits) for _ in range(size)
        )

    def _iyzico_generate_signature(self, data_to_encrypt):
        """Generate siqngature to call Iyzico API or Verify received response.

        :param str data_to_encrypt: Data to generate signature from.
        :return: Hexadecimal string to used as signature.
        :rtype: str
        """
        return hmac.new(
            self.iyzico_key_secret.encode(), msg=data_to_encrypt.encode(), digestmod=hashlib.sha256
        ).hexdigest()

    def _parse_response_error(self, response):
        if self.code != 'iyzico':
            return super()._parse_response_error(response)
        return response.json().get('errorMessage')
