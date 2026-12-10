from odoo import models
from odoo.http import request

CEO_SITE_SESSION_KEY = "ew_ceo_site"
CEO_OFFICE_HOME_PATH = "/ceo-office"


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _dispatch(cls, endpoint):
        if request and getattr(request, "httprequest", None) and hasattr(request, "session"):
            path = (request.httprequest.path or "/").split("?")[0].rstrip("/") or "/"
            if path == "/" or path.startswith("/application"):
                request.session.pop(CEO_SITE_SESSION_KEY, None)
            elif path == "/ceo-office" or path.startswith("/ceo-office/"):
                request.session[CEO_SITE_SESSION_KEY] = True
            elif path in ("/contactus", "/contactus-thank-you") and (
                request.httprequest.args.get("site") == "ceo"
            ):
                request.session[CEO_SITE_SESSION_KEY] = True
            elif path == "/web/login":
                from urllib.parse import unquote

                redirect = unquote(request.httprequest.args.get("redirect") or "")
                if redirect.startswith(CEO_OFFICE_HOME_PATH) or CEO_OFFICE_HOME_PATH in redirect:
                    request.session[CEO_SITE_SESSION_KEY] = True
            elif path in ("/web/signup", "/web/reset_password"):
                token = request.httprequest.args.get("token")
                partner_model = request.env["res.partner"].sudo()
                if partner_model._ew_ceo_office_signup_token_active(token):
                    request.session[CEO_SITE_SESSION_KEY] = True
        return super()._dispatch(endpoint)

    def session_info(self):
        info = super().session_info()
        user = self.env.user
        info["ew_procurement_only_apps"] = bool(
            user._is_internal()
            and user._ew_is_procurement_app_restricted_user()
        )
        if user._ew_prefers_ceo_office_website_home():
            info["ew_website_default_path"] = "/ceo-office"
        return info
