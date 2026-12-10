/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { Component, onWillStart, useState } from "@odoo/owl";

export class EmailBuilder extends Component {
    static template = "marketing_campaign_studio.Builder";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            busy: false,
            error: "",
            types: [],
            templates: [],
            fields: [],
            sections: [],
            values: {},
            html: "",
            preview: "desktop",
            id: false,
            name: "Untitled communication",
            subject: "",
            previewText: "",
            typeId: "",
            templateId: "",
            state: "draft",
            look: this.blankLook(),
            previewVersion: 0,
        });
        onWillStart(() => this.load());
    }

    async load() {
        const catalog = await this.orm.call("marketing.communication", "builder_catalog", []);
        this.state.types = catalog.types;
        this.state.templates = catalog.templates;
        const id = this.props.action.context?.communication_id || this.props.action.params?.communication_id;
        if (id) {
            const payload = await this.orm.call("marketing.communication", "builder_payload", [[id]]);
            this.applyPayload(payload);
            const preview = await this.orm.call("marketing.communication", "render_preview", [[id]]);
            this.state.html = preview.html;
            this.state.previewVersion += 1;
        }
        this.state.loading = false;
    }

    applyPayload(payload) {
        this.state.id = payload.id;
        this.state.name = payload.name;
        this.state.subject = payload.subject;
        this.state.previewText = payload.preview_text;
        this.state.typeId = payload.type_id;
        this.state.templateId = payload.template_id;
        this.state.fields = payload.fields;
        const stored = { ...(payload.field_values || {}) };
        const look = stored.look && typeof stored.look === "object" ? stored.look : {};
        delete stored.look;
        this.state.values = stored;
        this.state.look = Object.assign(this.blankLook(), look);
        this.state.sections = payload.sections || [];
        this.state.state = payload.state;
        if (payload.html) {
            this.state.html = payload.html;
            this.state.previewVersion += 1;
        }
    }

    isActive(template) {
        return String(this.state.templateId) === String(template.id);
    }

    stateLabel() {
        return {
            draft: "Draft",
            pending: "Pending",
            approved: "Approved",
            published: "Published",
        }[this.state.state] || this.state.state || "";
    }

    visibleTemplates() {
        if (!this.state.typeId) {
            return this.state.templates;
        }
        return this.state.templates.filter((template) => String(template.type_id) === String(this.state.typeId));
    }

    async pickTemplate(templateId) {
        const payload = await this.orm.call("marketing.communication", "builder_template", [], {
            template_id: templateId,
        });
        this.state.templateId = templateId;
        this.state.typeId = payload.template.type_id;
        this.state.fields = payload.fields;
        const values = {};
        for (const field of payload.fields) {
            values[field.technical_name] = this.state.values[field.technical_name] || field.default_value || "";
        }
        this.state.values = values;
        if (!this.state.subject) {
            this.state.subject = payload.template.name;
        }
        if (payload.template.header_color) {
            this.state.look.header_color = payload.template.header_color;
        }
        await this.refreshPreview();
    }

    blankLook() {
        return {
            page_color: "#e8eef0",
            card_color: "#ffffff",
            text_color: "#102226",
            header_color: "#12343b",
            header_text_color: "#f7fbfc",
            footer_color: "#f4f7f8",
            footer_text_color: "#3d555c",
            header_text: "",
            heading: "",
            subheading: "",
            body_text: "",
            footer_text: "",
            logo_id: false,
            background_id: false,
        };
    }

    setLook(key, event) {
        this.state.look[key] = event.target.value;
        this.schedulePreview();
    }

    async uploadLook(key, event) {
        const file = event.target.files && event.target.files[0];
        event.target.value = "";
        if (!file) {
            return;
        }
        const datas = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
            reader.onerror = () => reject(reader.error);
            reader.readAsDataURL(file);
        });
        const media = await this.orm.call("marketing.design.media", "create_from_upload", [], {
            name: file.name,
            datas,
            is_background: key === "background_id",
        });
        this.state.look[key] = media.id;
        this.schedulePreview();
    }

    clearLook(key) {
        this.state.look[key] = key.endsWith("_id") ? false : "";
        this.schedulePreview();
    }

    setValue(name, value) {
        this.state.values[name] = value;
        this.schedulePreview();
    }

    schedulePreview() {
        clearTimeout(this._previewTimer);
        this._previewTimer = setTimeout(() => this.refreshPreview(), 200);
    }

    async refreshPreview() {
        if (!this.state.templateId) {
            this.state.html = "";
            return;
        }
        try {
            const result = await this.orm.call("marketing.communication", "preview_builder", [], {
                values: this.payload(),
            });
            this.state.html = result.html || "";
            this.state.previewVersion += 1;
            this.state.error = "";
        } catch (error) {
            this.state.error = error.data?.message || error.message || "The preview could not be built.";
        }
    }

    addSection() {
        this.state.sections.push({
            title: "",
            text: "",
            link_label: "Read more",
            link_url: "",
            image_media_id: false,
            sequence: this.state.sections.length + 1,
        });
        this.schedulePreview();
    }

    removeSection(index) {
        this.state.sections.splice(index, 1);
        this.schedulePreview();
    }

    moveSection(index, direction) {
        const next = index + direction;
        if (next < 0 || next >= this.state.sections.length) {
            return;
        }
        const rows = this.state.sections;
        const current = rows[index];
        rows[index] = rows[next];
        rows[next] = current;
        this.schedulePreview();
    }

    payload() {
        return {
            name: this.state.name,
            subject: this.state.subject || this.state.name,
            preview_text: this.state.previewText,
            type_id: this.state.typeId ? parseInt(this.state.typeId, 10) : false,
            template_id: this.state.templateId ? parseInt(this.state.templateId, 10) : false,
            field_values: { ...this.state.values },
            look: { ...this.state.look },
            sections: this.state.sections.map((section) => ({ ...section })),
        };
    }

    async editInMailing() {
        this.state.busy = true;
        this.state.error = "";
        try {
            if (!this.state.templateId) {
                this.state.error = "Choose a template first.";
                return;
            }
            const values = this.payload();
            const result = this.state.id
                ? await this.orm.call("marketing.communication", "save_builder", [[this.state.id]], { values, strict: false })
                : await this.orm.call("marketing.communication", "create_from_builder", [], { values, strict: false });
            this.applyPayload(result);
            const action = await this.orm.call("marketing.communication", "action_open_mailing", [[this.state.id]]);
            await this.action.doAction(action);
        } catch (error) {
            this.state.error = error.data?.message || error.message || "Email Marketing could not be opened.";
        } finally {
            this.state.busy = false;
        }
    }

    async save() {
        this.state.busy = true;
        this.state.error = "";
        try {
            const values = this.payload();
            const result = this.state.id
                ? await this.orm.call("marketing.communication", "save_builder", [[this.state.id]], { values })
                : await this.orm.call("marketing.communication", "create_from_builder", [], { values });
            this.applyPayload(result);
        } catch (error) {
            this.state.error = error.data?.message || error.message || "The communication could not be saved.";
        } finally {
            this.state.busy = false;
        }
    }

    exit() {
        this.action.doAction("marketing_campaign_studio.action_communication_my");
    }
}

registry.category("actions").add("marketing_campaign_studio.builder", EmailBuilder);
