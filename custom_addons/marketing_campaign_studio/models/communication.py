import base64
import secrets
from types import SimpleNamespace

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from odoo.addons.marketing_design_studio.models.constants import GROUP_MANAGER
from odoo.addons.marketing_design_studio.models.field_values import validate_field_values

from .html_render import render_communication, render_sections


class MarketingCommunication(models.Model):
    _name = "marketing.communication"
    _description = "Marketing Communication"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(required=True, tracking=True)
    type_id = fields.Many2one("marketing.communication.type", required=True, index=True)
    template_id = fields.Many2one("marketing.campaign.template", index=True)
    subject = fields.Char(required=True, tracking=True)
    preview_text = fields.Char()
    field_values = fields.Json(default=lambda self: {}, copy=True)
    section_ids = fields.One2many("marketing.communication.section", "communication_id")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("published", "Published"),
        ],
        default="draft",
        required=True,
        tracking=True,
        index=True,
    )
    mailing_id = fields.Many2one("mailing.mailing", string="Mailing", copy=False, index=True)
    design_id = fields.Many2one("marketing.design", string="Graphic", copy=False)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    user_id = fields.Many2one("res.users", default=lambda self: self.env.user, index=True)
    public_token = fields.Char(copy=False, index=True)
    published_html = fields.Html(sanitize=False, copy=False)
    rejection_reason = fields.Text()
    version_ids = fields.One2many("marketing.communication.version", "communication_id")
    asset_ids = fields.One2many("marketing.communication.public.asset", "communication_id")
    mailing_state = fields.Selection(related="mailing_id.state", string="Delivery")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals.setdefault("company_id", self.env.company.id)
            vals.setdefault("user_id", self.env.uid)
            if not self.env.user.has_group(GROUP_MANAGER):
                vals["state"] = "draft"
        records = super().create(vals_list)
        for record in records:
            if not record.mailing_id:
                record.mailing_id = record._create_mailing().id
        return records

    def write(self, vals):
        content = {"field_values", "subject", "preview_text", "template_id", "name"}
        if content.intersection(vals) and self._approval_mode() != "disabled":
            locked = self.filtered(lambda item: item.state in ("approved", "published"))
            if locked and not self.env.context.get("mcs_keep_state"):
                vals = dict(vals, state="draft", rejection_reason=False)
        return super().write(vals)

    def _approval_mode(self):
        param = self.env["ir.config_parameter"].sudo()
        mode = param.get_param("marketing_campaign_studio.approval_mode")
        if not mode:
            mode = param.get_param("marketing_design_studio.approval_mode", "optional")
        return mode or "optional"

    def _create_mailing(self):
        self.ensure_one()
        model = self.env["ir.model"]._get("mailing.list")
        email_from = self.env.user.email_formatted or self.env.company.email or "marketing@localhost"
        return self.env["mailing.mailing"].create({
            "subject": self.subject or self.name,
            "preview": self.preview_text or "",
            "mailing_model_id": model.id,
            "email_from": email_from,
            "body_arch": "<div/>",
            "body_html": "<div/>",
        })

    def _brand(self):
        return self.env["marketing.design.brand"].search([
            ("company_id", "=", self.company_id.id),
            ("active", "=", True),
        ], limit=1)

    def _stored_look(self):
        self.ensure_one()
        look = (self.field_values or {}).get("look")
        return dict(look) if isinstance(look, dict) else {}

    def _cleaned_values(self):
        self.ensure_one()
        raw = dict(self.field_values or {})
        raw.pop("look", None)
        return validate_field_values(self.template_id.field_ids, raw)

    def _media_url(self, media_id, public, label):
        media = self.env["marketing.design.media"].browse(int(media_id or 0)).exists()
        if not media:
            return ""
        stored = media.with_context(bin_size=False).image
        if isinstance(stored, bytes):
            try:
                stored = stored.decode("ascii")
            except UnicodeDecodeError:
                stored = base64.b64encode(stored).decode("ascii")
        raw = "".join(str(stored or "").split())
        if not raw:
            return ""
        if public:
            asset = self._snapshot_binary(
                raw,
                media.mimetype or "image/png",
                label,
            )
            return asset.public_path()
        mimetype = media.mimetype or "image/png"
        if not mimetype.startswith("image/"):
            mimetype = "image/png"
        return "data:%s;base64,%s" % (mimetype, raw)

    def _look_extras(self, look, public=False):
        look = dict(look or {})
        return {
            "look": look,
            "logo_url": self._media_url(look.get("logo_id"), public, "Logo"),
            "background_url": self._media_url(look.get("background_id"), public, "Background"),
        }

    def render_preview(self):
        self.ensure_one()
        self.check_access("read")
        return {"html": self._render(public=False)}

    def _render(self, public=False):
        self.ensure_one()
        values = self._cleaned_values() if self.template_id else dict(self.field_values or {})
        image_urls = {}
        for section in self.section_ids:
            if not section.image_media_id:
                continue
            if public:
                asset = self._snapshot_binary(
                    section.image_media_id.with_context(bin_size=False).image,
                    section.image_media_id.mimetype or "image/png",
                    section.title or "Article image",
                )
                image_urls[section.id] = asset.public_path()
            else:
                image_urls[section.id] = f"/marketing_design_studio/media/{section.image_media_id.id}"
        extras = {
            "view_in_browser": self._browser_url() if self.public_token else "",
            "html_keys": [],
        }
        extras.update(self._look_extras(self._stored_look(), public=public))
        if self.design_id and self.design_id.thumbnail:
            if public:
                asset = self._snapshot_binary(
                    self.design_id.with_context(bin_size=False).thumbnail,
                    "image/png",
                    self.design_id.name,
                )
                extras["design_image"] = f'<img src="{asset.public_path()}" alt="" width="536" style="max-width:100%;height:auto;"/>'
            else:
                extras["design_image"] = (
                    f'<img src="/web/image/marketing.design/{self.design_id.id}/thumbnail" alt="" '
                    'width="536" style="max-width:100%;height:auto;"/>'
                )
        html = render_communication(
            self.template_id.body_html or "",
            values,
            render_sections(self.section_ids, image_urls),
            self._brand(),
            extras,
        )
        return html

    def _browser_url(self):
        self.ensure_one()
        base = self.get_base_url()
        return f"{base}/marketing/communication/{self.public_token}"

    def _snapshot_binary(self, datas, mimetype, name):
        self.ensure_one()
        if not datas:
            raise UserError(_("There is no image to publish."))
        return self.env["marketing.communication.public.asset"].create({
            "communication_id": self.id,
            "name": name,
            "datas": datas,
            "mimetype": mimetype,
            "company_id": self.company_id.id,
        })

    def _mailing_arch(self, html):
        """Wrap the email so the Email Marketing editor and its snippets can edit it."""
        return (
            '<div class="o_layout o_default_theme oe_unremovable oe_unmovable" data-name="Mailing">'
            '<div class="container o_mail_wrapper o_mail_regular oe_unremovable">'
            '<div class="row mw-100 mx-0">'
            '<div class="col o_mail_no_options o_mail_wrapper_td oe_structure o_editable">'
            f"{html or ''}"
            "</div></div></div></div>"
        )

    def _editor_html(self):
        """Render the current email, keeping the layout even when a field is still empty."""
        self.ensure_one()
        try:
            return self._render(public=False)
        except UserError:
            sections = [
                {
                    "title": section.title or "",
                    "text": section.text or "",
                    "link_label": section.link_label or "",
                    "link_url": section.link_url or "",
                    "image_media_id": section.image_media_id.id,
                }
                for section in self.section_ids
            ]
            return self.preview_builder({
                "template_id": self.template_id.id,
                "field_values": self.field_values or {},
                "look": self._stored_look(),
                "sections": sections,
            })["html"]

    def _sync_mailing(self, html):
        self.ensure_one()
        if not self.mailing_id:
            self.mailing_id = self._create_mailing().id
        if self.mailing_id.state != "draft":
            raise UserError(_("A mailing that has already been queued is not rewritten."))
        self.mailing_id.write({
            "subject": self.subject or self.name,
            "preview": self.preview_text or "",
            "body_arch": self._mailing_arch(html),
            "body_html": html,
        })

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only a draft can be submitted."))
            record._render(public=False)
            record.message_post(body=_("Submitted for approval."))
        self.write({"state": "pending"})

    def action_approve(self):
        if not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("Only a marketing manager can approve a communication."))
        for record in self:
            html = record._render(public=True)
            record.with_context(mcs_keep_state=True).write({
                "state": "approved",
                "published_html": html,
                "public_token": record.public_token or secrets.token_urlsafe(24),
                "rejection_reason": False,
            })
            record._sync_mailing(html)
            record._store_version(html, "approved")

    def action_reject(self, reason):
        if not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("Only a marketing manager can reject a communication."))
        self.write({"state": "draft", "rejection_reason": reason or ""})

    def action_publish(self):
        if not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("Only a marketing manager can publish a communication."))
        mode = self._approval_mode()
        for record in self:
            if mode != "disabled" and record.state not in ("approved", "published"):
                raise UserError(_("Approve the communication before publishing it."))
            if not record.public_token:
                record.public_token = secrets.token_urlsafe(24)
            html = record._render(public=True)
            record.with_context(mcs_keep_state=True).write({
                "state": "published",
                "published_html": html,
            })
            record._sync_mailing(html)
            record._store_version(html, "published")

    def action_pull_editor(self):
        """Copy the Email Marketing visual editor back onto this communication."""
        for record in self:
            if not record.mailing_id or record.mailing_id.state != "draft":
                raise UserError(_("The visual editor can be copied back only while the mailing is still a draft."))
            vals = {"published_html": record.mailing_id.body_arch or ""}
            if record._approval_mode() != "disabled":
                vals["state"] = "draft"
            record.with_context(mcs_keep_state=True).write(vals)

    def action_open_mailing(self):
        self.ensure_one()
        if not self.template_id:
            raise UserError(_("Choose a template before opening Email Marketing."))
        if not self.mailing_id or self.mailing_id.state == "draft":
            html = self._editor_html()
            if not html:
                raise UserError(_("Choose a template before opening Email Marketing."))
            self._sync_mailing(html)
        return {
            "type": "ir.actions.act_window",
            "name": _("Email Marketing"),
            "res_model": "mailing.mailing",
            "res_id": self.mailing_id.id,
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "current",
        }

    def action_open_builder(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "marketing_campaign_studio.builder",
            "target": "fullscreen",
            "context": {"communication_id": self.id},
            "params": {"communication_id": self.id},
        }

    def _store_version(self, html, reason):
        self.ensure_one()
        self.env["marketing.communication.version"].create({
            "communication_id": self.id,
            "html": html,
            "reason": reason,
        })

    def snapshot_sent(self):
        for record in self:
            record._store_version(record.published_html or record.mailing_id.body_html or "", "sent")

    @api.model
    def builder_catalog(self):
        types = self.env["marketing.communication.type"].search([]).read(["name", "code", "description"])
        templates = self.env["marketing.campaign.template"].search([("published", "=", True)])
        return {
            "types": types,
            "templates": [template.to_card() for template in templates],
        }

    @api.model
    def builder_template(self, template_id):
        template = self.env["marketing.campaign.template"].browse(int(template_id)).exists()
        if not template:
            raise UserError(_("The email template no longer exists."))
        template.check_access("read")
        return {
            "template": template.to_card(),
            "fields": [field.to_payload() for field in template.field_ids],
        }

    def builder_payload(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "subject": self.subject,
            "preview_text": self.preview_text or "",
            "state": self.state,
            "type_id": self.type_id.id,
            "template_id": self.template_id.id,
            "field_values": self.field_values or {},
            "fields": [field.to_payload() for field in self.template_id.field_ids],
            "sections": [
                {
                    "id": section.id,
                    "title": section.title or "",
                    "text": section.text or "",
                    "link_label": section.link_label or "",
                    "link_url": section.link_url or "",
                    "sequence": section.sequence,
                    "image_media_id": section.image_media_id.id,
                }
                for section in self.section_ids
            ],
            "mailing_state": self.mailing_id.state,
            "design_id": self.design_id.id,
        }

    def save_builder(self, values, strict=True):
        self.ensure_one()
        self.check_access("write")
        raw = dict(values.get("field_values") or {})
        look = values.get("look") if isinstance(values.get("look"), dict) else {}
        raw.pop("look", None)
        cleaned = {}
        if self.template_id and strict:
            cleaned = validate_field_values(self.template_id.field_ids, raw)
        self.write({
            "name": values.get("name") or self.name,
            "subject": values.get("subject") or self.subject,
            "preview_text": values.get("preview_text") or "",
            "field_values": {**(cleaned or raw), "look": look},
            "design_id": values.get("design_id") or False,
            "template_id": values.get("template_id") or self.template_id.id,
            "type_id": values.get("type_id") or self.type_id.id,
        })
        commands = [(5, 0, 0)]
        for index, section in enumerate(values.get("sections") or [], start=1):
            commands.append((0, 0, {
                "title": section.get("title") or "",
                "text": section.get("text") or "",
                "link_label": section.get("link_label") or "Read more",
                "link_url": section.get("link_url") or "",
                "image_media_id": section.get("image_media_id") or False,
                "sequence": index * 10,
            }))
        self.section_ids = commands
        html = self._render(public=False) if strict else self._editor_html()
        if html and (not self.mailing_id or self.mailing_id.state == "draft"):
            self._sync_mailing(html)
        return self.builder_payload() | {"html": html}

    @api.model
    def create_from_builder(self, values, strict=True):
        template = self.env["marketing.campaign.template"].browse(int(values["template_id"])).exists()
        if not template or (not template.published and not self.env.user.has_group(GROUP_MANAGER)):
            raise UserError(_("Choose a published email template."))
        record = self.create({
            "name": values.get("name") or template.name,
            "subject": values.get("subject") or template.name,
            "preview_text": values.get("preview_text") or "",
            "type_id": values.get("type_id") or template.type_id.id,
            "template_id": template.id,
            "field_values": values.get("field_values") or {},
            "design_id": values.get("design_id") or False,
        })
        return record.save_builder(values, strict=strict)

    @api.model
    def preview_builder(self, values):
        """Render the email from the open form without saving it."""
        template = self.env["marketing.campaign.template"].browse(int(values.get("template_id") or 0)).exists()
        if not template:
            return {"html": ""}
        template.check_access("read")
        raw = values.get("field_values") or {}
        mapping = {}
        for field in template.field_ids:
            value = raw.get(field.technical_name)
            mapping[field.technical_name] = field.default_value or "" if value in (None, False, "") else value
        sections = []
        image_urls = {}
        for index, section in enumerate(values.get("sections") or []):
            link = section.get("link_url") or ""
            if link and not str(link).lower().startswith(("http://", "https://", "mailto:", "/")):
                link = ""
            media_id = section.get("image_media_id") or False
            sections.append(SimpleNamespace(
                id=index,
                title=section.get("title") or "",
                text=section.get("text") or "",
                link_label=section.get("link_label") or "Read more",
                link_url=link,
                image_media_id=media_id,
            ))
            if media_id:
                image_urls[index] = f"/marketing_design_studio/media/{int(media_id)}"
        brand = self.env["marketing.design.brand"].search([
            ("company_id", "=", self.env.company.id),
            ("active", "=", True),
        ], limit=1)
        html = render_communication(
            template.body_html or "",
            mapping,
            render_sections(sections, image_urls),
            brand,
            self._look_extras(values.get("look"), public=False),
        )
        return {"html": html}
