from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from copy import deepcopy

from .canvas_json import as_canvas, assert_brand_locks, assert_no_embedded_images, empty_canvas, stamp_color_keys
from .field_values import apply_values_to_canvas, copy_fitted_font_size, validate_field_values
from .errors import StudioCheckError
from .constants import (
    DESIGN_STATES,
    DESIGN_TYPES,
    GROUP_MANAGER,
    ORIENTATIONS,
    PARAM_APPROVAL_MODE,
    PARAM_BLOCK_DOWNLOAD,
    PARAM_VERSION_LIMIT,
    QUICK_ACTIONS,
    UNITS,
    WORKING_DPI,
)

CONTENT_FIELDS = {"canvas_json", "canvas_width", "canvas_height", "dimension_width", "dimension_height"}


class MarketingDesign(models.Model):
    _name = "marketing.design"
    _description = "Marketing Design"
    _inherit = ["mail.thread", "mail.activity.mixin", "marketing.studio.check"]
    _order = "write_date desc, id desc"

    name = fields.Char(required=True, tracking=True)
    reference = fields.Char(copy=False, readonly=True, index=True)
    design_type = fields.Selection(DESIGN_TYPES, required=True, default="custom", tracking=True)
    category_id = fields.Many2one("marketing.design.category", string="Category", tracking=True)
    template_id = fields.Many2one("marketing.design.template", string="Template", copy=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    user_id = fields.Many2one(
        "res.users",
        string="Owner",
        default=lambda self: self.env.user,
        index=True,
        tracking=True,
    )
    size_id = fields.Many2one("marketing.design.size", string="Canvas Size")
    canvas_width = fields.Integer(required=True, default=1080)
    canvas_height = fields.Integer(required=True, default=1080)
    dimension_width = fields.Float(digits=(16, 2))
    dimension_height = fields.Float(digits=(16, 2))
    unit = fields.Selection(UNITS, default="px", required=True)
    dpi = fields.Integer(default=96)
    orientation = fields.Selection(ORIENTATIONS, default="square", required=True)
    canvas_json = fields.Json(default=lambda self: {}, copy=True)
    creation_mode = fields.Selection(
        [("quick", "Quick Design"), ("advanced", "Advanced Design")],
        default="advanced",
        required=True,
    )
    field_values = fields.Json(default=lambda self: {}, copy=True)
    generated_revision = fields.Integer(copy=False)
    thumbnail = fields.Image(max_width=800, max_height=800, copy=True)
    state = fields.Selection(DESIGN_STATES, default="draft", required=True, tracking=True, copy=False)
    revision = fields.Integer(default=1, copy=False)
    approved_by = fields.Many2one("res.users", copy=False, readonly=True)
    approved_date = fields.Datetime(copy=False, readonly=True)
    rejection_reason = fields.Text(copy=False)
    active = fields.Boolean(default=True)
    version_ids = fields.One2many("marketing.design.version", "design_id", string="Versions")
    export_ids = fields.One2many("marketing.design.export", "design_id", string="Exports")
    is_favourite = fields.Boolean(compute="_compute_is_favourite")

    _reference_unique = models.Constraint(
        "UNIQUE (reference)",
        "The design reference must be unique.",
    )

    def _compute_is_favourite(self):
        favourites = self.env["marketing.design.favorite"].search([
            ("user_id", "=", self.env.uid),
            ("design_id", "in", self.ids),
        ])
        favourite_ids = set(favourites.mapped("design_id").ids)
        for design in self:
            design.is_favourite = design.id in favourite_ids

    def toggle_favourite(self):
        self.ensure_one()
        return self.env["marketing.design.favorite"].toggle_design(self.id)

    @api.model_create_multi
    def create(self, vals_list):
        is_manager = self.env.user.has_group(GROUP_MANAGER)
        allowed_companies = set(self.env.companies.ids)
        for vals in vals_list:
            company_id = vals.get("company_id") or self.env.company.id
            if company_id not in allowed_companies:
                raise AccessError(_("You cannot create a design for that company."))
            vals["company_id"] = company_id
            if not vals.get("reference"):
                vals["reference"] = self.env["ir.sequence"].next_by_code("marketing.design") or _("New")
            if not is_manager:
                vals["user_id"] = self.env.uid
                vals["state"] = "draft"
                vals.pop("approved_by", None)
                vals.pop("approved_date", None)
            vals.setdefault("revision", 1)
            if not vals.get("canvas_json"):
                vals["canvas_json"] = empty_canvas(
                    vals.get("canvas_width") or 1080,
                    vals.get("canvas_height") or 1080,
                )
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        self._check_state_transition(vals)
        if (
            CONTENT_FIELDS.intersection(vals)
            and "state" not in vals
            and self._approval_mode() != "disabled"
        ):
            to_reset = self.filtered(lambda design: design.state in ("approved", "published"))
            stay = self - to_reset
            if to_reset:
                reset_vals = dict(
                    vals,
                    state="draft",
                    approved_by=False,
                    approved_date=False,
                )
                self._check_state_transition_records(to_reset, reset_vals)
                super(MarketingDesign, to_reset).write(reset_vals)
                for design in to_reset:
                    design.message_post(body=_("The design changed after approval, so it returned to draft."))
            if stay:
                super(MarketingDesign, stay).write(vals)
            return True
        return super().write(vals)

    def copy(self, default=None):
        default = dict(default or {})
        default.setdefault("name", _("%s (copy)", self.name))
        default.setdefault("state", "draft")
        default["reference"] = False
        default["revision"] = 1
        default["approved_by"] = False
        default["approved_date"] = False
        default["rejection_reason"] = False
        return super().copy(default)

    def action_open_editor(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "marketing_design_studio.editor",
            "name": self.name,
            "target": "fullscreen",
            "context": {"design_id": self.id},
            "params": {"design_id": self.id},
        }

    @api.model
    def create_quick(self, size_code, design_type=None, orientation=None, name=None, width=None, height=None, unit=None, category_id=None):
        size = self.env["marketing.design.size"].search([("code", "=", size_code)], limit=1)
        if not size:
            raise UserError(_("Choose a canvas size that exists in the configuration."))
        if size.is_custom:
            unit = unit or "px"
            dimension_width = float(width or 1080)
            dimension_height = float(height or 1080)
            orientation = orientation or ("square" if dimension_width == dimension_height else "landscape" if dimension_width > dimension_height else "portrait")
            if unit == "mm":
                pixel_width = max(int(round(dimension_width * WORKING_DPI / 25.4)), 1)
                pixel_height = max(int(round(dimension_height * WORKING_DPI / 25.4)), 1)
                export_dpi = size.dpi or 300
            else:
                pixel_width = max(int(round(dimension_width)), 1)
                pixel_height = max(int(round(dimension_height)), 1)
                export_dpi = size.dpi or 96
        else:
            orientation = orientation or size.natural_orientation()
            pixel_width, pixel_height = size.pixel_dimensions(orientation)
            dimension_width, dimension_height = size.oriented_values(orientation)
            unit = size.unit
            export_dpi = size.dpi or (300 if unit == "mm" else 96)
        design = self.create({
            "name": name or size.name,
            "design_type": design_type or size.design_type,
            "size_id": size.id,
            "category_id": category_id or False,
            "canvas_width": pixel_width,
            "canvas_height": pixel_height,
            "dimension_width": dimension_width,
            "dimension_height": dimension_height,
            "unit": unit,
            "dpi": export_dpi,
            "orientation": orientation,
            "canvas_json": empty_canvas(pixel_width, pixel_height),
        })
        return design.action_open_editor()

    @api.model
    def create_from_template(self, template_id):
        template = self.env["marketing.design.template"].browse(int(template_id)).exists()
        if not template:
            raise UserError(_("The template no longer exists."))
        template.check_access("read")
        if not template.published and not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("You can only use published templates."))
        design = self.create({
            "name": template.name,
            "design_type": template.design_type,
            "category_id": template.category_id.id,
            "template_id": template.id,
            "size_id": template.size_id.id,
            "canvas_width": template.canvas_width,
            "canvas_height": template.canvas_height,
            "dimension_width": template.dimension_width,
            "dimension_height": template.dimension_height,
            "unit": template.unit,
            "dpi": template.dpi,
            "orientation": template.orientation,
            "canvas_json": template.canvas_json,
            "thumbnail": template.with_context(bin_size=False).thumbnail,
        })
        return design.action_open_editor()

    @api.model
    def get_quick_catalog(self, category_id=None):
        domain = [("published", "=", True)]
        if category_id:
            domain.append(("category_id", "=", int(category_id)))
        templates = self.env["marketing.design.template"].search(domain, order="name")
        return {
            "categories": self.env["marketing.design.category"].search([]).read(["name", "code"]),
            "templates": [template.to_card() | {"field_count": len(template.field_ids)} for template in templates],
        }

    @api.model
    def get_quick_template(self, template_id):
        template = self.env["marketing.design.template"].browse(int(template_id)).exists()
        if not template:
            raise UserError(_("The template no longer exists."))
        template.check_access("read")
        template.sudo()._ensure_quick_fields()
        brand = self.env["marketing.design.brand"].search([
            ("company_id", "=", self.env.company.id),
            ("active", "=", True),
        ], limit=1)
        return {
            "template": template.to_card(),
            "canvas": as_canvas(template.canvas_json),
            "fields": [field.to_payload() for field in template.field_ids],
            "brand": brand.get_editor_data() if brand else False,
            "width": template.canvas_width,
            "height": template.canvas_height,
        }

    def quick_payload(self):
        self.ensure_one()
        self.check_access("read")
        template = self.template_id
        canvas = deepcopy(as_canvas(self.canvas_json))
        if template:
            template.sudo()._ensure_quick_fields()
            stamp_color_keys(template.canvas_json, canvas)
        return {
            "design_id": self.id,
            "name": self.name,
            "revision": self.revision,
            "generated_revision": self.generated_revision,
            "field_values": self.field_values or {},
            "canvas": canvas,
            "fields": [field.to_payload() for field in template.field_ids] if template else [],
            "width": self.canvas_width,
            "height": self.canvas_height,
            "template": template.to_card() if template else False,
        }

    def generate_from_fields(self, values, canvas_json=None, force=False):
        """Validate form values, keep brand locks, and store a new revision."""
        self.ensure_one()
        if (
            self.generated_revision
            and self.revision != self.generated_revision
            and not force
        ):
            raise UserError(_(
                "This design was changed in the advanced editor. Confirm before replacing it with the form. Current revision: %s",
                self.revision,
            ))
        fields_ = self.template_id.field_ids
        cleaned = validate_field_values(fields_, values)
        source = self.template_id.canvas_json or self.canvas_json
        generated, warnings = apply_values_to_canvas(source, fields_, cleaned)
        if canvas_json:
            copy_fitted_font_size(generated, canvas_json)
        result = self.save_canvas(generated, self.revision, meta={"name": self.name})
        self.write({
            "creation_mode": "quick",
            "field_values": cleaned,
            "generated_revision": result["revision"],
        })
        result["warnings"] = warnings
        result["field_values"] = cleaned
        return result

    @api.model
    def create_from_fields(self, template_id, values, name=None, canvas_json=None):
        template = self.env["marketing.design.template"].browse(int(template_id)).exists()
        if not template:
            raise UserError(_("The template no longer exists."))
        template.check_access("read")
        validate_field_values(template.field_ids, values)
        opened = self.create_from_template(template_id)
        design = self.browse(opened["context"]["design_id"])
        if name:
            design.name = name
        design.generate_from_fields(values, canvas_json=canvas_json, force=True)
        return design.action_open_quick()

    def action_open_quick(self):
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "marketing_design_studio.quick",
            "name": self.name,
            "target": "fullscreen",
            "context": {"design_id": self.id},
            "params": {"design_id": self.id},
        }

    def apply_template(self, template_id, expected_revision):
        self.ensure_one()
        template = self.env["marketing.design.template"].browse(int(template_id)).exists()
        if not template:
            raise UserError(_("The template no longer exists."))
        template.check_access("read")
        if not template.published and not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("You can only use published templates."))
        return self._store_canvas(
            template.canvas_json,
            expected_revision=expected_revision,
            extra_vals={
                "template_id": template.id,
                "category_id": template.category_id.id,
                "design_type": template.design_type,
                "size_id": template.size_id.id,
                "canvas_width": template.canvas_width,
                "canvas_height": template.canvas_height,
                "dimension_width": template.dimension_width,
                "dimension_height": template.dimension_height,
                "unit": template.unit,
                "dpi": template.dpi,
                "orientation": template.orientation,
                "thumbnail": template.with_context(bin_size=False).thumbnail,
            },
        )

    def save_canvas(self, canvas_json, expected_revision, thumbnail=None, meta=None):
        self.ensure_one()
        extra = {}
        if meta:
            allowed = {
                "name", "canvas_width", "canvas_height", "dimension_width", "dimension_height",
                "unit", "dpi", "orientation", "size_id", "design_type", "category_id",
            }
            extra = {key: value for key, value in meta.items() if key in allowed and value is not None}
        return self._store_canvas(
            canvas_json,
            expected_revision=expected_revision,
            thumbnail=thumbnail,
            extra_vals=extra,
        )

    def restore_version(self, version_id):
        self.ensure_one()
        version = self.env["marketing.design.version"].browse(int(version_id)).exists()
        if not version or version.design_id != self:
            raise UserError(_("That version does not belong to this design."))
        version.check_access("read")
        return self._store_canvas(version.canvas_json, expected_revision=self.revision)

    def _store_canvas(self, canvas_json, expected_revision, thumbnail=None, extra_vals=None):
        self.ensure_one()
        self.check_access("write")
        if expected_revision is None or int(expected_revision) != self.revision:
            raise UserError(_(
                "This design was saved by someone else. Reload the editor to continue. Current revision: %s",
                self.revision,
            ))
        try:
            canvas = as_canvas(canvas_json)
            assert_no_embedded_images(canvas)
            assert_brand_locks(self.canvas_json, canvas, self.env.user.has_group(GROUP_MANAGER))
        except StudioCheckError as error:
            self._raise_studio_check(error)
        vals = {"canvas_json": canvas, "revision": self.revision + 1}
        if extra_vals:
            vals.update(extra_vals)
        if thumbnail:
            vals["thumbnail"] = thumbnail
        self.write(vals)
        self.env["marketing.design.version"].create({
            "design_id": self.id,
            "revision": self.revision,
            "canvas_json": canvas,
            "user_id": self.env.uid,
        })
        self._trim_versions()
        return {"revision": self.revision, "state": self.state, "name": self.name}

    def _trim_versions(self):
        limit = int(self.env["ir.config_parameter"].sudo().get_param(PARAM_VERSION_LIMIT, "30") or 30)
        if limit <= 0:
            return
        for design in self:
            extra = design.version_ids.sorted("id")[:-limit]
            if extra:
                extra.unlink()

    def get_editor_payload(self):
        self.ensure_one()
        self.check_access("read")
        config = self._config()
        brand = self.env["marketing.design.brand"].search([
            ("company_id", "=", self.company_id.id),
            ("active", "=", True),
        ], limit=1)
        templates = self.env["marketing.design.template"].search([("published", "=", True)], limit=80)
        return {
            "design": self._editor_design(),
            "brand": brand.get_editor_data() if brand else False,
            "templates": [template.to_card() for template in templates],
            "sizes": [
                size.to_payload()
                for size in self.env["marketing.design.size"].search([("active", "=", True)])
            ],
            "categories": self.env["marketing.design.category"].search([]).read(["name", "code"]),
            "versions": [
                {
                    "id": version.id,
                    "revision": version.revision,
                    "author": version.user_id.name,
                    "date": fields.Datetime.to_string(version.create_date),
                }
                for version in self.version_ids.sorted("id", reverse=True)[:30]
            ],
            "approval_mode": config["approval_mode"],
            "block_download": config["block_download"],
            "can_manage": self.env.user.has_group(GROUP_MANAGER),
            "revision": self.revision,
        }

    def _editor_design(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "reference": self.reference,
            "state": self.state,
            "design_type": self.design_type,
            "category_id": self.category_id.id,
            "template_id": self.template_id.id,
            "company_id": self.company_id.id,
            "size_id": self.size_id.id,
            "canvas_width": self.canvas_width,
            "canvas_height": self.canvas_height,
            "dimension_width": self.dimension_width,
            "dimension_height": self.dimension_height,
            "unit": self.unit,
            "dpi": self.dpi,
            "orientation": self.orientation,
            "canvas_json": as_canvas(self.canvas_json),
            "revision": self.revision,
            "rejection_reason": self.rejection_reason or "",
        }

    @api.model
    def get_dashboard_data(self, search=None):
        search = (search or "").strip()
        design_domain = [("name", "ilike", search)] if search else []
        template_domain = [("published", "=", True)]
        category_domain = []
        if search:
            template_domain.append(("name", "ilike", search))
            category_domain.append(("name", "ilike", search))
        recent = self.search(design_domain, limit=8, order="create_date desc")
        templates = self.env["marketing.design.template"].search(template_domain, limit=8, order="write_date desc")
        used = []
        seen = set()
        for design in self.search([("template_id", "!=", False)], order="write_date desc", limit=40):
            if design.template_id.id in seen:
                continue
            if search and search.lower() not in (design.template_id.name or "").lower():
                continue
            seen.add(design.template_id.id)
            used.append(design.template_id)
            if len(used) >= 8:
                break
        categories = []
        for category in self.env["marketing.design.category"].search(category_domain, order="sequence, name"):
            categories.append({
                "id": category.id,
                "name": category.name,
                "code": category.code,
                "count": self.search_count([("category_id", "=", category.id)]),
            })
        sizes = {
            size.code: size
            for size in self.env["marketing.design.size"].search([("active", "=", True)])
        }
        quick = []
        for key, label, code, design_type in QUICK_ACTIONS:
            size = sizes.get(code)
            if not size:
                continue
            quick.append({
                "key": key,
                "label": label,
                "size_code": size.code,
                "design_type": design_type,
                "width": size.width,
                "height": size.height,
                "unit": size.unit,
                "orientation": size.natural_orientation(),
            })
        return {
            "counts": {
                "total": self.search_count([]),
                "draft": self.search_count([("state", "=", "draft")]),
                "pending": self.search_count([("state", "=", "pending")]),
                "approved": self.search_count([("state", "=", "approved")]),
                "published": self.search_count([("state", "=", "published")]),
                "templates": self.env["marketing.design.template"].search_count([("published", "=", True)]),
            },
            "recent_designs": [design._card() for design in recent],
            "recent_templates": [template.to_card() for template in templates],
            "used_templates": [template.to_card() for template in used],
            "categories": categories,
            "quick_actions": quick,
        }

    @api.model
    def get_create_options(self):
        sizes = self.env["marketing.design.size"].search([("active", "=", True)])
        return {
            "sizes": [size.to_payload() for size in sizes],
            "categories": self.env["marketing.design.category"].search([]).read(["name", "code"]),
        }

    def _card(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "reference": self.reference,
            "state": self.state,
            "design_type": self.design_type,
            "category": self.category_id.name or "",
            "has_thumbnail": bool(self.with_context(bin_size=True).thumbnail),
            "write_date": fields.Datetime.to_string(self.write_date),
            "user": self.user_id.name,
        }

    def action_submit(self):
        if self._approval_mode() == "disabled":
            raise UserError(_("The approval workflow is turned off."))
        for design in self:
            if design.state != "draft":
                raise UserError(_("Only draft designs can be submitted."))
            design.message_post(body=_("Submitted for approval."))
            design._notify_managers()
            design.write({"state": "pending", "rejection_reason": False})
        return True

    def action_approve(self):
        self._check_manager()
        for design in self:
            if design.state != "pending":
                raise UserError(_("Only designs pending approval can be approved."))
            design.write({
                "state": "approved",
                "approved_by": self.env.uid,
                "approved_date": fields.Datetime.now(),
                "rejection_reason": False,
            })
            design.activity_feedback(["mail.mail_activity_data_todo"])
            design.message_post(body=_("Design approved."))
        return True

    def action_reject(self, reason=None):
        self._check_manager()
        if not (reason or "").strip():
            raise UserError(_("Add a comment before returning the design."))
        for design in self:
            if design.state != "pending":
                raise UserError(_("Only designs pending approval can be returned."))
            design.write({"state": "draft", "rejection_reason": reason.strip(), "approved_by": False, "approved_date": False})
            design.activity_feedback(["mail.mail_activity_data_todo"])
            design.message_post(body=_("Returned for corrections: %s", reason.strip()))
        return True

    def action_publish(self):
        self._check_manager()
        for design in self:
            if design.state != "approved":
                raise UserError(_("Publish a design only after it has been approved."))
            design.write({"state": "published"})
            design.message_post(body=_("Design published."))
        return True

    def action_save_as_template(self):
        self._check_manager()
        templates = self.env["marketing.design.template"]
        for design in self:
            templates |= self.env["marketing.design.template"].create({
                "name": _("%s template", design.name),
                "category_id": design.category_id.id,
                "description": _("Created from %s", design.reference or design.name),
                "thumbnail": design.with_context(bin_size=False).thumbnail,
                "design_type": design.design_type,
                "size_id": design.size_id.id,
                "canvas_width": design.canvas_width,
                "canvas_height": design.canvas_height,
                "dimension_width": design.dimension_width,
                "dimension_height": design.dimension_height,
                "unit": design.unit,
                "dpi": design.dpi,
                "orientation": design.orientation,
                "canvas_json": design.canvas_json,
                "company_id": design.company_id.id,
                "published": False,
            })
        if len(templates) == 1:
            return {
                "type": "ir.actions.act_window",
                "res_model": "marketing.design.template",
                "res_id": templates.id,
                "view_mode": "form",
                "target": "current",
            }
        return True

    def check_can_export(self):
        config = self._config()
        mode = config["approval_mode"]
        blocked = mode == "required" or (mode == "optional" and config["block_download"])
        if not blocked:
            return True
        for design in self:
            if design.state not in ("approved", "published"):
                raise UserError(_("This design must be approved before it can be downloaded."))
        return True

    def log_export(self, file_format, quality=90, dpi=96, transparent=False, width=0, height=0):
        self.ensure_one()
        self.check_can_export()
        if file_format not in ("png", "jpg", "pdf"):
            raise UserError(_("Choose a PNG, JPG, or PDF export."))
        self.env["marketing.design.export"].create({
            "design_id": self.id,
            "file_format": file_format,
            "quality": quality,
            "dpi": dpi,
            "transparent": bool(transparent),
            "width": width,
            "height": height,
        })
        return True

    def _notify_managers(self):
        self.ensure_one()
        group = self.env.ref("marketing_design_studio.group_marketing_manager", raise_if_not_found=False)
        managers = group.user_ids.filtered(lambda user: self.company_id in user.company_ids) if group else self.env["res.users"]
        if not managers:
            return
        partners = managers.mapped("partner_id")
        self.message_subscribe(partner_ids=partners.ids)
        self.message_post(
            body=_("A design is waiting for approval."),
            partner_ids=partners.ids,
        )
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=managers[0].id,
            summary=_("Review %s", self.name),
        )

    def _check_manager(self):
        if not self.env.user.has_group(GROUP_MANAGER):
            raise AccessError(_("Only a marketing manager can do that."))

    def _check_state_transition(self, vals):
        self._check_state_transition_records(self, vals)

    def _check_state_transition_records(self, records, vals):
        if "state" not in vals:
            return
        new_state = vals["state"]
        is_manager = self.env.user.has_group(GROUP_MANAGER)
        allowed = {
            "draft": {"pending"},
            "pending": {"approved", "draft"},
            "approved": {"published", "draft"},
            "published": {"draft"},
        }
        for design in records:
            if new_state == design.state:
                continue
            if new_state not in allowed.get(design.state, set()):
                raise UserError(_("This status change is not allowed."))
            if not is_manager and not (design.state == "draft" and new_state == "pending"):
                raise AccessError(_("You cannot change the design status."))

    @api.model
    def _approval_mode(self):
        return self._config()["approval_mode"]

    @api.model
    def _config(self):
        params = self.env["ir.config_parameter"].sudo()
        mode = params.get_param(PARAM_APPROVAL_MODE, "optional") or "optional"
        if mode not in ("disabled", "optional", "required"):
            mode = "optional"
        block = params.get_param(PARAM_BLOCK_DOWNLOAD, "False")
        return {
            "approval_mode": mode,
            "block_download": str(block).lower() in ("1", "true", "yes"),
        }
