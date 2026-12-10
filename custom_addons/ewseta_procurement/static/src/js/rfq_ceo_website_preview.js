/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { WebsiteBuilderClientAction } from "@website/client_actions/website_preview/website_builder_action";

patch(WebsiteBuilderClientAction.prototype, {
    get path() {
        const resolved = super.path;
        const ceoHome = session.ew_website_default_path;
        if (ceoHome && resolved === "/") {
            return ceoHome;
        }
        return resolved;
    },
});