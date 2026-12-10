# -*- coding: utf-8 -*-

from werkzeug.urls import url_encode

from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.http import request

from ..models.ir_http import CEO_OFFICE_HOME_PATH


class EwsetaAuthSignupHome(AuthSignupHome):

    def _login_redirect(self, uid, redirect=None):
        user = request.env["res.users"].sudo().browse(uid)
        if user:
            redirect = user._ew_normalize_ceo_office_redirect(redirect)
        return super()._login_redirect(uid, redirect=redirect)

    def _ew_login_query_for_existing_user(self, login):
        user = request.env["res.users"].sudo().search(
            [("login", "=", login), ("state", "!=", "new")],
            limit=1,
        )
        redirect = "/web"
        if user and user._ew_prefers_ceo_office_website_home():
            redirect = CEO_OFFICE_HOME_PATH
        return url_encode({"login": login, "redirect": redirect})

    def web_auth_signup(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()
        if "signup_email" in qcontext:
            user = request.env["res.users"].sudo().search(
                [
                    ("email", "=", qcontext.get("signup_email")),
                    ("state", "!=", "new"),
                ],
                limit=1,
            )
            if user:
                return request.redirect(
                    "/web/login?%s" % self._ew_login_query_for_existing_user(user.login)
                )
        return super().web_auth_signup(*args, **kw)

    def web_auth_reset_password(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()
        if "signup_email" in qcontext:
            user = request.env["res.users"].sudo().search(
                [
                    ("email", "=", qcontext.get("signup_email")),
                    ("state", "!=", "new"),
                ],
                limit=1,
            )
            if user:
                return request.redirect(
                    "/web/login?%s" % self._ew_login_query_for_existing_user(user.login)
                )
        return super().web_auth_reset_password(*args, **kw)