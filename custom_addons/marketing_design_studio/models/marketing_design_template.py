import re

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .constants import DESIGN_TYPES, GROUP_MANAGER, ORIENTATIONS, UNITS

_HEX = re.compile(r"^#(?:[0-9a-f]{3}|[0-9a-f]{6})$")


def _normalize_hex(value):
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if not _HEX.match(text):
        return None
    if len(text) == 4:
        text = "#" + "".join(character * 2 for character in text[1:])
    return text


def _area(node):
    try:
        return abs(
            float(node.get("width") or 0)
            * float(node.get("height") or 0)
            * float(node.get("scaleX") or 1)
            * float(node.get("scaleY") or 1)
        )
    except (TypeError, ValueError):
        return 0.0


class MarketingDesignTemplate(models.Model):
    _name = "marketing.design.template"
    _description = "Marketing Design Template"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(index=True)
    category_id = fields.Many2one("marketing.design.category", string="Category")
    description = fields.Text(translate=True)
    thumbnail = fields.Image(max_width=800, max_height=800)
    design_type = fields.Selection(DESIGN_TYPES, required=True, default="custom")
    size_id = fields.Many2one("marketing.design.size", string="Canvas Size")
    canvas_width = fields.Integer(required=True, default=1080)
    canvas_height = fields.Integer(required=True, default=1080)
    dimension_width = fields.Float(digits=(16, 2))
    dimension_height = fields.Float(digits=(16, 2))
    unit = fields.Selection(UNITS, default="px", required=True)
    dpi = fields.Integer(default=96)
    orientation = fields.Selection(ORIENTATIONS, default="square", required=True)
    canvas_json = fields.Json(default=lambda self: {})
    field_ids = fields.One2many("marketing.template.field", "design_template_id", string="Fields")
    company_id = fields.Many2one("res.company", index=True)
    published = fields.Boolean(default=False)
    active = fields.Boolean(default=True)
    is_favourite = fields.Boolean(compute="_compute_is_favourite")

    _code_unique = models.Constraint(
        "UNIQUE (code)",
        "The template code must be unique.",
    )

    def _compute_is_favourite(self):
        favourites = self.env["marketing.design.favorite"].search([
            ("user_id", "=", self.env.uid),
            ("template_id", "in", self.ids),
        ])
        favourite_ids = set(favourites.mapped("template_id").ids)
        for template in self:
            template.is_favourite = template.id in favourite_ids

    def toggle_favourite(self):
        self.ensure_one()
        return self.env["marketing.design.favorite"].toggle_template(self.id)

    def to_card(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description or "",
            "category": self.category_id.name or "",
            "design_type": self.design_type,
            "width": self.canvas_width,
            "height": self.canvas_height,
            "has_thumbnail": bool(self.with_context(bin_size=True).thumbnail),
            "is_favourite": self.is_favourite,
            "published": self.published,
        }

    @api.model
    def load_starter_templates(self):
        from ..data.starter_templates import STARTER_TEMPLATES, render_template, thumbnail_png

        Size = self.env["marketing.design.size"]
        Category = self.env["marketing.design.category"]
        for spec in STARTER_TEMPLATES:
            existing = self.search([("code", "=", spec["code"])], limit=1)
            if existing:
                existing._ensure_quick_fields()
                continue
            size = Size.search([("code", "=", spec["size"])], limit=1)
            category = Category.search([("code", "=", spec["category"])], limit=1)
            if not size or not category:
                raise UserError(_("Starter template %(name)s is missing its size or category.", name=spec["name"]))
            orientation = spec.get("orientation") or size.natural_orientation()
            pixel_width, pixel_height = size.pixel_dimensions(orientation)
            dimension_width, dimension_height = size.oriented_values(orientation)
            canvas = render_template(spec, pixel_width, pixel_height)
            self.create({
                "name": spec["name"],
                "code": spec["code"],
                "category_id": category.id,
                "description": spec.get("description") or spec.get("body") or "",
                "design_type": spec.get("design_type") or size.design_type,
                "size_id": size.id,
                "canvas_width": pixel_width,
                "canvas_height": pixel_height,
                "dimension_width": dimension_width,
                "dimension_height": dimension_height,
                "unit": size.unit,
                "dpi": size.dpi or 300,
                "orientation": orientation,
                "canvas_json": canvas,
                "published": True,
                "thumbnail": thumbnail_png(spec, pixel_width, pixel_height),
            })
            created = self.search([("code", "=", spec["code"])], limit=1)
            created._ensure_quick_fields()
        return True

    def _ensure_quick_fields(self):
        """Add text, colour, logo, and background slots used by Quick Design."""
        from .canvas_json import iter_nodes

        slots = {
            "heading": ("Heading", "text", True, 10, 180),
            "subheading": ("Subheading", "text", False, 20, 180),
            "body": ("Body", "textarea", False, 30, 500),
        }
        for template in self:
            canvas = template.canvas_json or {}
            present = set()
            changed = False
            fabric = canvas.get("fabric") if isinstance(canvas, dict) else None
            swatches = {}
            if isinstance(fabric, dict):
                for node in iter_nodes(fabric):
                    name = node.get("mdsName")
                    key = {"Heading": "heading", "Subheading": "subheading", "Body": "body"}.get(name)
                    if key and not node.get("mdsFieldKey"):
                        node["mdsFieldKey"] = key
                        changed = True
                    if node.get("mdsFieldKey"):
                        present.add(node["mdsFieldKey"])
                    color = _normalize_hex(node.get("fill"))
                    if (
                        color
                        and not node.get("mdsColorKey")
                        and node.get("type") in ("rect", "circle", "textbox", "text", "i-text", "polygon", "path")
                    ):
                        swatches.setdefault(color, []).append(node)
            unlocked = []
            locked = []
            for color, nodes in swatches.items():
                if any(node.get("mdsBrandLock") for node in nodes):
                    locked.append((color, nodes))
                else:
                    unlocked.append((color, nodes))
            unlocked.sort(key=lambda item: max(_area(node) for node in item[1]), reverse=True)
            ranked = unlocked[:8]
            seen = {color for color, _nodes in ranked}
            for color, nodes in locked:
                if color not in seen:
                    ranked.append((color, nodes))
                    seen.add(color)
            used = set()
            for node in iter_nodes(fabric or {}):
                key = node.get("mdsColorKey")
                if isinstance(key, str) and key.startswith("swatch_"):
                    used.add(key)

            def next_swatch():
                index = 1
                while "swatch_%s" % index in used:
                    index += 1
                key = "swatch_%s" % index
                used.add(key)
                return key

            assigned = []
            for color, nodes in ranked:
                key = next_swatch()
                for node in nodes:
                    node["mdsColorKey"] = key
                    changed = True
                assigned.append((key, color, nodes))
            if changed:
                template.write({"canvas_json": canvas})
            existing = set(template.field_ids.mapped("technical_name"))
            Field = self.env["marketing.template.field"]
            for key in ("heading", "subheading", "body"):
                if key not in present or key in existing:
                    continue
                label, kind, required, sequence, limit = slots[key]
                Field.create({
                    "design_template_id": template.id,
                    "name": label,
                    "technical_name": key,
                    "field_type": kind,
                    "object_key": key,
                    "required": required,
                    "sequence": sequence,
                    "char_limit": limit,
                })
            for key, color, nodes in assigned:
                if key in existing:
                    continue
                largest = max(nodes, key=_area)
                label_name = largest.get("mdsName") or key.replace("_", " ").title()
                Field.create({
                    "design_template_id": template.id,
                    "name": "%s colour" % label_name,
                    "technical_name": key,
                    "field_type": "color",
                    "object_key": key,
                    "default_value": color,
                    "required": False,
                    "sequence": 60 + int(key.split("_")[-1] or 0),
                })
            for key, label, sequence in (("logo", "Logo", 40), ("background", "Background", 50)):
                if key in existing:
                    continue
                Field.create({
                    "design_template_id": template.id,
                    "name": label,
                    "technical_name": key,
                    "field_type": "image",
                    "object_key": key,
                    "required": False,
                    "sequence": sequence,
                })
            background = _normalize_hex(fabric.get("background")) if isinstance(fabric, dict) else None
            if background and "poster" not in existing:
                Field.create({
                    "design_template_id": template.id,
                    "name": "Poster colour",
                    "technical_name": "poster",
                    "field_type": "color",
                    "object_key": "poster",
                    "default_value": background,
                    "help": "Colour of the poster body.",
                    "required": False,
                    "sequence": 36,
                })

    def action_create_design(self):
        self.ensure_one()
        if not self.published and not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("You can only use published templates."))
        return self.env["marketing.design"].create_from_template(self.id)
