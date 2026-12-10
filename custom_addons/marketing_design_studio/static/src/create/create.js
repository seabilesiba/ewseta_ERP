/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { Component, onWillStart, useState } from "@odoo/owl";

export class CreateDesign extends Component {
    static template = "marketing_design_studio.Create";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            loading: true,
            busy: false,
            sizes: [],
            categories: [],
            sizeId: false,
            custom: false,
            name: "Untitled design",
            orientation: "portrait",
            categoryId: "",
            width: 1080,
            height: 1080,
            unit: "px",
        });
        onWillStart(async () => {
            const options = await this.orm.call("marketing.design", "get_create_options", []);
            this.state.sizes = options.sizes;
            this.state.categories = options.categories;
            if (options.sizes.length) {
                this.pick(options.sizes[0]);
            }
            this.state.loading = false;
        });
    }

    sheetStyle(size) {
        const width = Number(size.width) || 1;
        const height = Number(size.height) || 1;
        const scaled = Math.max(28, Math.min(72, Math.round(42 * (width / height))));
        return `width:${scaled}px;height:42px`;
    }

    pick(size) {
        this.state.sizeId = size.id;
        this.state.custom = size.is_custom;
        this.state.orientation = size.orientation;
        this.state.width = size.width;
        this.state.height = size.height;
        this.state.unit = size.unit;
        if (!this.state.name || this.state.name === "Untitled design") {
            this.state.name = size.name;
        }
    }

    openQuick() {
        this.action.doAction("marketing_design_studio.action_quick");
    }

    async create() {
        const size = this.state.sizes.find((item) => item.id === this.state.sizeId);
        if (!size) {
            this.notification.add("Choose a canvas size.", { type: "warning" });
            return;
        }
        this.state.busy = true;
        try {
            const result = await this.orm.call("marketing.design", "create_quick", [], {
                size_code: size.code,
                design_type: size.design_type,
                orientation: this.state.orientation,
                name: this.state.name,
                width: this.state.custom ? this.state.width : undefined,
                height: this.state.custom ? this.state.height : undefined,
                unit: this.state.custom ? this.state.unit : undefined,
                category_id: this.state.categoryId ? parseInt(this.state.categoryId, 10) : false,
            });
            await this.action.doAction(result);
        } finally {
            this.state.busy = false;
        }
    }
}

registry.category("actions").add("marketing_design_studio.create", CreateDesign);
