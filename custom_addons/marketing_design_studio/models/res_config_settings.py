from odoo import fields, models

from .constants import (
    PARAM_APPROVAL_MODE,
    PARAM_BLOCK_DOWNLOAD,
    PARAM_EXPORT_DPI,
    PARAM_MAX_UPLOAD_MB,
    PARAM_VERSION_LIMIT,
)


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    mds_approval_mode = fields.Selection(
        [
            ("disabled", "Disabled"),
            ("optional", "Optional"),
            ("required", "Required"),
        ],
        string="Approval Workflow",
        default="optional",
        config_parameter=PARAM_APPROVAL_MODE,
    )
    mds_block_download = fields.Boolean(
        string="Block download until approved",
        config_parameter=PARAM_BLOCK_DOWNLOAD,
    )
    mds_max_upload_mb = fields.Integer(
        string="Maximum upload size (MB)",
        default=15,
        config_parameter=PARAM_MAX_UPLOAD_MB,
    )
    mds_default_export_dpi = fields.Integer(
        string="Default export resolution (DPI)",
        default=300,
        config_parameter=PARAM_EXPORT_DPI,
    )
    mds_version_limit = fields.Integer(
        string="Versions kept per design",
        default=30,
        config_parameter=PARAM_VERSION_LIMIT,
    )
