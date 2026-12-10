from markupsafe import escape

from odoo import http
from odoo.http import request


class MarketingRsvp(http.Controller):
    @http.route(
        "/marketing/rsvp/<string:token>",
        type="http",
        auth="public",
        methods=["GET", "POST"],
        sitemap=False,
    )
    def rsvp(self, token, **post):
        communication = request.env["marketing.communication"].sudo().search([
            ("public_token", "=", token),
            ("state", "=", "published"),
        ], limit=1)
        if not communication:
            return request.not_found()
        message = ""
        if request.httprequest.method == "POST" and (not communication.event_id or communication.simple_rsvp):
            result = communication.with_context(mcs_allow_simple_rsvp=True).register_simple(
                post.get("name") or "",
                post.get("email") or "",
                post.get("attending") == "yes",
                post.get("organisation") or "",
                post.get("job_title") or "",
            )
            message = "You are already registered." if result.get("duplicate") else "Thank you. Your response has been recorded."
        counts = communication.registration_counts()
        if communication.event_id and not communication.simple_rsvp:
            register_url = f"/event/{communication.event_id.id}/register"
            form = f'<p><a href="{escape(register_url)}">Register on the event page</a></p>'
        else:
            form = f"""
            <form method="post">
                <input type="hidden" name="csrf_token" value="{escape(request.csrf_token())}"/>
                <p><label>Name <input name="name" required="required"/></label></p>
                <p><label>Email <input name="email" type="email" required="required"/></label></p>
                <p><label>Organisation <input name="organisation"/></label></p>
                <p><label>Job title <input name="job_title"/></label></p>
                <p><label><input type="radio" name="attending" value="yes" checked="checked"/> Attending</label>
                <label><input type="radio" name="attending" value="no"/> Not attending</label></p>
                <button type="submit">Send RSVP</button>
            </form>
            """
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>RSVP</title></head>
        <body style="font-family:Arial, Helvetica, sans-serif;max-width:640px;margin:40px auto;">
        <h1>{escape(communication.subject or communication.name)}</h1>
        <p>{escape(message)}</p>
        <p>Registered: {counts['registered']}. Attended: {counts['attended']}.</p>
        {form}
        </body></html>"""
        return request.make_response(html, headers=[("Content-Type", "text/html; charset=utf-8")])
