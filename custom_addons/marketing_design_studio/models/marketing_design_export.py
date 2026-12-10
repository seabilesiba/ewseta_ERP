from odoo import fields, models


class MarketingDesignExport(models.Model):
    _name = "marketing.design.export"
    _description = "Marketing Design Export"
    _order = "id desc"

    design_id = fields.Many2one("marketing.design", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", default=lambda self: self.env.user, required=True)
    company_id = fields.Many2one(related="design_id.company_id", store=True, index=True)
    file_format = fields.Selection(
        [("png", "PNG"), ("jpg", "JPG"), ("pdf", "PDF")],
        required=True,
    )
    quality = fields.Integer()
    dpi = fields.Integer()
    transparent = fields.Boolean()
    width = fields.Integer()
    height = fields.Integer()
