/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { SurveyForm } from "@survey/interactions/survey_form";
import { initSurveyTheme } from "./survey_theme";

function applySurveyCustomBackground() {
    const wrap = document.getElementById("wrapwrap");
    if (!wrap) {
        return;
    }
    const bgUrl = wrap.dataset.ewSurveyBg;
    if (bgUrl) {
        const cssUrl = `url("${bgUrl}")`;
        wrap.classList.add("ew-survey-has-custom-bg");
        wrap.style.setProperty("--ew-survey-bg-image", cssUrl);
        wrap.style.backgroundImage = cssUrl;
        wrap.style.backgroundSize = "cover";
        wrap.style.backgroundPosition = "center center";
        wrap.style.backgroundRepeat = "no-repeat";
    }
}

function prepareSurveyPage() {
    const wrap = document.getElementById("wrapwrap");
    if (wrap) {
        wrap.classList.add("o_survey_background", "ew-survey-theme");
        applySurveyCustomBackground();
    }
    initSurveyTheme();
    document.querySelectorAll(".o_survey_form button[type='submit']").forEach((btn) => {
        btn.classList.remove("disabled");
        btn.disabled = false;
    });
}

prepareSurveyPage();
document.addEventListener("DOMContentLoaded", prepareSurveyPage);
window.addEventListener("load", () => {
    prepareSurveyPage();
    window.setTimeout(prepareSurveyPage, 100);
});

patch(SurveyForm.prototype, {
    setup() {
        const wrap = document.getElementById("wrapwrap");
        if (wrap) {
            wrap.classList.add("o_survey_background", "ew-survey-theme");
            applySurveyCustomBackground();
        }
        super.setup(...arguments);
        // Never preload survey wallpaper (can hang/start fail).
        this.options.refreshBackground = false;
    },
    async submitForm(options = {}) {
        this._ewsetaEnsureLangSelector();
        return super.submitForm(options);
    },
    async nextScreen(nextScreenPromise, options) {
        const refreshBackground = this.options.refreshBackground;
        this.options.refreshBackground = false;
        try {
            return await super.nextScreen(nextScreenPromise, options);
        } finally {
            this.options.refreshBackground = refreshBackground;
        }
    },
    _ewsetaEnsureLangSelector() {
        if (this.el.querySelector(".o_survey_lang_selector[name='lang_code']")) {
            return;
        }
        const host = this.formEl || this.el;
        if (!host) {
            return;
        }
        const sel = document.createElement("select");
        sel.className = "o_survey_lang_selector d-none";
        sel.name = "lang_code";
        const code = document.documentElement.lang?.replace("-", "_") || "en_US";
        const opt = document.createElement("option");
        opt.value = code;
        opt.selected = true;
        opt.textContent = code;
        sel.appendChild(opt);
        host.appendChild(sel);
    },
    start() {
        try {
            super.start(...arguments);
        } catch (error) {
            console.warn("EWSETA survey: non-fatal SurveyForm.start error", error);
        }
        this.enableSubmitButtons();
    },
    updateNavigationListeners() {
        if (!this.surveyNavigationEl) {
            return;
        }
        super.updateNavigationListeners(...arguments);
    },
});