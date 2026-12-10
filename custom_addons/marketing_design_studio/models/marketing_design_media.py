import base64
import io

from PIL import Image, UnidentifiedImageError

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .errors import StudioCheckError
from .svg_security import validate_svg


class MarketingDesignMedia(models.Model):
    _name = "marketing.design.media"
    _inherit = ["marketing.studio.check"]
    _description = "Marketing Media"
    _order = "create_date desc, id desc"

    name = fields.Char(required=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    category_id = fields.Many2one("marketing.design.category", string="Category")
    tags = fields.Char(help="Comma-separated tags used by search.")
    description = fields.Text()
    image = fields.Binary(required=True, attachment=True)
    mimetype = fields.Char(readonly=True)
    file_size = fields.Integer(string="File Size", readonly=True)
    width = fields.Integer(readonly=True)
    height = fields.Integer(readonly=True)
    file_format = fields.Char(string="Format", readonly=True)
    user_id = fields.Many2one("res.users", string="Uploaded By", default=lambda self: self.env.user, index=True)
    is_background = fields.Boolean(string="Background")
    is_approved_background = fields.Boolean(string="Company-Approved Background")
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        cleaned = []
        for vals in vals_list:
            vals = dict(vals)
            if vals.get("image"):
                vals.update(self._prepare_upload(vals["name"], vals["image"]))
            company_id = vals.get("company_id") or self.env.company.id
            if company_id not in self.env.companies.ids:
                raise UserError(_("You cannot upload media for a company you cannot access."))
            vals["company_id"] = company_id
            if not self.env.user.has_group("marketing_design_studio.group_marketing_manager"):
                vals["user_id"] = self.env.uid
                vals["is_approved_background"] = False
            cleaned.append(vals)
        return super().create(cleaned)

    def write(self, vals):
        vals = dict(vals)
        if vals.get("image"):
            name = vals.get("name") or self[:1].name or "upload"
            vals.update(self._prepare_upload(name, vals["image"]))
        if not self.env.user.has_group("marketing_design_studio.group_marketing_manager"):
            vals.pop("is_approved_background", None)
            vals["user_id"] = self.env.uid
        return super().write(vals)

    @api.model
    def create_from_upload(self, name, datas, company_id=None, is_background=False, tags=None, category_id=None):
        media = self.create({
            "name": name or _("Upload"),
            "image": datas,
            "company_id": company_id or self.env.company.id,
            "is_background": bool(is_background),
            "tags": tags or False,
            "category_id": category_id or False,
        })
        return media.to_payload()

    def to_payload(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "mimetype": self.mimetype,
            "file_size": self.file_size,
            "file_format": self.file_format,
            "tags": self.tags or "",
            "is_background": self.is_background,
            "is_approved_background": self.is_approved_background,
            "url": "/marketing_design_studio/media/%s" % self.id,
            "uploaded_by": self.user_id.name,
            "create_date": fields.Datetime.to_string(self.create_date),
        }

    @api.model
    def search_library(self, query=None, kind=None, limit=60):
        domain = [("active", "=", True)]
        if query:
            domain += ["|", ("name", "ilike", query), ("tags", "ilike", query)]
        if kind == "background":
            domain.append(("is_background", "=", True))
        elif kind == "approved_background":
            domain.append(("is_approved_background", "=", True))
        records = self.search(domain, limit=limit or 60, order="create_date desc")
        return [record.to_payload() for record in records]

    @api.model
    def _prepare_upload(self, name, datas):
        try:
            raw = _decode_base64(datas)
        except StudioCheckError as error:
            self._raise_studio_check(error)
        max_mb = int(self.env["ir.config_parameter"].sudo().get_param(
            "marketing_design_studio.max_upload_mb", "15"
        ) or 15)
        if len(raw) > max_mb * 1024 * 1024:
            raise UserError(_("The file is larger than the %s MB upload limit.", max_mb))
        kind = _detect_kind(raw)
        if not kind:
            raise UserError(_("Upload a PNG, JPG, JPEG, WebP, or SVG file."))
        if kind == "svg":
            try:
                cleaned = validate_svg(raw)
            except StudioCheckError as error:
                self._raise_studio_check(error)
            return {
                "image": base64.b64encode(cleaned),
                "mimetype": "image/svg+xml",
                "file_format": "svg",
                "file_size": len(cleaned),
                "width": 0,
                "height": 0,
                "name": name or "image.svg",
            }
        try:
            processed, width, height, mimetype = _reencode_raster(raw, kind)
        except StudioCheckError as error:
            self._raise_studio_check(error)
        return {
            "image": base64.b64encode(processed),
            "mimetype": mimetype,
            "file_format": "jpg" if kind == "jpg" else kind,
            "file_size": len(processed),
            "width": width,
            "height": height,
            "name": name or ("image.%s" % ("jpg" if kind == "jpg" else kind)),
        }

    @api.constrains("file_format")
    def _check_file_format(self):
        allowed = {"png", "jpg", "jpeg", "webp", "svg"}
        for media in self:
            if media.file_format and media.file_format.lower() not in allowed:
                raise ValidationError(_("This file format is not allowed."))


def _decode_base64(datas):
    if not datas:
        raise StudioCheckError("upload_empty")
    if isinstance(datas, str):
        payload = datas.split(",", 1)[-1]
        try:
            return base64.b64decode(payload, validate=True)
        except Exception as error:
            raise StudioCheckError("upload_decode") from error
    if isinstance(datas, bytes):
        try:
            return base64.b64decode(datas, validate=True)
        except Exception:
            return datas
    raise StudioCheckError("upload_decode")


def _detect_kind(raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(raw) >= 12 and raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "webp"
    sample = raw.lstrip()[:800].lower()
    if sample.startswith(b"<svg") or (sample.startswith(b"<?xml") and b"<svg" in sample):
        return "svg"
    return None


def _reencode_raster(raw, kind):
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image.load()
            if image.width * image.height > 50_000_000:
                raise StudioCheckError("upload_large")
            width, height = image.size
            output = io.BytesIO()
            if kind == "jpg":
                if image.mode not in ("RGB", "L"):
                    image = image.convert("RGB")
                image.save(output, format="JPEG", quality=90)
                return output.getvalue(), width, height, "image/jpeg"
            if kind == "png":
                image.save(output, format="PNG")
                return output.getvalue(), width, height, "image/png"
            if image.mode == "P":
                image = image.convert("RGBA")
            image.save(output, format="WEBP", quality=90)
            return output.getvalue(), width, height, "image/webp"
    except StudioCheckError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as error:
        raise StudioCheckError("upload_image") from error
