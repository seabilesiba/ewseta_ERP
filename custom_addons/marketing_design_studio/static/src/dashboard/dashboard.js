/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { Component, onWillStart, useState } from "@odoo/owl";

export class MarketingDashboard extends Component {
    static template = "marketing_design_studio.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ loading: true, search: "", data: null });
        this._searchTimer = null;
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.data = await this.orm.call("marketing.design", "get_dashboard_data", [], {
            search: this.state.search,
        });
        this.state.loading = false;
    }

    onSearch(event) {
        this.state.search = event.target.value;
        clearTimeout(this._searchTimer);
        this._searchTimer = setTimeout(() => this.load(), 250);
    }

    openQuick() {
        this.action.doAction("marketing_design_studio.action_quick");
    }

    sheetStyle(action) {
        const width = Number(action.width) || 1;
        const height = Number(action.height) || 1;
        const scaled = Math.max(28, Math.min(72, Math.round(42 * (width / height))));
        return `width:${scaled}px;height:42px`;
    }

    stateLabel(value) {
        return {
            draft: "Draft",
            pending: "Pending",
            approved: "Approved",
            published: "Published",
        }[value] || value || "";
    }

    async quickCreate(action) {
        const result = await this.orm.call("marketing.design", "create_quick", [], {
            size_code: action.size_code,
            design_type: action.design_type,
            orientation: action.orientation,
            name: action.label,
        });
        await this.action.doAction(result);
    }

    async openDesign(id) {
        const result = await this.orm.call("marketing.design", "action_open_editor", [[id]]);
        await this.action.doAction(result);
    }

    async useTemplate(id) {
        const result = await this.orm.call("marketing.design", "create_from_template", [], {
            template_id: id,
        });
        await this.action.doAction(result);
    }

    openDesigns(filter) {
        const domain = filter === "total" ? [] : [["state", "=", filter]];
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Designs",
            res_model: "marketing.design",
            views: [[false, "kanban"], [false, "list"], [false, "form"]],
            domain,
        });
    }

    openTemplates() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Templates",
            res_model: "marketing.design.template",
            views: [[false, "kanban"], [false, "list"], [false, "form"]],
        });
    }

    openCategory(categoryId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Designs",
            res_model: "marketing.design",
            views: [[false, "kanban"], [false, "list"], [false, "form"]],
            domain: [["category_id", "=", categoryId]],
        });
    }
}

registry.category("actions").add("marketing_design_studio.dashboard", MarketingDashboard);
