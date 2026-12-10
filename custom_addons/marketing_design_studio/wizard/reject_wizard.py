from odoo import fields, models


class MarketingDesignRejectWizard(models.TransientModel):
    _name = "marketing.design.reject.wizard"
    _description = "Return Design for Corrections"

    design_id = fields.Many2one("marketing.design", required=True)
    reason = fields.Text(required=True)

    def action_reject(self):
        self.ensure_one()
        self.design_id.action_reject(self.reason)
        return {"type": "ir.actions.act_window_close"}
