from odoo import api, fields, models

_ICON_SELECTION = [
    ("fa-shield", "Shield"),
    ("fa-balance-scale", "Balance Scale"),
    ("fa-gavel", "Gavel"),
    ("fa-institution", "Institution"),
    ("fa-file-text-o", "Document"),
    ("fa-check-circle", "Check Circle"),
    ("fa-exclamation-triangle", "Warning"),
    ("fa-handshake-o", "Handshake"),
]

_COLOR_SELECTION = [
    ("orange", "Orange"),
    ("blue", "Blue"),
    ("green", "Green"),
]


class ProcCmsCeoLanding(models.Model):
    _name = "proc.cms.ceo.landing"
    _inherit = "proc.cms.website.content.mixin"
    _description = "CEO Office landing page settings"
    _order = "id"

    name = fields.Char(default="CEO Office Landing", required=True)
    website_id = fields.Many2one(
        "website",
        required=True,
        ondelete="cascade",
        default=lambda self: self._proc_cms_default_website_id(),
    )
    active = fields.Boolean(default=True)
    eyebrow = fields.Char(default="CEO Office")
    title = fields.Char(required=True, default="Executive Office")
    body = fields.Html(sanitize_attributes=False)
    cta_label = fields.Char(string="Hero button label")
    cta_url = fields.Char(string="Hero button URL")
    hero_image = fields.Binary(attachment=True)
    hero_image_filename = fields.Char()
    hero_image_url = fields.Char(
        help="Static path when no image is uploaded.",
        default="/ewseta_procurement/static/src/img/landing_hero.jpg",
    )
    hero_web_url = fields.Char(compute="_compute_hero_web_url")
    hero_section_active = fields.Boolean(
        string="Show hero on website",
        default=True,
        help="When disabled, the top hero block is hidden on /ceo-office.",
    )

    surveys_eyebrow = fields.Char(default="Assessments")
    surveys_title = fields.Char(default="Surveys", required=True)
    surveys_lead = fields.Text(
        default="Board and committee self-evaluations and related assessments.",
    )
    surveys_section_active = fields.Boolean(
        string="Show surveys section on website",
        default=True,
        help="When disabled, the Surveys block is hidden on /ceo-office.",
    )

    rcgl_section_active = fields.Boolean(
        string="Show RCGL section on website",
        default=True,
        help="When disabled, the Risk, Compliance, Governance & Legal block is hidden on /ceo-office.",
    )
    rcgl_eyebrow = fields.Char(default="Governance")
    rcgl_title = fields.Char(
        default="Risk, Compliance, Governance & Legal",
        required=True,
    )
    rcgl_lead = fields.Text(
        default="Access risk, compliance, governance and legal resources for the CEO Office.",
    )

    _website_uniq = models.Constraint(
        "unique(website_id)",
        "Only one CEO landing record is allowed per website.",
    )

    def action_preview_ceo_office(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": "/ceo-office",
            "target": "new",
        }

    def action_open_survey_links(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Survey links",
            "res_model": "proc.cms.ceo.survey.link",
            "view_mode": "list,form",
            "domain": [("website_id", "=", self.website_id.id)],
            "context": {"default_website_id": self.website_id.id},
        }

    def action_open_pillars(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Governance pillars",
            "res_model": "proc.cms.ceo.pillar",
            "view_mode": "list,form",
            "domain": [("website_id", "=", self.website_id.id)],
            "context": {"default_website_id": self.website_id.id},
        }

    def proc_cms_section_shown(self, field_name):
        """Website template helper: missing toggle fields default to visible."""
        self.ensure_one()
        field = self._fields.get(field_name)
        if not field or field.type != "boolean":
            return True
        return bool(self[field_name])

    @api.model
    def action_open_ceo_landing_editor(self):
        """Open the single CEO landing form (create/seed if missing)."""
        website = self.env["website"].get_current_website()
        landing = self.search([("website_id", "=", website.id)], limit=1)
        if not landing:
            self.env["proc.cms.seed"].seed_ceo_office(website)
            landing = self.search([("website_id", "=", website.id)], limit=1)
        if not landing:
            landing = self.create(
                {
                    "name": "CEO Office Landing",
                    "website_id": website.id,
                    "title": "Executive Office",
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": "CEO Office landing",
            "res_model": "proc.cms.ceo.landing",
            "view_mode": "form",
            "res_id": landing.id,
            "target": "current",
        }

    @api.model
    def _proc_seed_ceo_defaults(self):
        self.env["proc.cms.seed"].sudo().seed_ceo_office_all_websites()
        return True

    @api.depends("hero_image", "hero_image_url")
    def _compute_hero_web_url(self):
        for landing in self:
            if landing.hero_image:
                landing.hero_web_url = (
                    "/web/image/proc.cms.ceo.landing/%s/hero_image" % landing.id
                )
            else:
                landing.hero_web_url = (
                    landing.hero_image_url
                    or "/ewseta_procurement/static/src/img/landing_hero.jpg"
                )


class ProcCmsCeoSurveyLink(models.Model):
    _name = "proc.cms.ceo.survey.link"
    _inherit = "proc.cms.website.content.mixin"
    _description = "CEO Office survey card"
    _order = "sequence, id"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    description = fields.Html(sanitize_attributes=False)
    survey_id = fields.Many2one(
        "survey.survey",
        required=True,
        ondelete="restrict",
    )
    link_label = fields.Char(default="Open survey")
    survey_start_url = fields.Char(compute="_compute_survey_start_url")
    website_id = fields.Many2one(
        "website",
        required=True,
        ondelete="cascade",
        default=lambda self: self.env["website"].get_current_website(fallback=False),
    )

    @api.depends("survey_id", "survey_id.access_token")
    def _compute_survey_start_url(self):
        for link in self:
            link.survey_start_url = (
                link.survey_id.get_start_url() if link.survey_id else "#"
            )


class ProcCmsCeoPillar(models.Model):
    _name = "proc.cms.ceo.pillar"
    _inherit = "proc.cms.website.content.mixin"
    _description = "CEO Office RCGL pillar card"
    _order = "sequence, id"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    pillar_type = fields.Selection(
        [
            ("risk", "Risk"),
            ("compliance", "Compliance"),
            ("governance", "Governance"),
            ("legal", "Legal"),
        ],
        required=True,
    )
    title = fields.Char(required=True)
    description = fields.Html(sanitize_attributes=False)
    icon = fields.Selection(_ICON_SELECTION, default="fa-shield", required=True)
    icon_color = fields.Selection(_COLOR_SELECTION, default="orange", required=True)
    link_label = fields.Char(default="Learn more")
    link_url = fields.Char(default="#")
    website_id = fields.Many2one(
        "website",
        required=True,
        ondelete="cascade",
        default=lambda self: self.env["website"].get_current_website(fallback=False),
    )