from werkzeug.urls import url_encode, url_parse

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .ir_http import CEO_OFFICE_HOME_PATH


class ResPartner(models.Model):
    _inherit = "res.partner"

    ew_service_provider = fields.Boolean(
        string="EWSETA service provider",
        help="Flag on the company (including SITA imports). Matching transversal RFQs/RFPs are emailed to this contact; login is not required to apply.",
    )
    ew_service_category_ids = fields.Many2many(
        "ew.service.category",
        "res_partner_ew_service_category_rel",
        "partner_id",
        "category_id",
        string="Service categories",
        help="Used to match transversal RFQs/RFPs when EWSETA selects the same categories.",
    )
    ew_province_ids = fields.Many2many(
        "res.country.state",
        "res_partner_ew_province_rel",
        "partner_id",
        "state_id",
        string="Provinces of operation",
        domain="[('country_id.code', '=', 'ZA')]",
        help="Used with service categories to determine transversal RFQ/RFP invitations.",
    )
    ew_sita_rfb1183_no = fields.Char(
        string="SITA RFB1183 no.",
        index=True,
        copy=False,
        help="SITA RFB1183 panel number. Used to re-import approved ICT providers without duplicates.",
    )

    def _ew_procurement_provider_active(self):
        """True when this partner is an active registered service provider."""
        self.ensure_one()
        if not self.ew_service_provider or not self.active:
            return False
        group = self.env.ref(
            "ewseta_procurement.group_service_provider",
            raise_if_not_found=False,
        )
        if not group:
            return False
        users = self.env["res.users"].sudo().search([
            ("partner_id", "=", self.id),
            ("active", "=", True),
        ])
        return any(group in u.group_ids for u in users)

    def _ew_sync_linked_users_procurement_access(self):
        users = self.env["res.users"].sudo().search([
            ("partner_id", "in", self.ids),
            ("active", "=", True),
            ("share", "=", False),
        ])
        users._ew_sync_procurement_access()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "ew_sita_rfb1183_no" in vals:
                vals["ew_sita_rfb1183_no"] = (
                    (vals.get("ew_sita_rfb1183_no") or "").strip() or False
                )
        partners = super().create(vals_list)
        if any(v.get("ew_service_provider") for v in vals_list):
            partners.filtered("ew_service_provider")._ew_sync_linked_users_procurement_access()
        return partners

    @api.constrains("ew_sita_rfb1183_no", "is_company")
    def _check_ew_sita_rfb1183_no_unique(self):
        for partner in self:
            number = (partner.ew_sita_rfb1183_no or "").strip()
            if not number or not partner.is_company:
                continue
            duplicates = self.search_count([
                ("id", "!=", partner.id),
                ("is_company", "=", True),
                ("ew_sita_rfb1183_no", "=", number),
            ])
            if duplicates:
                raise ValidationError(
                    _("SITA RFB1183 number %(number)s is already used on another company.")
                    % {"number": number}
                )

    @api.constrains(
        "ew_service_provider",
        "ew_service_category_ids",
        "ew_province_ids",
    )
    def _check_ew_service_provider_profile(self):
        for partner in self:
            if not partner.ew_service_provider:
                continue
            if not partner.ew_service_category_ids:
                raise ValidationError(
                    _(
                        "Registered service provider “%(name)s” needs at least one "
                        "service category so transversal RFQs/RFPs can target them."
                    )
                    % {"name": partner.display_name}
                )
            if not partner.ew_province_ids:
                raise ValidationError(
                    _(
                        "Registered service provider “%(name)s” needs at least one "
                        "province of operation for transversal matching."
                    )
                    % {"name": partner.display_name}
                )

    def write(self, vals):
        if "ew_sita_rfb1183_no" in vals:
            vals["ew_sita_rfb1183_no"] = (
                (vals.get("ew_sita_rfb1183_no") or "").strip() or False
            )
        res = super().write(vals)
        if "ew_service_provider" in vals:
            self._ew_sync_linked_users_procurement_access()
        return res

    @api.model
    def _ew_ceo_office_signup_token_active(self, token):
        if not token:
            return False
        try:
            partner = self.sudo()._signup_retrieve_partner(token, check_validity=False)
        except Exception:
            return False
        user = partner.user_ids[:1]
        return bool(user and user._ew_prefers_ceo_office_website_home())

    @api.model
    def _ew_signup_url_with_redirect(self, signup_url, redirect_path):
        if not signup_url:
            return signup_url
        parsed = url_parse(signup_url)
        query = parsed.decode_query()
        if query.get("redirect"):
            return signup_url
        query["redirect"] = redirect_path
        return parsed.replace(query=url_encode(query)).to_url()

    def _get_signup_url_for_action(
        self, url=None, action=None, view_type=None, menu_id=None, res_id=None, model=None
    ):
        res = super()._get_signup_url_for_action(
            url=url,
            action=action,
            view_type=view_type,
            menu_id=menu_id,
            res_id=res_id,
            model=model,
        )
        if url or action:
            return res
        for partner in self:
            signup_url = res.get(partner.id)
            if not signup_url:
                continue
            user = partner.user_ids[:1]
            if user and user._ew_prefers_ceo_office_website_home():
                res[partner.id] = self._ew_signup_url_with_redirect(
                    signup_url, CEO_OFFICE_HOME_PATH
                )
        return res
