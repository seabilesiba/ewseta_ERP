from odoo import fields, models


class MarketingCommunicationSection(models.Model):
    _name = "marketing.communication.section"
    _description = "Marketing Communication Section"
    _order = "sequence, id"

    communication_id = fields.Many2one(
        "marketing.communication",
        required=True,
        ondelete="cascade",
        index=True,
    )
    title = fields.Char()
    text = fields.Text()
    image_media_id = fields.Many2one("marketing.design.media", string="Image")
    link_label = fields.Char(default="Read more")
    link_url = fields.Char()
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(related="communication_id.company_id", store=True, index=True)
