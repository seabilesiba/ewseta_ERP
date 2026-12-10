# -*- coding: utf-8 -*-

from odoo import models


class SurveySurvey(models.Model):
    _inherit = "survey.survey"

    def _get_next_page_or_question(self, user_input, page_or_question_id, go_back=False):
        """Resume safely when last_displayed_page_id is a question id but the
        survey is paginated by section (or the question was removed)."""
        pages_or_questions = self._get_pages_or_questions(user_input)
        if page_or_question_id and page_or_question_id not in pages_or_questions.ids:
            question = self.env["survey.question"].browse(page_or_question_id)
            if question.page_id and question.page_id.id in pages_or_questions.ids:
                if not go_back:
                    return question.page_id
                page_or_question_id = question.page_id.id
            elif not go_back:
                return pages_or_questions[:1]
            else:
                return self.env["survey.question"]
        return super()._get_next_page_or_question(user_input, page_or_question_id, go_back)

    def _is_last_page_or_question(self, user_input, page_or_question):
        if not page_or_question:
            return True
        pages_or_questions = self._get_pages_or_questions(user_input)
        if page_or_question.id not in pages_or_questions.ids:
            if page_or_question.page_id and page_or_question.page_id.id in pages_or_questions.ids:
                page_or_question = page_or_question.page_id
            else:
                return not bool(pages_or_questions)
        return super()._is_last_page_or_question(user_input, page_or_question)