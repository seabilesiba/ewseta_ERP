import base64
import re

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request


class MarketingDesignMediaController(http.Controller):
    @http.route(
        "/marketing_design_studio/media/<int:media_id>",
        type="http",
        auth="user",
    )
    def media(self, media_id, **kwargs):
        media = request.env["marketing.design.media"].browse(media_id).exists()
        if not media:
            return request.not_found()
        try:
            media.check_access("read")
        except AccessError:
            return request.not_found()
        raw_b64 = media.with_context(bin_size=False).image
        if not raw_b64:
            return request.not_found()
        raw = base64.b64decode(raw_b64)
        filename = re.sub(r"[^A-Za-z0-9._-]", "_", media.name or "media")
        return request.make_response(raw, headers=[
            ("Content-Type", media.mimetype or "application/octet-stream"),
            ("Content-Length", str(len(raw))),
            ("X-Content-Type-Options", "nosniff"),
            ("Cache-Control", "private, max-age=3600"),
            ("Content-Disposition", "inline; filename=\"%s\"" % filename),
        ])
