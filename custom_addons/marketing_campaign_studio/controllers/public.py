import base64

from odoo import http
from odoo.http import request


class MarketingCommunicationPublic(http.Controller):
    @http.route("/marketing/communication/<string:token>", type="http", auth="public", sitemap=False)
    def view_in_browser(self, token):
        communication = request.env["marketing.communication"].sudo().search([
            ("public_token", "=", token),
            ("state", "=", "published"),
        ], limit=1)
        if not communication or not communication.published_html:
            return request.not_found()
        return request.make_response(communication.published_html, headers=[
            ("Content-Type", "text/html; charset=utf-8"),
            ("X-Content-Type-Options", "nosniff"),
            ("Cache-Control", "public, max-age=300"),
        ])

    @http.route("/marketing/asset/<string:token>", type="http", auth="public", sitemap=False)
    def public_asset(self, token):
        asset = request.env["marketing.communication.public.asset"].sudo().search([
            ("token", "=", token),
            ("revoked", "=", False),
        ], limit=1)
        if not asset or not asset.datas:
            return request.not_found()
        payload = asset.datas
        if isinstance(payload, str):
            payload = payload.encode()
        try:
            raw = base64.b64decode(payload)
        except Exception:
            raw = payload
        return request.make_response(raw, headers=[
            ("Content-Type", asset.mimetype or "application/octet-stream"),
            ("X-Content-Type-Options", "nosniff"),
            ("Cache-Control", "public, max-age=86400"),
        ])
