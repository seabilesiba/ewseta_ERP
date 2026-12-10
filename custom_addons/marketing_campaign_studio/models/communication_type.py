from odoo import fields, models


class MarketingCommunicationType(models.Model):
    _name = "marketing.communication.type"
    _description = "Marketing Communication Type"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    description = fields.Text(translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "UNIQUE (code)",
        "Each communication type needs its own code.",
    )
