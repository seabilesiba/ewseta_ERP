from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MarketingTemplateField(models.Model):
    _inherit = "marketing.template.field"

    campaign_template_id = fields.Many2one(
        "marketing.campaign.template",
        string="Email template",
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        compute="_compute_field_company",
        store=True,
        index=True,
    )

    _technical_name_campaign = models.Constraint(
        "UNIQUE (campaign_template_id, technical_name)",
        "Each email template field needs its own identifier.",
    )

    @api.depends("design_template_id.company_id", "campaign_template_id.company_id")
    def _compute_field_company(self):
        for field in self:
            field.company_id = field.design_template_id.company_id or field.campaign_template_id.company_id

    @api.constrains("design_template_id", "campaign_template_id")
    def _check_one_parent(self):
        for field in self:
            parents = bool(field.design_template_id) + bool(field.campaign_template_id)
            if parents != 1:
                raise ValidationError(_("A template field belongs to one graphic template or one email template."))
