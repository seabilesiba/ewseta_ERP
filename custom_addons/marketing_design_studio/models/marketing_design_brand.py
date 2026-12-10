from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MarketingDesignBrand(models.Model):
    _name = "marketing.design.brand"
    _description = "Marketing Brand Kit"
    _order = "name"

    name = fields.Char(required=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    logo = fields.Image(max_width=2048, max_height=2048)
    logo_secondary = fields.Image(string="Secondary Logo", max_width=2048, max_height=2048)
    logo_alternative = fields.Image(string="Alternative Logo", max_width=2048, max_height=2048)
    slogan = fields.Char(translate=True)
    website = fields.Char()
    phone = fields.Char()
    email = fields.Char()
    social_facebook = fields.Char(string="Facebook")
    social_instagram = fields.Char(string="Instagram")
    social_linkedin = fields.Char(string="LinkedIn")
    social_x = fields.Char(string="X")
    social_whatsapp = fields.Char(string="WhatsApp")
    watermark_text = fields.Char(string="Watermark")
    footer_text = fields.Text(string="Marketing Footer", translate=True)
    primary_font = fields.Char(default="Inter")
    secondary_font = fields.Char(default="Playfair Display")
    color_ids = fields.One2many("marketing.design.brand.color", "brand_id", string="Colours")
    active = fields.Boolean(default=True)

    def get_editor_data(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "slogan": self.slogan or "",
            "website": self.website or "",
            "phone": self.phone or "",
            "email": self.email or "",
            "footer": self.footer_text or "",
            "watermark": self.watermark_text or "",
            "primary_font": self.primary_font or "Inter",
            "secondary_font": self.secondary_font or "Playfair Display",
            "colors": [
                {"id": color.id, "name": color.name, "hex": color.hex_color, "role": color.role}
                for color in self.color_ids
            ],
            "logos": {
                "logo": bool(self.with_context(bin_size=True).logo),
                "logo_secondary": bool(self.with_context(bin_size=True).logo_secondary),
                "logo_alternative": bool(self.with_context(bin_size=True).logo_alternative),
            },
            "social": {
                "facebook": self.social_facebook or "",
                "instagram": self.social_instagram or "",
                "linkedin": self.social_linkedin or "",
                "x": self.social_x or "",
                "whatsapp": self.social_whatsapp or "",
            },
        }


class MarketingDesignBrandColor(models.Model):
    _name = "marketing.design.brand.color"
    _description = "Marketing Brand Colour"
    _order = "sequence, id"

    brand_id = fields.Many2one("marketing.design.brand", required=True, ondelete="cascade")
    name = fields.Char(required=True)
    hex_color = fields.Char(string="Colour", required=True, default="#1F6F8B")
    role = fields.Selection(
        [
            ("primary", "Primary"),
            ("secondary", "Secondary"),
            ("accent", "Accent"),
            ("neutral", "Neutral"),
        ],
        default="accent",
        required=True,
    )
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(related="brand_id.company_id", store=True, index=True)

    @api.constrains("hex_color")
    def _check_hex_color(self):
        for color in self:
            value = (color.hex_color or "").strip()
            if not value.startswith("#") or len(value) not in (4, 7):
                raise ValidationError("Enter a colour as #RGB or #RRGGBB.")
