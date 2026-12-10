import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MarketingCampaignTemplate(models.Model):
    _name = "marketing.campaign.template"
    _description = "Marketing Email Template"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    type_id = fields.Many2one("marketing.communication.type", required=True, index=True)
    description = fields.Text(translate=True)
    body_html = fields.Html(sanitize=False)
    active = fields.Boolean(default=True)
    published = fields.Boolean(default=True)
    version = fields.Integer(default=1)
    company_id = fields.Many2one("res.company", index=True)
    field_ids = fields.One2many("marketing.template.field", "campaign_template_id", string="Fields")

    _code_unique = models.Constraint(
        "UNIQUE (code)",
        "Each email template needs its own code.",
    )

    def to_card(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description or "",
            "type_id": self.type_id.id,
            "type_name": self.type_id.name,
            "published": self.published,
            "header_color": self._header_color(),
        }

    def _header_color(self):
        self.ensure_one()
        found = re.search(r'data-header="(#[0-9A-Fa-f]{3,8})"', self.body_html or "")
        return found.group(1) if found else "#12343b"

    @api.model
    def load_starter_templates(self):
        from ..data.email_templates import EMAIL_TEMPLATES, FIELD_SETS

        Type = self.env["marketing.communication.type"]
        for spec in EMAIL_TEMPLATES:
            comm_type = Type.search([("code", "=", spec["type"])], limit=1)
            if not comm_type:
                comm_type = Type.create({
                    "name": spec["type"].replace("_", " ").title(),
                    "code": spec["type"],
                    "sequence": spec.get("sequence", 10),
                })
            template = self.search([("code", "=", spec["code"])], limit=1)
            values = {
                "name": spec["name"],
                "type_id": comm_type.id,
                "description": spec["description"],
                "body_html": spec["html"],
                "published": True,
            }
            if template:
                template.write(values)
            else:
                template = self.create({"code": spec["code"], **values})
            existing = set(template.field_ids.mapped("technical_name"))
            for index, field in enumerate(FIELD_SETS[spec["fields"]], start=1):
                if field["technical_name"] in existing:
                    continue
                self.env["marketing.template.field"].create({
                    "campaign_template_id": template.id,
                    "sequence": index * 10,
                    **field,
                })
        return True

    def action_duplicate(self):
        self.ensure_one()
        copy = self.copy({"code": f"{self.code}_copy", "name": _("%s (copy)", self.name), "published": False})
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": copy.id,
            "view_mode": "form",
        }

    def action_archive_template(self):
        self.write({"active": False, "published": False})

    def action_publish_template(self):
        if not self.env.user.has_group("marketing_design_studio.group_marketing_manager"):
            raise UserError(_("Only a marketing manager can publish an email template."))
        self.write({"published": True, "active": True, "version": self.version + 1})
