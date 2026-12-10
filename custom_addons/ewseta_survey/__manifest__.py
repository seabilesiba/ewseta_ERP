# -*- coding: utf-8 -*-
{
    "name": "EWSETA Survey",
    "version": "19.0.1.8.21",
    "author": "EWSETA",
    "license": "LGPL-3",
    "category": "Marketing/Surveys",
    "summary": "EWSETA-branded survey take experience and questions list pager",
    "depends": ["survey"],
    "data": [
        "views/survey_survey_views.xml",
        "views/survey_take_templates.xml",
        "views/survey_print_templates.xml",
        "views/survey_results_templates.xml",
        "views/survey_session_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ewseta_survey/static/src/js/question_page_pager.js",
            "ewseta_survey/static/src/scss/survey_questions_list.scss",
        ],
        "survey.survey_assets": [
            "ewseta_survey/static/src/js/survey_theme.js",
            "ewseta_survey/static/src/js/survey_take_bootstrap.js",
            "ewseta_survey/static/src/scss/survey_take.scss",
            "ewseta_survey/static/src/scss/survey_print.scss",
            "ewseta_survey/static/src/scss/survey_results.scss",
            "ewseta_survey/static/src/js/survey_followup.js",
        ],
        "survey.survey_user_input_session_assets": [
            "ewseta_survey/static/src/js/survey_theme.js",
            "ewseta_survey/static/src/scss/survey_take.scss",
            "ewseta_survey/static/src/scss/survey_session.scss",
        ],
    },
    "installable": True,
    "application": False,
}
