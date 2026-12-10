from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


FIELD_TYPES = [
    ("text", "Single-line text"),
    ("textarea", "Multi-line text"),
    ("html", "Rich text"),
    ("image", "Image"),
    ("date", "Date"),
    ("time", "Time"),
    ("datetime", "Datetime"),
    ("number", "Number"),
    ("monetary", "Monetary value"),
    ("email", "Email address"),
    ("phone", "Telephone number"),
    ("url", "URL"),
    ("selection", "Dropdown"),
    ("boolean", "Checkbox"),
    ("color", "Colour picker"),
]


class MarketingTemplateField(models.Model):
    _name = "marketing.template.field"
    _description = "Marketing Template Field"
    _order = "sequence, id"

    design_template_id = fields.Many2one(
        "marketing.design.template",
        string="Graphic template",
        ondelete="cascade",
        index=True,
    )
    name = fields.Char(string="Label", required=True, translate=True)
    technical_name = fields.Char(required=True, index=True)
    field_type = fields.Selection(FIELD_TYPES, required=True, default="text")
    default_value = fields.Char()
    placeholder = fields.Char(translate=True)
    help = fields.Char(string="Help", translate=True)
    required = fields.Boolean()
    sequence = fields.Integer(default=10)
    char_limit = fields.Integer(string="Character limit")
    validation_regex = fields.Char(string="Validation pattern")
    object_key = fields.Char(
        string="Canvas object",
        help="Matches the mdsFieldKey stored on a Fabric object.",
    )
    visibility_field_id = fields.Many2one(
        "marketing.template.field",
        string="Show when",
        ondelete="set null",
    )
    visibility_value = fields.Char(string="Equals")
    editable = fields.Boolean(default=True)
    option_ids = fields.One2many("marketing.template.field.option", "field_id")
    company_id = fields.Many2one(related="design_template_id.company_id", store=True, index=True)

    _technical_name_design = models.Constraint(
        "UNIQUE (design_template_id, technical_name)",
        "Each template field needs its own identifier.",
    )

    @api.constrains("technical_name", "object_key", "visibility_field_id")
    def _check_identifiers(self):
        for field in self:
            for value, label in ((field.technical_name, "identifier"), (field.object_key, "object key")):
                if value and not _identifier(value):
                    raise ValidationError(_("The %s may only use letters, numbers, and underscores.", label))
            if field.visibility_field_id and field.visibility_field_id == field:
                raise ValidationError(_("A field cannot depend on itself."))

    def to_payload(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "technical_name": self.technical_name,
            "field_type": self.field_type,
            "default_value": self.default_value or "",
            "placeholder": self.placeholder or "",
            "help": self.help or "",
            "required": self.required,
            "sequence": self.sequence,
            "char_limit": self.char_limit or 0,
            "object_key": self.object_key or "",
            "editable": self.editable,
            "visibility_field": self.visibility_field_id.technical_name or "",
            "visibility_value": self.visibility_value or "",
            "options": [
                {"label": option.name, "value": option.value}
                for option in self.option_ids
            ],
        }


class MarketingTemplateFieldOption(models.Model):
    _name = "marketing.template.field.option"
    _description = "Marketing Template Field Option"
    _order = "sequence, id"

    field_id = fields.Many2one("marketing.template.field", required=True, ondelete="cascade", index=True)
    name = fields.Char(string="Label", required=True, translate=True)
    value = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(related="field_id.company_id", store=True, index=True)


def _identifier(value):
    return bool(value) and value.replace("_", "").isalnum() and value[0].isalpha()
