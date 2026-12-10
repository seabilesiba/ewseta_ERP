from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestCampaignEvent(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["marketing.campaign.template"].load_starter_templates()
        cls.template = cls.env["marketing.campaign.template"].search([("code", "=", "industrial_conference")], limit=1)

    def _communication(self):
        record = self.env["marketing.communication"].create({
            "name": "Conference",
            "subject": "Conference",
            "type_id": self.template.type_id.id,
            "template_id": self.template.id,
            "field_values": {
                "event_title": "Plant tour",
                "event_date": "2026-06-01",
                "event_venue": "Hall A",
                "intro": "Join the tour.",
            },
        })
        record.action_submit()
        record.action_approve()
        record.action_publish()
        return record

    def test_fill_from_event_and_simple_rsvp(self):
        event = self.env["event.event"].create({
            "name": "Open day",
            "date_begin": "2026-06-01 08:00:00",
            "date_end": "2026-06-01 12:00:00",
        })
        record = self._communication()
        record.event_id = event
        record.action_fill_from_event()
        self.assertEqual(record.field_values["event_title"], "Open day")
        self.assertIn("/event/%s/register" % event.id, record.field_values["rsvp_url"])
        counts = record.registration_counts()
        self.assertEqual(counts["registered"], 0)

        plain = self._communication()
        self.assertFalse(plain.event_id)
        first = plain.register_simple("Ada Lovelace", "ada@example.com", True, "Analytical Engines", "Engineer")
        second = plain.register_simple("Ada Lovelace", "ada@example.com", True)
        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(plain.registration_counts()["registered"], 1)
        attendees = self.env["event.registration"].search([("event_id", "=", plain.event_id.id)])
        self.assertEqual(len(attendees), 1)
