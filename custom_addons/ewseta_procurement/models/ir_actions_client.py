from odoo import models


class IrActionsClient(models.Model):
    _inherit = "ir.actions.client"

    def _get_action_dict(self):
        result = super()._get_action_dict()
        user = self.env.user
        if not user._ew_prefers_ceo_office_website_home():
            return result
        preview = self.env.ref("website.website_preview", raise_if_not_found=False)
        if not preview or self.id != preview.id:
            return result
        params = dict(result.get("params") or {})
        path = (params.get("path") or "/").split("?")[0].rstrip("/") or "/"
        if path == "/":
            params["path"] = "/ceo-office"
            result["params"] = params
        return result