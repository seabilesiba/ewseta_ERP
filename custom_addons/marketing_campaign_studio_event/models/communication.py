from datetime import timedelta

from odoo import _, fields, models
from odoo.exceptions import UserError


class MarketingCommunication(models.Model):
    _inherit = "marketing.communication"

    event_id = fields.Many2one("event.event", string="Event", index=True)
    simple_rsvp = fields.Boolean(copy=False)

    def action_fill_from_event(self):
        for record in self:
            event = record.event_id
            if not event:
                raise UserError(_("Link an event before filling the form."))
            start = fields.Datetime.context_timestamp(record, event.date_begin) if event.date_begin else False
            end = fields.Datetime.context_timestamp(record, event.date_end) if event.date_end else False
            values = dict(record.field_values or {})
            values.update({
                "event_title": event.name or "",
                "event_date": start.strftime("%Y-%m-%d") if start else "",
                "event_time": start.strftime("%H:%M") if start else "",
                "event_end": end.strftime("%H:%M") if end else "",
                "event_venue": event.address_id.display_name or "",
                "rsvp_url": f"{event.get_base_url()}/event/{event.id}/register",
            })
            record.field_values = values
        return True

    def registration_counts(self):
        self.ensure_one()
        if not self.event_id:
            return {"registered": 0, "attended": 0}
        Registration = self.env["event.registration"]
        return {
            "registered": Registration.search_count([
                ("event_id", "=", self.event_id.id),
                ("state", "in", ("open", "done")),
            ]),
            "attended": Registration.search_count([
                ("event_id", "=", self.event_id.id),
                ("state", "=", "done"),
            ]),
        }

    def register_simple(self, name, email, attending, organisation="", job_title=""):
        self.ensure_one()
        if self.state != "published":
            raise UserError(_("RSVP is available once the communication is published."))
        if self.event_id and not self.simple_rsvp and not self.env.context.get("mcs_allow_simple_rsvp"):
            raise UserError(_("Use the event registration page for this communication."))
        event = self.event_id
        if not event:
            start = fields.Datetime.now()
            event = self.env["event.event"].sudo().create({
                "name": self.subject or self.name,
                "date_begin": start,
                "date_end": start + timedelta(hours=2),
                "company_id": self.company_id.id,
            })
            self.sudo().write({"event_id": event.id, "simple_rsvp": True})
        Registration = self.env["event.registration"].sudo()
        existing = Registration.search([
            ("event_id", "=", event.id),
            ("email", "=", email),
        ], limit=1)
        if existing:
            return {"id": existing.id, "duplicate": True}
        registration = Registration.create({
            "event_id": event.id,
            "name": name,
            "email": email,
            "company_name": organisation or False,
            "state": "open" if attending else "cancel",
        })
        if job_title:
            registration.message_post(body=_("Job title: %s", job_title))
        return {"id": registration.id, "duplicate": False}
