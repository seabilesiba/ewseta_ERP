from odoo.addons.web.controllers.action import Action as WebAction
from odoo.http import request


class Action(WebAction):
    def load(self, action_id, context=None):
        result = super().load(action_id, context)
        if not result or result.get("tag") != "website_preview":
            return result
        user = request.env.user
        if not user._ew_prefers_ceo_office_website_home():
            return result
        params = dict(result.get("params") or {})
        path = (params.get("path") or "/").split("?")[0].rstrip("/") or "/"
        if path == "/":
            params["path"] = "/ceo-office"
            result["params"] = params
        return result