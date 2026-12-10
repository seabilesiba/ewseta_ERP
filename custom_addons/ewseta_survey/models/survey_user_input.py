# -*- coding: utf-8 -*-

from odoo import models


class SurveyUserInput(models.Model):
    _inherit = "survey.user_input"

    def _save_lines(self, question, answer, comment=None, overwrite_existing=True):
        """One-page surveys submit every answer in a single POST.

        If validation fails once, lines already exist; a second submit must be
        able to update them. Test participations should be repeatable too.
        """
        survey = self.survey_id
        if not overwrite_existing and (
            self.test_entry or survey.questions_layout == "one_page"
        ):
            overwrite_existing = True
        return super()._save_lines(
            question, answer, comment, overwrite_existing=overwrite_existing
        )