from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError, UserError

from odoo.addons.marketing_design_studio.models.canvas_json import empty_canvas, iter_nodes


PNG_1X1 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


@tagged("post_install", "-at_install")
class TestMarketingDesignStudio(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.size_a4 = cls.env.ref("marketing_design_studio.size_a4_poster")
        cls.size_linkedin = cls.env.ref("marketing_design_studio.size_linkedin_post")
        cls.user = cls.env["res.users"].create({
            "name": "Marketing User Test",
            "login": "mds_user_test",
            "email": "mds_user_test@example.com",
            "group_ids": [(6, 0, [
                cls.env.ref("base.group_user").id,
                cls.env.ref("marketing_design_studio.group_marketing_user").id,
            ])],
        })
        cls.manager = cls.env["res.users"].create({
            "name": "Marketing Manager Test",
            "login": "mds_manager_test",
            "email": "mds_manager_test@example.com",
            "group_ids": [(6, 0, [
                cls.env.ref("base.group_user").id,
                cls.env.ref("marketing_design_studio.group_marketing_manager").id,
            ])],
        })
        cls.other_company = cls.env["res.company"].create({"name": "MDS Other Company"})

    def test_pixel_conversion_and_orientation(self):
        width, height = self.size_a4.pixel_dimensions("portrait", working_dpi=96)
        self.assertEqual((width, height), (794, 1123))
        landscape_width, landscape_height = self.size_a4.pixel_dimensions("landscape", working_dpi=96)
        self.assertEqual((landscape_width, landscape_height), (1123, 794))
        portrait_width, portrait_height = self.size_linkedin.pixel_dimensions("portrait")
        self.assertEqual((portrait_width, portrait_height), (627, 1200))
        square_width, square_height = self.size_linkedin.pixel_dimensions("square")
        self.assertEqual(square_width, square_height)

    def test_templates_are_loaded(self):
        count = self.env["marketing.design.template"].search_count([("code", "!=", False)])
        self.assertGreaterEqual(count, 23)

    def test_save_reopen_and_revision_conflict(self):
        design = self.env["marketing.design"].with_user(self.user).create({"name": "Round trip"})
        canvas = empty_canvas()
        canvas["fabric"]["objects"] = [{
            "type": "textbox",
            "text": "Hello studio",
            "mdsType": "text",
            "mdsLockId": False,
        }]
        result = design.with_user(self.user).save_canvas(canvas, design.revision)
        self.assertEqual(result["revision"], 2)
        reloaded = self.env["marketing.design"].with_user(self.user).browse(design.id)
        self.assertEqual(reloaded.canvas_json["fabric"]["objects"][0]["text"], "Hello studio")
        with self.assertRaises(UserError):
            reloaded.save_canvas(canvas, 1)

    def test_embedded_image_is_rejected(self):
        design = self.env["marketing.design"].with_user(self.user).create({"name": "Embedded"})
        canvas = empty_canvas()
        canvas["fabric"]["objects"] = [{"type": "image", "src": "data:image/png;base64," + ("A" * 6000)}]
        with self.assertRaises(UserError):
            design.with_user(self.user).save_canvas(canvas, design.revision)

    def test_brand_lock_and_manager_override(self):
        design = self.env["marketing.design"].with_user(self.user).create({"name": "Locked"})
        locked = empty_canvas()
        locked["fabric"]["objects"] = [{
            "type": "textbox",
            "text": "Footer",
            "fill": "#ffffff",
            "mdsBrandLock": True,
            "mdsLockId": "brand-footer-text",
        }]
        design.with_user(self.user).save_canvas(locked, design.revision)
        changed = empty_canvas()
        with self.assertRaises(UserError):
            design.with_user(self.user).save_canvas(changed, design.revision)
        design.with_user(self.manager).save_canvas(changed, design.revision)
        self.assertFalse(design.canvas_json["fabric"]["objects"])

    def test_approval_flow_and_reset(self):
        self.env["ir.config_parameter"].sudo().set_param("marketing_design_studio.approval_mode", "required")
        design = self.env["marketing.design"].with_user(self.user).create({"name": "Needs approval"})
        design.with_user(self.user).action_submit()
        self.assertEqual(design.state, "pending")
        design.with_user(self.manager).action_approve()
        self.assertEqual(design.state, "approved")
        self.assertEqual(design.approved_by, self.manager)
        design.with_user(self.manager).save_canvas(empty_canvas(), design.revision)
        self.assertEqual(design.state, "draft")
        self.assertFalse(design.approved_by)
        with self.assertRaises(UserError):
            design.with_user(self.user).check_can_export()
        design.with_user(self.user).action_submit()
        design.with_user(self.manager).action_reject("Please enlarge the heading.")
        self.assertEqual(design.state, "draft")
        self.assertIn("heading", design.rejection_reason)

    def test_download_does_not_publish(self):
        self.env["ir.config_parameter"].sudo().set_param("marketing_design_studio.approval_mode", "disabled")
        design = self.env["marketing.design"].with_user(self.user).create({"name": "Export me"})
        design.with_user(self.user).log_export("png", quality=90, dpi=96)
        self.assertEqual(design.state, "draft")
        self.assertTrue(design.export_ids)

    def test_company_isolation(self):
        self.env.user.write({"company_ids": [(4, self.other_company.id)]})
        secret = self.env["marketing.design"].with_context(
            allowed_company_ids=[self.env.company.id, self.other_company.id]
        ).create({"name": "Secret", "company_id": self.other_company.id})
        with self.assertRaises(AccessError):
            secret.with_user(self.user).read(["name"])

    def test_media_validation(self):
        media = self.env["marketing.design.media"].with_user(self.user).create_from_upload("pixel.png", PNG_1X1)
        self.assertEqual(media["file_format"], "png")
        self.assertEqual(media["width"], 1)
        with self.assertRaises(UserError):
            self.env["marketing.design.media"].with_user(self.user).create_from_upload(
                "bad.svg",
                self._svg_b64("<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>"),
            )
        safe = self.env["marketing.design.media"].with_user(self.user).create_from_upload(
            "safe.svg",
            self._svg_b64("<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'><rect width='10' height='10' fill='#000'/></svg>"),
        )
        self.assertEqual(safe["file_format"], "svg")

    def test_quick_design_maps_fields_and_keeps_brand_lock(self):
        self.env["marketing.design.template"].load_starter_templates()
        template = self.env["marketing.design.template"].search([("code", "=", "corporate_announcement")], limit=1)
        self.assertTrue(template.field_ids.filtered(lambda field: field.technical_name == "heading"))
        heading = template.canvas_json["fabric"]["objects"]
        self.assertTrue(any(node.get("mdsFieldKey") == "heading" for node in heading))
        with self.assertRaises(UserError):
            self.env["marketing.design"].with_user(self.user).create_from_fields(
                template.id, {"heading": "Town hall", "not_a_field": "no"},
            )
        email = self.env["marketing.template.field"].create({
            "design_template_id": template.id,
            "name": "Contact email",
            "technical_name": "contact_email",
            "field_type": "email",
        })
        with self.assertRaises(UserError):
            self.env["marketing.design"].with_user(self.user).create_from_fields(
                template.id, {"heading": "Town hall", "contact_email": "not-an-email"},
            )
        email.unlink()
        mismatched = empty_canvas()
        mismatched["fabric"]["objects"] = [{
            "type": "textbox",
            "text": "This preview text is not the form value",
            "mdsFieldKey": "body",
            "fontSize": 18,
        }]
        action = self.env["marketing.design"].with_user(self.user).create_from_fields(
            template.id, {"heading": "Town hall"}, canvas_json=mismatched,
        )
        design = self.env["marketing.design"].browse(action["context"]["design_id"])
        mapped = {
            node.get("mdsFieldKey"): node.get("text")
            for node in iter_nodes(design.canvas_json)
            if node.get("mdsFieldKey")
        }
        self.assertEqual(mapped.get("heading"), "Town hall")
        self.assertTrue(any(
            node.get("mdsLockId") == "brand-footer-text" for node in iter_nodes(design.canvas_json)
        ))
        design.with_user(self.user).save_canvas(design.canvas_json, design.revision)
        with self.assertRaises(UserError):
            design.with_user(self.user).generate_from_fields({"heading": "Changed"})
        self.assertEqual(design.field_values.get("heading"), "Town hall")
        self.assertTrue(template.field_ids.filtered(lambda field: field.technical_name == "logo" and field.field_type == "image"))
        self.assertEqual(template.field_ids.filtered(lambda field: field.technical_name == "swatch_1").field_type, "color")
        coloured = empty_canvas()
        coloured["fabric"]["backgroundImage"] = {
            "type": "image",
            "mdsFieldKey": "background",
            "mdsMediaId": 5,
            "src": "",
            "width": 10,
            "height": 10,
        }
        coloured["fabric"]["objects"] = [{
            "type": "image",
            "mdsFieldKey": "logo",
            "mdsMediaId": 9,
            "src": "",
            "width": 80,
            "height": 40,
        }]
        painted = self.env["marketing.design"].with_user(self.user).create_from_fields(
            template.id,
            {"heading": "Town hall", "swatch_1": "#112233"},
            canvas_json=coloured,
        )
        painted_design = self.env["marketing.design"].browse(painted["context"]["design_id"])
        self.assertTrue(any(
            node.get("mdsColorKey") == "swatch_1" and str(node.get("fill")).lower() == "#112233"
            for node in iter_nodes(painted_design.canvas_json)
        ))
        self.assertTrue(any(
            node.get("mdsFieldKey") == "logo" and node.get("mdsMediaId") == 9
            for node in iter_nodes(painted_design.canvas_json)
        ))
        self.assertEqual(painted_design.canvas_json["fabric"]["backgroundImage"]["mdsMediaId"], 5)
        poster_field = template.field_ids.filtered(lambda field: field.technical_name == "poster")
        self.assertEqual(poster_field.name, "Poster colour")
        self.assertEqual(poster_field.field_type, "color")
        self.assertEqual((poster_field.default_value or "").lower(), "#f4f7f8")
        footer_field = template.field_ids.filtered(lambda field: field.name == "Brand footer colour")
        self.assertEqual(footer_field.field_type, "color")
        styled_preview = empty_canvas()
        styled_preview["fabric"]["objects"] = [{
            "type": "textbox",
            "mdsFieldKey": "heading",
            "fontFamily": "Lora",
            "fontSize": 40,
            "text": "Ignored by the form",
        }]
        styled = self.env["marketing.design"].with_user(self.user).create_from_fields(
            template.id,
            {"heading": "Town hall", footer_field.technical_name: "#445566", "poster": "#ddeeff"},
            canvas_json=styled_preview,
        )
        styled_design = self.env["marketing.design"].browse(styled["context"]["design_id"])
        self.assertTrue(any(
            node.get("mdsColorKey") == footer_field.object_key and str(node.get("fill")).lower() == "#445566"
            for node in iter_nodes(styled_design.canvas_json)
        ))
        self.assertTrue(any(
            node.get("mdsFieldKey") == "heading" and node.get("fontFamily") == "Lora"
            for node in iter_nodes(styled_design.canvas_json)
        ))
        self.assertEqual(styled_design.canvas_json["fabric"]["background"], "#ddeeff")
        opened = empty_canvas()
        opened["fabric"]["backgroundImage"] = {
            "type": "image",
            "mdsFieldKey": "background",
            "mdsMediaId": 5,
            "opacity": 0.35,
            "src": "",
            "width": 10,
            "height": 10,
        }
        opened["fabric"]["objects"] = [
            {"type": "rect", "mdsName": "Header band", "opacity": 0, "fill": "#112233"},
            {"type": "rect", "mdsLockId": "brand-footer", "mdsName": "Brand footer", "opacity": 0, "fill": "#112233"},
        ]
        revealed = self.env["marketing.design"].with_user(self.user).create_from_fields(
            template.id, {"heading": "Town hall"}, canvas_json=opened,
        )
        revealed_design = self.env["marketing.design"].browse(revealed["context"]["design_id"])
        revealed_nodes = list(iter_nodes(revealed_design.canvas_json))
        self.assertTrue(any(node.get("mdsName") == "Header band" and node.get("opacity") == 0 for node in revealed_nodes))
        self.assertTrue(any(node.get("mdsLockId") == "brand-footer" and node.get("opacity") == 0 for node in revealed_nodes))
        self.assertEqual(revealed_design.canvas_json["fabric"]["backgroundImage"]["opacity"], 0.35)

    def _svg_b64(self, content):
        import base64
        return base64.b64encode(content.encode()).decode()
