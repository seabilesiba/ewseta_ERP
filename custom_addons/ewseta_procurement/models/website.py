import base64
from urllib.parse import unquote

from odoo import api, fields, models
from odoo.http import request
from odoo.tools import file_open

from .ir_http import CEO_OFFICE_HOME_PATH, CEO_SITE_SESSION_KEY

EWSETA_BRAND_LOGO_URL = "/ewseta_procurement/static/src/img/ewseta_logo.png"
EWSETA_BRAND_LOGO_FILE = "ewseta_procurement/static/src/img/ewseta_logo.png"
EWSETA_FAVICON_URL = "/ewseta_procurement/static/src/img/favicon.ico"
EWSETA_FAVICON_FILE = "ewseta_procurement/static/src/img/favicon.ico"


class Website(models.Model):
    _inherit = "website"

    def proc_ceo_office_layout_active(self):
        """True on CEO Office pages and auth pages reached from CEO (e.g. /web/login?redirect=/ceo-office)."""
        if not request or not getattr(request, "httprequest", None):
            return False
        httprequest = request.httprequest
        path = (httprequest.path or "/").split("?")[0].rstrip("/") or "/"
        if path == "/ceo-office" or path.startswith("/ceo-office/"):
            return True
        if path in ("/contactus", "/contactus-thank-you") and (
            httprequest.args.get("site") == "ceo"
            or request.session.get(CEO_SITE_SESSION_KEY)
        ):
            return True
        redirect = unquote(httprequest.args.get("redirect") or "")
        ceo_auth = path in ("/web/login", "/web/signup", "/web/reset_password")
        if ceo_auth and (
            request.session.get(CEO_SITE_SESSION_KEY)
            or redirect.startswith(CEO_OFFICE_HOME_PATH)
            or CEO_OFFICE_HOME_PATH in redirect
            or request.env["res.partner"].sudo()._ew_ceo_office_signup_token_active(
                httprequest.args.get("token")
            )
        ):
            return True
        return False

    def _ew_ceo_office_preview_path(self, path):
        """Default Website preview entry path for CEO Office CMS users."""
        normalized = (path or "/").split("?")[0].rstrip("/") or "/"
        if normalized != "/":
            return path
        if self.env.user._ew_prefers_ceo_office_website_home():
            return "/ceo-office"
        return path or "/"

    def get_client_action_url(self, url, mode_edit=False, mode_debug=0):
        url = self._ew_ceo_office_preview_path(url)
        return super().get_client_action_url(url, mode_edit=mode_edit, mode_debug=mode_debug)

    def get_client_action(self, url, mode_edit=False, website_id=False):
        url = self._ew_ceo_office_preview_path(url)
        return super().get_client_action(url, mode_edit=mode_edit, website_id=website_id)

    def ewseta_ceo_brand_logo_url(self):
        """Official EWSETA logo used on the CEO Office public site."""
        self.ensure_one()
        return EWSETA_BRAND_LOGO_URL

    def ewseta_ceo_favicon_url(self):
        """EWSETA favicon (.ico) for the CEO Office public site."""
        self.ensure_one()
        return EWSETA_FAVICON_URL

    @api.model
    def ewseta_apply_favicon(self):
        """Load EWSETA favicon into websites and proc CMS — runs on module upgrade."""
        with file_open(EWSETA_FAVICON_FILE, "rb") as favicon:
            data = base64.b64encode(favicon.read())
        self.sudo().search([]).write({"favicon": data})
        if "proc.cms.site" in self.env:
            self.env["proc.cms.site"].sudo().search([]).write(
                {"favicon": data, "favicon_filename": "favicon.ico"}
            )
        return True

    @api.model
    def ewseta_restore_procurement_public_menus(self):
        """Undo ewseta_web menu takeover; re-sync proc_cms navigation."""
        from odoo.addons.ewseta_procurement.hooks import _cleanup_ewseta_web_top_menus

        _cleanup_ewseta_web_top_menus(self.env)
        self.env["proc.cms.seed"].seed_all_websites()
        return True

    def proc_cms_home_process_flow_style(self):
        """Homepage process section layout: 'cards' or 'banner' (CMS setting)."""
        self.ensure_one()
        site = self.proc_cms_site()
        if site and getattr(site, "home_process_flow_style", False):
            return site.home_process_flow_style
        return "cards"

    def ewseta_procurement_landing_counts(self):
        """Open/closed RFQ counts for the public homepage template."""
        rfq = self.env["ew.rfq"].sudo()
        now = fields.Datetime.now()
        return {
            "open_count": rfq.search_count(rfq._portal_open_domain(now)),
            "closed_count": rfq.search_count(rfq._portal_closed_domain(now)),
            "transversal_count": rfq.search_count(
                rfq._portal_closed_transversal_domain(now)
            ),
        }

    def proc_cms_ceo_models_available(self):
        self.ensure_one()
        return "proc.cms.ceo.landing" in self.env

    def proc_cms_ceo_landing(self):
        self.ensure_one()
        if not self.proc_cms_ceo_models_available():
            return False
        return (
            self.env["proc.cms.ceo.landing"]
            .sudo()
            .search(
                [("active", "=", True), ("website_id", "=", self.id)],
                limit=1,
            )
        )

    def proc_cms_ceo_survey_links(self):
        self.ensure_one()
        if "proc.cms.ceo.survey.link" not in self.env:
            return []
        return (
            self.env["proc.cms.ceo.survey.link"]
            .sudo()
            .search(
                [("active", "=", True), ("website_id", "=", self.id)],
                order="sequence",
            )
        )

    def proc_cms_ceo_pillars(self):
        self.ensure_one()
        if "proc.cms.ceo.pillar" not in self.env:
            return []
        return (
            self.env["proc.cms.ceo.pillar"]
            .sudo()
            .search(
                [("active", "=", True), ("website_id", "=", self.id)],
                order="sequence",
            )
        )
