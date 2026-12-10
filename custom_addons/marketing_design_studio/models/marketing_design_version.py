from odoo import fields, models


class MarketingDesignVersion(models.Model):
    _name = "marketing.design.version"
    _description = "Marketing Design Version"
    _order = "id desc"

    design_id = fields.Many2one("marketing.design", required=True, ondelete="cascade", index=True)
    revision = fields.Integer(required=True)
    canvas_json = fields.Json(required=True)
    user_id = fields.Many2one("res.users", string="Saved By", default=lambda self: self.env.user)
    company_id = fields.Many2one(related="design_id.company_id", store=True, index=True)

    def action_restore(self):
        self.ensure_one()
        self.design_id.restore_version(self.id)
        return True
