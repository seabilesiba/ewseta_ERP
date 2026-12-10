/** @odoo-module **/

export const EW_SURVEY_THEME_STORAGE = "ew-survey-theme";
export const EW_SURVEY_DARK_CLASS = "ew-survey-dark";

export function getStoredSurveyTheme() {
    try {
        return localStorage.getItem(EW_SURVEY_THEME_STORAGE) === "dark" ? "dark" : "light";
    } catch {
        return "light";
    }
}

export function applySurveyTheme(theme) {
    const html = document.documentElement;
    const isDark = theme === "dark";
    html.classList.toggle(EW_SURVEY_DARK_CLASS, isDark);
    html.dataset.ewSurveyTheme = isDark ? "dark" : "light";
    html.style.colorScheme = isDark ? "dark" : "light";
    // Survey has its own palette; avoid procurement/website dark bleeding in.
    html.classList.remove("ew-proc-dark");
    document.querySelectorAll(".ew-survey-theme-toggle").forEach((btn) => {
        const icon = btn.querySelector("i");
        if (icon) {
            icon.className = isDark ? "fa fa-sun-o" : "fa fa-moon-o";
        }
        const label = isDark ? "Switch to light mode" : "Switch to dark mode";
        btn.setAttribute("aria-label", label);
        btn.title = label;
    });
}

export function bindSurveyThemeToggles() {
    document.querySelectorAll(".ew-survey-theme-toggle").forEach((btn) => {
        if (btn.dataset.ewSurveyThemeBound) {
            return;
        }
        btn.dataset.ewSurveyThemeBound = "1";
        btn.addEventListener("click", (ev) => {
            ev.preventDefault();
            const next =
                document.documentElement.classList.contains(EW_SURVEY_DARK_CLASS) ? "light" : "dark";
            applySurveyTheme(next);
            try {
                localStorage.setItem(EW_SURVEY_THEME_STORAGE, next);
            } catch {
                /* ignore */
            }
        });
    });
}

export function initSurveyTheme() {
    applySurveyTheme(getStoredSurveyTheme());
    bindSurveyThemeToggles();
}

initSurveyTheme();
document.addEventListener("DOMContentLoaded", initSurveyTheme);