/** @odoo-module **/

import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

export class EwSurveyFollowup extends Interaction {
    static selector = ".ew-survey-followup";

    dynamicContent = {
        ".ew-survey-followup__check": {
            "t-on-change": this.onToggle,
        },
    };

    start() {
        this.sync(false);
    }

    onToggle() {
        this.sync(true);
    }

    sync(focus) {
        const checkbox = this.el.querySelector(".ew-survey-followup__check");
        const textarea = this.el.querySelector("textarea");
        if (!checkbox || !textarea) {
            return;
        }
        const open = checkbox.checked && !checkbox.disabled;
        textarea.disabled = !open;
        if (open && focus) {
            textarea.focus();
        }
    }
}

registry
    .category("public.interactions")
    .add("ewseta_survey.followup", EwSurveyFollowup);
