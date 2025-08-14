# Part of Odoo. See LICENSE file for full copyright and licensing details.

from contextlib import nullcontext
from datetime import datetime
import logging

from odoo import api, fields, models, tools
from odoo.http import GeoIP, request, root, STORED_SESSION_BYTES
from odoo.tools import SQL, OrderedSet, str2bool, unique
from odoo.tools.translate import _
from odoo.tools._vendor.useragents import UserAgent
from .res_users import check_identity

_logger = logging.getLogger(__name__)


class ResDeviceLog(models.Model):
    _name = 'res.device.log'
    _description = 'Device Log'
    _rec_names_search = ['user_agent', 'ip_address']

    session_identifier = fields.Char("Session Identifier", required=True, index='btree')
    user_id = fields.Many2one("res.users", required=True, index='btree')
    # Fields that identify a device for a given session (comes from the HTTP request)
    user_agent = fields.Char("User Agent", required=True)
    ip_address = fields.Char("IP Address", required=True)
    fingerprint = fields.Char("Fingerprint", required=True)
    # Fields representing the device's activity
    first_activity = fields.Datetime("First Activity", required=True)
    last_activity = fields.Datetime("Last Activity", required=True, index='btree')

    # Fields whose value is derived from the elements that define the device (more human-readable)
    platform = fields.Char("Platform", compute="_compute_device_info")
    browser = fields.Char("Browser", compute="_compute_device_info")
    browser_version = fields.Char("Browser Version", compute="_compute_device_info")
    browser_language = fields.Char("Browser Language", compute="_compute_device_info")
    device_type = fields.Char("Device Type", compute="_compute_device_info")
    country = fields.Char("Country", compute="_compute_device_info")
    city = fields.Char("City", compute="_compute_device_info")

    revoked = fields.Boolean("Revoked",
                            help="""If True, the session file corresponding to this device
                                    no longer exists on the filesystem.""")

    is_current = fields.Boolean("Current Device", compute="_compute_is_current")
    linked_ip_addresses = fields.Text("Linked IP address", compute="_compute_linked_ip_addresses")

    _composite_idx = models.Index("(user_id, session_identifier, user_agent, last_activity, id) WHERE revoked IS NOT TRUE")
    _revoked_idx = models.Index("(revoked) WHERE revoked IS NOT TRUE")

    @api.depends('user_agent', 'ip_address')
    def _compute_device_info(self):
        user_agent_parser = UserAgent._parser
        mobile_platform = ('android', 'iphone', 'ipad', 'ipod', 'blackberry', 'windows phone', 'webos')
        for device in self:
            platform, browser, browser_version, browser_language = user_agent_parser(device.user_agent or '')
            device.platform = platform or _("Unknown")
            device.browser = browser or _("Unknown")
            device.browser_version = browser_version or _("Unknown")
            device.browser_language = browser_language or _("Unknown")
            device.device_type = 'mobile' if platform in mobile_platform else 'computer'
            geoip = GeoIP(device.ip_address)
            device.country = geoip.get('country_name') or _("Unknown")
            device.city = geoip.get('city') or _("Unknown")

    def _compute_display_name(self):
        for device in self:
            device.display_name = f"{device.platform.capitalize()} {device.browser.capitalize()}"

    def _compute_is_current(self):
        for device in self:
            device.is_current = request and request.session.sid.startswith(device.session_identifier)

    def _compute_linked_ip_addresses(self):
        device_group_map = {}
        for *device_info, ip_array in self.env['res.device.log']._read_group(
            domain=[('session_identifier', 'in', self.mapped('session_identifier'))],
            groupby=['session_identifier', 'user_agent'],
            aggregates=['ip_address:array_agg']
        ):
            device_group_map[tuple(device_info)] = ip_array
        for device in self:
            device.linked_ip_addresses = '\n'.join(
                OrderedSet(device_group_map.get(
                    (device.session_identifier, device.user_agent), []
                ))
            )

    def _order_field_to_sql(self, alias, field_name, direction, nulls, query):
        if field_name == 'is_current' and request:
            return SQL("session_identifier = %s DESC", request.session.sid[:STORED_SESSION_BYTES])
        return super()._order_field_to_sql(alias, field_name, direction, nulls, query)

    @api.model
    def _update_device(self, request):
        """
            Must be called when we want to update the device for the current request.
            Passage through this method must leave a "trace" in the session.

            :param request: Request or WebsocketRequest object
        """
        session = request.session

        if getattr(request, '_has_fingerprint', False):
            fingerprint, is_suspicious_fingerprint = session.update_fingerprint(request)
        else:
            fingerprint = ''
            is_suspicious_fingerprint = None
        trace, is_suspicious_trace = session.update_trace(request)

        is_suspicious = (
                            # If there is at least one suspect, we are certain that it is suspicious.
                            (is_suspicious_fingerprint is True) | (is_suspicious_trace is True)
                        ) or \
                        (
                            # If no one is suspect, we are certain that it is not suspicious.
                            False
                            if ((is_suspicious_fingerprint is False) & (is_suspicious_trace is False))
                            # We do not know whether it is suspicious or not.
                            else None
                        )

        session_identifier = session.sid[:STORED_SESSION_BYTES]
        user_id = session.uid

        (user_agent, ip_address), (first_activity, last_activity) = trace

        # Log suspicious activity
        if is_suspicious_fingerprint:
            if fingerprint:
                _logger.info(
                    "User %d used untrusted device with fingerprint %s instead of %s for session identifier %s",
                    user_id, fingerprint, session['_fingerprint'], session_identifier,
                )
            else:
                _logger.info(
                    "User %d used device without fingerprint for session %s (expected fingerprint: %s)",
                    user_id, session_identifier, session['_fingerprint'],
                )
        if is_suspicious_trace:
            _logger.info(
                "User %d used untrusted device with user agent: %s and ip address: %s for session identifier %s",
                user_id, user_agent, ip_address, session_identifier,
            )

        # If the device is not suspicious, it is possible that there will be no log.
        if not is_suspicious and (is_suspicious_trace is False or session.get('_trace_disable')):
            # To avoid generating useless logs, e.g. for automated technical sessions,
            # a session can be flagged with `_trace_disable`. This should never be done
            # without a proper assessment of the consequences for auditability.
            # Non-admin users have no direct or indirect way to set this flag, so it can't
            # be abused by unprivileged users. Such sessions will of course still be
            # subject to all other auditing mechanisms (server logs, web proxy logs,
            # metadata tracking on modified records, etc.)
            return

        if self.env.cr.readonly:
            self.env.cr.rollback()
            cursor = self.env.registry.cursor(readonly=False)
        else:
            cursor = nullcontext(self.env.cr)
        with cursor as cr:
            cr.execute(SQL("""
                INSERT INTO res_device_log (session_identifier, user_id, user_agent, ip_address, fingerprint, first_activity, last_activity, revoked)
                VALUES (%(session_identifier)s, %(user_id)s, %(user_agent)s, %(ip_address)s, %(fingerprint)s, %(first_activity)s, %(last_activity)s, %(revoked)s)
            """,
                session_identifier=session_identifier,
                user_id=user_id,
                user_agent=user_agent,
                fingerprint=fingerprint,
                ip_address=ip_address,
                first_activity=datetime.fromtimestamp(first_activity),
                last_activity=datetime.fromtimestamp(last_activity),
                revoked=False,
            ))
            _logger.info("User %d inserts device log for session identifier %s", user_id, session_identifier)

            if is_suspicious:
                self.env.user.with_env(self.env(cr=cr))._alert_untrusted_device_in_session(f"({user_agent}, {ip_address})")
                if is_suspicious_fingerprint and str2bool(self.env['ir.config_parameter'].sudo().get_param('device.logout_fingerprint', default=False)):
                    session.logout(keep_db=False)

    @api.autovacuum
    def _gc_device_log(self):
        # Keep the last device log
        # (even if the session file no longer exists on the filesystem)
        self.env.cr.execute("""
            DELETE FROM res_device_log log1
            WHERE EXISTS (
                SELECT 1 FROM res_device_log log2
                WHERE
                    log1.session_identifier = log2.session_identifier
                    AND log1.user_agent = log2.user_agent
                    AND log1.ip_address = log2.ip_address
                    AND log1.last_activity < log2.last_activity
            )
        """)
        _logger.info("GC device logs delete %d entries", self.env.cr.rowcount)

    @api.autovacuum
    def __update_revoked(self):
        """
            Set the field ``revoked`` to ``True`` for ``res.device.log``
            for which the session file no longer exists on the filesystem.
        """
        device_logs_by_session_identifier = {}
        for session_identifier, device_logs in self.env['res.device.log']._read_group(
            domain=[('revoked', '=', False)],
            groupby=['session_identifier'],
            aggregates=['id:recordset'],
        ):
            device_logs_by_session_identifier[session_identifier] = device_logs

        revoked_session_identifiers = root.session_store.get_missing_session_identifiers(
            device_logs_by_session_identifier.keys()
        )
        device_logs_to_revoke = self.env['res.device.log'].concat(*map(
            device_logs_by_session_identifier.get,
            revoked_session_identifiers
        ))
        # Initial run may take 5-10 minutes due to many non-revoked sessions,
        # marking them enables index use on ``revoked IS NOT TRUE``.
        device_logs_to_revoke.sudo().write({'revoked': True})


class ResDevice(models.Model):
    _name = 'res.device'
    _inherit = ["res.device.log"]
    _description = "Devices"
    _auto = False
    _order = 'last_activity desc'

    @check_identity
    def revoke(self):
        return self._revoke()

    def _revoke(self):
        ResDeviceLog = self.env['res.device.log']
        session_identifiers = list(unique(device.session_identifier for device in self))
        root.session_store.delete_from_identifiers(session_identifiers)
        revoked_devices = ResDeviceLog.sudo().search([('session_identifier', 'in', session_identifiers)])
        revoked_devices.write({'revoked': True})
        _logger.info("User %d revokes devices (%s)", self.env.uid, ', '.join(session_identifiers))

        must_logout = bool(self.filtered('is_current'))
        if must_logout:
            request.session.logout()

    @api.model
    def _select(self):
        return "SELECT D.*"

    @api.model
    def _from(self):
        return "FROM res_device_log D"

    @api.model
    def _where(self):
        return """
            WHERE
                NOT EXISTS (
                    SELECT 1
                    FROM res_device_log D2
                    WHERE
                        D2.user_id = D.user_id
                        AND D2.session_identifier = D.session_identifier
                        AND D2.user_agent IS NOT DISTINCT FROM D.user_agent
                        AND (
                            D2.last_activity > D.last_activity
                            OR (D2.last_activity = D.last_activity AND D2.id > D.id)
                        )
                        AND D2.revoked IS NOT TRUE
                )
                AND D.revoked IS NOT TRUE
        """

    @property
    def _query(self):
        return "%s %s %s" % (self._select(), self._from(), self._where())

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(SQL("""
            CREATE or REPLACE VIEW %s as (%s)
        """,
            SQL.identifier(self._table),
            SQL(self._query)
        ))
