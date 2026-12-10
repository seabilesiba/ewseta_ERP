from odoo import fields, models


class MarketingDesignCategory(models.Model):
    _name = "marketing.design.category"
    _description = "Marketing Design Category"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    description = fields.Text(translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company", index=True)
    design_count = fields.Integer(compute="_compute_design_count")

    _code_unique = models.Constraint(
        "UNIQUE (code)",
        "The category code must be unique.",
    )

    def _compute_design_count(self):
        grouped = self.env["marketing.design"].read_group(
            [("category_id", "in", self.ids)],
            ["category_id"],
            ["category_id"],
        )
        counts = {}
        for row in grouped:
            category = row.get("category_id")
            if category:
                counts[category[0]] = row.get("__count") or row.get("category_id_count") or 0
        for category in self:
            category.design_count = counts.get(category.id, 0)
