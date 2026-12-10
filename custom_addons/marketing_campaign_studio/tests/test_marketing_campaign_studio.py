from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestMarketingCampaignStudio(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["marketing.campaign.template"].load_starter_templates()
        cls.user = cls.env["res.users"].create({
            "name": "Campaign User",
            "login": "mcs_user_test",
            "email": "mcs_user_test@example.com",
            "group_ids": [(6, 0, [
                cls.env.ref("base.group_user").id,
                cls.env.ref("marketing_design_studio.group_marketing_user").id,
            ])],
        })
        cls.manager = cls.env["res.users"].create({
            "name": "Campaign Manager",
            "login": "mcs_manager_test",
            "email": "mcs_manager_test@example.com",
            "group_ids": [(6, 0, [
                cls.env.ref("base.group_user").id,
                cls.env.ref("marketing_design_studio.group_marketing_manager").id,
            ])],
        })
        cls.other_company = cls.env["res.company"].create({"name": "MCS Other Company"})

    def test_fifteen_templates_and_safe_render(self):
        templates = self.env["marketing.campaign.template"].search([])
        self.assertGreaterEqual(len(templates), 15)
        template = templates.filtered(lambda item: item.code == "company_announcement")
        self.assertTrue(template.field_ids)
        record = self.env["marketing.communication"].with_user(self.user).create({
            "name": "Announcement",
            "subject": "Announcement",
            "type_id": template.type_id.id,
            "template_id": template.id,
            "field_values": {
                "title": "Town hall <script>alert(1)</script>",
                "intro": "Please join us.",
                "contact_email": "desk@example.com",
            },
        })
        html = record._render(public=False)
        self.assertIn("Town hall", html)
        self.assertNotIn("<script>", html)
        self.assertIn("/unsubscribe_from_list", html)
        with self.assertRaises(UserError):
            record.write({"field_values": {"title": "Town hall", "intro": "Please join us.", "unknown": "x"}})
            record._render(public=False)

    def test_approval_blocks_send_and_publish_is_public(self):
        template = self.env["marketing.campaign.template"].search([("code", "=", "company_announcement")], limit=1)
        record = self.env["marketing.communication"].with_user(self.user).create({
            "name": "Gate",
            "subject": "Gate",
            "type_id": template.type_id.id,
            "template_id": template.id,
            "field_values": {"title": "Gate", "intro": "A note.", "contact_email": "desk@example.com"},
        })
        with self.assertRaises(UserError):
            record.mailing_id.with_user(self.user).action_put_in_queue()
        with self.assertRaises(AccessError):
            record.mailing_id.with_user(self.user).action_test()
        record.with_user(self.user).action_submit()
        record.with_user(self.manager).action_approve()
        self.assertEqual(record.state, "approved")
        self.assertIn("Gate", record.mailing_id.body_html)
        record.with_user(self.manager).action_publish()
        self.assertEqual(record.state, "published")
        self.assertTrue(record.public_token)
        hidden = self.env["marketing.communication"].sudo().search([
            ("public_token", "=", record.public_token),
            ("state", "=", "draft"),
        ])
        self.assertFalse(hidden)
        visible = self.env["marketing.communication"].sudo().search([
            ("public_token", "=", record.public_token),
            ("state", "=", "published"),
        ])
        self.assertEqual(visible, record)
        record.mailing_id.with_user(self.manager).action_put_in_queue()
        self.assertEqual(record.mailing_id.state, "in_queue")
        self.assertTrue(record.version_ids.filtered(lambda version: version.reason == "sent"))

    def test_company_isolation(self):
        template = self.env["marketing.campaign.template"].search([("code", "=", "company_announcement")], limit=1)
        self.env.user.write({"company_ids": [(4, self.other_company.id)]})
        secret = self.env["marketing.communication"].with_context(
            allowed_company_ids=[self.env.company.id, self.other_company.id]
        ).create({
            "name": "Secret note",
            "subject": "Secret note",
            "type_id": template.type_id.id,
            "template_id": template.id,
            "company_id": self.other_company.id,
            "field_values": {"title": "Secret", "intro": "Hidden."},
        })
        with self.assertRaises(AccessError):
            secret.with_user(self.user).read(["name"])

    def test_dashboard_uses_live_counts(self):
        data = self.env["marketing.campaign.dashboard"].with_user(self.user).get_dashboard_data()
        self.assertIn("communications", data)
        self.assertIn("opens", data)
        self.assertTrue(data["note"])
