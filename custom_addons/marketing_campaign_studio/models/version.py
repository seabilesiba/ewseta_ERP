from odoo import fields, models


class MarketingCommunicationVersion(models.Model):
    _name = "marketing.communication.version"
    _description = "Marketing Communication Version"
    _order = "id desc"

    communication_id = fields.Many2one(
        "marketing.communication",
        required=True,
        ondelete="cascade",
        index=True,
    )
    html = fields.Html(sanitize=False)
    reason = fields.Char()
    user_id = fields.Many2one("res.users", default=lambda self: self.env.user)
    company_id = fields.Many2one(related="communication_id.company_id", store=True, index=True)
