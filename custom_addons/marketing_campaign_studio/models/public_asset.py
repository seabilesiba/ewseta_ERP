import secrets

from odoo import fields, models


class MarketingCommunicationPublicAsset(models.Model):
    _name = "marketing.communication.public.asset"
    _description = "Published Campaign Image"
    _order = "id desc"

    communication_id = fields.Many2one("marketing.communication", ondelete="cascade", index=True)
    name = fields.Char(required=True)
    token = fields.Char(required=True, index=True, default=lambda self: secrets.token_urlsafe(24), copy=False)
    datas = fields.Binary(required=True, attachment=True)
    mimetype = fields.Char(default="image/png")
    company_id = fields.Many2one("res.company", required=True, index=True)
    revoked = fields.Boolean(default=False, index=True)

    _token_unique = models.Constraint(
        "UNIQUE (token)",
        "Each published image needs its own address.",
    )

    def public_path(self):
        self.ensure_one()
        return f"/marketing/asset/{self.token}"
