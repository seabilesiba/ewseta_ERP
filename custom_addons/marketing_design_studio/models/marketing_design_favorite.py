from odoo import api, fields, models


class MarketingDesignFavorite(models.Model):
    _name = "marketing.design.favorite"
    _description = "Marketing Design Favourite"
    _order = "id desc"

    user_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, index=True)
    template_id = fields.Many2one("marketing.design.template", ondelete="cascade", index=True)
    design_id = fields.Many2one("marketing.design", ondelete="cascade", index=True)
    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        index=True,
    )

    @api.model
    def toggle_template(self, template_id):
        existing = self.search([
            ("user_id", "=", self.env.uid),
            ("template_id", "=", template_id),
        ], limit=1)
        if existing:
            existing.unlink()
            return False
        self.create({"template_id": template_id, "user_id": self.env.uid})
        return True

    @api.model
    def toggle_design(self, design_id):
        existing = self.search([
            ("user_id", "=", self.env.uid),
            ("design_id", "=", design_id),
        ], limit=1)
        if existing:
            existing.unlink()
            return False
        self.create({"design_id": design_id, "user_id": self.env.uid})
        return True
