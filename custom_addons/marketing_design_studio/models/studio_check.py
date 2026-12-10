from odoo import _, models
from odoo.exceptions import UserError


class MarketingStudioCheck(models.AbstractModel):
    _name = "marketing.studio.check"
    _description = "Marketing Studio Content Checks"

    def _raise_studio_check(self, error):
        detail = error.detail or ""
        if error.code == "invalid":
            message = _("The design content is not valid JSON.")
        elif error.code == "brand_lock":
            message = _("Mandatory branding elements cannot be removed or changed.")
        elif error.code == "embedded_image":
            message = _("Images must be stored in the media library. Embedded image data was rejected.")
        elif error.code == "svg_empty":
            message = _("The SVG file is empty.")
        elif error.code == "svg_doctype":
            message = _("This SVG file contains a document type or entity and was rejected.")
        elif error.code == "svg_unreadable":
            message = _("The SVG file could not be read.")
        elif error.code == "svg_root":
            message = _("The file is not an SVG image.")
        elif error.code == "svg_unsafe":
            message = _("This SVG file contains unsafe content (%s) and was rejected.", detail)
        elif error.code == "svg_handler":
            message = _("This SVG file contains event handlers and was rejected.")
        elif error.code == "svg_external":
            message = _("This SVG file contains an external reference and was rejected.")
        elif error.code == "upload_empty":
            message = _("The uploaded file is empty.")
        elif error.code == "upload_decode":
            message = _("The uploaded file could not be decoded.")
        elif error.code == "upload_type":
            message = _("Upload a PNG, JPG, JPEG, WebP, or SVG file.")
        elif error.code == "upload_large":
            message = _("The image resolution is too large.")
        elif error.code == "upload_image":
            message = _("The image file could not be read.")
        else:
            message = _("The file could not be accepted.")
        raise UserError(message) from error
