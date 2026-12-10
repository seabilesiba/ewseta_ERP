from odoo import api, models


class MarketingCommunicationDashboard(models.AbstractModel):
    _name = "marketing.campaign.dashboard"
    _description = "Marketing Campaign Dashboard"

    @api.model
    def get_dashboard_data(self):
        Communication = self.env["marketing.communication"]
        mailing_ids = Communication.search([]).mapped("mailing_id").ids
        Mailing = self.env["mailing.mailing"]
        Trace = self.env["mailing.trace"]
        trace_domain = [("mass_mailing_id", "in", mailing_ids)] if mailing_ids else [("id", "=", 0)]
        data = {
            "communications": Communication.search_count([]),
            "drafts": Communication.search_count([("state", "=", "draft")]),
            "pending": Communication.search_count([("state", "=", "pending")]),
            "approved": Communication.search_count([("state", "=", "approved")]),
            "published": Communication.search_count([("state", "=", "published")]),
            "scheduled": Mailing.search_count([("id", "in", mailing_ids), ("state", "=", "in_queue")]),
            "sending": Mailing.search_count([("id", "in", mailing_ids), ("state", "=", "sending")]),
            "sent": Mailing.search_count([("id", "in", mailing_ids), ("state", "=", "done")]),
            "delivered": Trace.search_count(trace_domain + [("trace_status", "=", "sent")]),
            "opens": Trace.search_count(trace_domain + [("trace_status", "=", "open")]),
            "clicks": Trace.search_count(trace_domain + [("links_click_datetime", "!=", False)]),
            "failed": Trace.search_count(trace_domain + [("trace_status", "in", ("bounce", "error"))]),
        }
        if "mailing.subscription" in self.env:
            data["unsubscribes"] = self.env["mailing.subscription"].search_count([("opt_out", "=", True)])
        else:
            data["unsubscribes"] = 0
        data["note"] = (
            "Open counts depend on image loading. Privacy tools and blocked images mean this is not a complete delivery measure."
        )
        return data
