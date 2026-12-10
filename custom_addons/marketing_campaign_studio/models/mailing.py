from odoo import _, models
from odoo.exceptions import AccessError, UserError

from odoo.addons.marketing_design_studio.models.constants import GROUP_MANAGER


class MailingMailing(models.Model):
    _inherit = "mailing.mailing"

    def _mcs_guard(self):
        communications = self.env["marketing.communication"].search([("mailing_id", "in", self.ids)])
        blocked = communications.filtered(lambda item: item.state not in ("approved", "published"))
        if blocked:
            raise UserError(_(
                "Approve the linked communication before sending or scheduling. Still waiting: %s",
                ", ".join(blocked.mapped("name")),
            ))
        communications.snapshot_sent()

    def action_put_in_queue(self):
        self._mcs_guard()
        return super().action_put_in_queue()

    def action_launch(self):
        self._mcs_guard()
        return super().action_launch()

    def action_test(self):
        communications = self.env["marketing.communication"].search([("mailing_id", "in", self.ids)])
        if communications and not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("Only a marketing manager can send a test of a studio communication."))
        return super().action_test()
