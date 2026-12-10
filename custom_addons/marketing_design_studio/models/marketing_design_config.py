from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .constants import (
    PARAM_APPROVAL_MODE,
    PARAM_BLOCK_DOWNLOAD,
    PARAM_EXPORT_DPI,
    PARAM_MAX_UPLOAD_MB,
    PARAM_VERSION_LIMIT,
)


class MarketingDesignConfig(models.TransientModel):
    """Settings screen for marketing administrators.

    res.config.settings is restricted to system administrators. This wizard
    writes the same configuration parameters without exposing the rest of
    the Odoo settings.
    """

    _name = "marketing.design.config"
    _description = "Marketing Design Settings"

    approval_mode = fields.Selection(
        [
            ("disabled", "Disabled"),
            ("optional", "Optional"),
            ("required", "Required"),
        ],
        string="Approval Workflow",
        required=True,
        default="optional",
    )
    block_download = fields.Boolean(string="Block download until approved")
    max_upload_mb = fields.Integer(string="Maximum upload size (MB)", default=15)
    default_export_dpi = fields.Integer(string="Default export resolution (DPI)", default=300)
    version_limit = fields.Integer(string="Versions kept per design", default=30)

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        params = self.env["ir.config_parameter"].sudo()
        values.update({
            "approval_mode": params.get_param(PARAM_APPROVAL_MODE, "optional") or "optional",
            "block_download": str(params.get_param(PARAM_BLOCK_DOWNLOAD, "False")).lower() in ("1", "true", "yes"),
            "max_upload_mb": int(params.get_param(PARAM_MAX_UPLOAD_MB, "15") or 15),
            "default_export_dpi": int(params.get_param(PARAM_EXPORT_DPI, "300") or 300),
            "version_limit": int(params.get_param(PARAM_VERSION_LIMIT, "30") or 30),
        })
        return values

    def action_save(self):
        self.ensure_one()
        if self.max_upload_mb <= 0 or self.max_upload_mb > 100:
            raise UserError(_("Set the upload limit between 1 and 100 MB."))
        if self.default_export_dpi < 72 or self.default_export_dpi > 600:
            raise UserError(_("Set the export resolution between 72 and 600 DPI."))
        if self.version_limit < 1 or self.version_limit > 100:
            raise UserError(_("Keep between 1 and 100 versions."))
        params = self.env["ir.config_parameter"].sudo()
        params.set_param(PARAM_APPROVAL_MODE, self.approval_mode)
        params.set_param(PARAM_BLOCK_DOWNLOAD, "True" if self.block_download else "False")
        params.set_param(PARAM_MAX_UPLOAD_MB, str(self.max_upload_mb))
        params.set_param(PARAM_EXPORT_DPI, str(self.default_export_dpi))
        params.set_param(PARAM_VERSION_LIMIT, str(self.version_limit))
        return {"type": "ir.actions.act_window_close"}
