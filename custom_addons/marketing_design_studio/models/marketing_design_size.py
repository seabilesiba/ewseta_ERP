from odoo import fields, models

from .constants import DESIGN_TYPES, UNITS, WORKING_DPI


class MarketingDesignSize(models.Model):
    _name = "marketing.design.size"
    _description = "Marketing Design Canvas Size"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    design_type = fields.Selection(DESIGN_TYPES, required=True, default="custom")
    width = fields.Float(required=True, digits=(16, 2))
    height = fields.Float(required=True, digits=(16, 2))
    unit = fields.Selection(UNITS, required=True, default="px")
    dpi = fields.Integer(
        string="Export DPI",
        default=300,
        help="Resolution used when exporting. The editor works at 96 DPI and scales on export.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    is_custom = fields.Boolean(string="Custom Size")
    company_id = fields.Many2one("res.company", index=True)

    _code_unique = models.Constraint(
        "UNIQUE (code)",
        "The canvas size code must be unique.",
    )

    def natural_orientation(self):
        self.ensure_one()
        if abs(self.width - self.height) < 0.01:
            return "square"
        return "landscape" if self.width > self.height else "portrait"

    def oriented_values(self, orientation):
        self.ensure_one()
        width, height = self.width, self.height
        orientation = orientation or self.natural_orientation()
        if orientation == "square":
            side = max(width, height)
            return side, side
        if orientation == "landscape" and height > width:
            return height, width
        if orientation == "portrait" and width > height:
            return height, width
        return width, height

    def pixel_dimensions(self, orientation=None, working_dpi=WORKING_DPI):
        """Return editor pixel width and height for an orientation."""
        self.ensure_one()
        width, height = self.oriented_values(orientation)
        if self.unit == "mm":
            width = width * working_dpi / 25.4
            height = height * working_dpi / 25.4
        return max(int(round(width)), 1), max(int(round(height)), 1)

    def to_payload(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "design_type": self.design_type,
            "width": self.width,
            "height": self.height,
            "unit": self.unit,
            "dpi": self.dpi or 300,
            "is_custom": self.is_custom,
            "orientation": self.natural_orientation(),
        }
