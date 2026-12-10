/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";

import { CanvasController } from "../services/canvas_service";
import { FONT_FAMILIES, loadEditorLibs } from "../services/libs";

export class QuickDesign extends Component {
    static template = "marketing_design_studio.Quick";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.dialog = useService("dialog");
        this.stageRef = useRef("stage");
        this.slotRef = useRef("slot");
        this.state = useState({
            loading: true,
            busy: false,
            categories: [],
            templates: [],
            categoryId: "",
            templateId: false,
            fields: [],
            values: {},
            warnings: [],
            name: "Untitled design",
            designId: false,
            error: "",
            width: 1080,
            height: 1080,
            previews: {},
            fontFamily: "Inter",
            backgroundOpacity: 100,
            headerClear: false,
            footerClear: false,
        });
        this.canvasJson = null;
        this.revision = 0;
        onWillStart(async () => {
            await loadEditorLibs();
            const designId = this.props.action.context?.design_id || this.props.action.params?.design_id;
            if (designId) {
                await this.loadDesign(designId);
            } else {
                await this.loadCatalog();
            }
            this.state.loading = false;
        });
        onMounted(() => {
            this.watchStage();
            this.mountPreview();
        });
        onWillUnmount(() => {
            if (this.fitObserver) {
                this.fitObserver.disconnect();
            }
            if (this.controller) {
                this.controller.dispose();
            }
        });
    }

    async loadCatalog() {
        const data = await this.orm.call("marketing.design", "get_quick_catalog", [], {
            category_id: this.state.categoryId ? parseInt(this.state.categoryId, 10) : false,
        });
        this.state.categories = data.categories;
        this.state.templates = data.templates;
    }

    async loadDesign(designId) {
        const payload = await this.orm.call("marketing.design", "quick_payload", [[designId]]);
        this.state.designId = payload.design_id;
        this.state.name = payload.name;
        this.state.fields = payload.fields;
        const values = { ...payload.field_values };
        for (const field of payload.fields) {
            if (field.field_type === "color" && !values[field.technical_name]) {
                values[field.technical_name] = initialValue(field, payload.canvas);
            }
        }
        this.state.values = values;
        this.canvasJson = payload.canvas;
        this.state.previews = previewsFor(payload.fields, values);
        this.state.fontFamily = fontOnCanvas(payload.canvas);
        Object.assign(this.state, bandState(payload.canvas));
        this.state.width = payload.width;
        this.state.height = payload.height;
        this.revision = payload.revision;
        if (payload.template) {
            this.state.templateId = payload.template.id;
        }
    }

    async pickTemplate(templateId) {
        const payload = await this.orm.call("marketing.design", "get_quick_template", [], {
            template_id: templateId,
        });
        this.canvasJson = payload.canvas;
        this.state.templateId = templateId;
        this.state.fields = payload.fields;
        this.state.width = payload.width;
        this.state.height = payload.height;
        this.state.name = payload.template.name;
        const values = {};
        for (const field of payload.fields) {
            values[field.technical_name] = initialValue(field, payload.canvas);
        }
        this.state.values = values;
        this.state.previews = previewsFor(payload.fields, values);
        this.state.fontFamily = fontOnCanvas(payload.canvas);
        Object.assign(this.state, bandState(payload.canvas));
        await this.mountPreview();
    }

    async mountPreview() {
        const slot = this.slotRef.el;
        if (!slot || !this.canvasJson) {
            return;
        }
        if (this.controller) {
            this.controller.dispose();
            this.controller = null;
        }
        const element = document.createElement("canvas");
        slot.replaceChildren(element);
        this.controller = new CanvasController(element, {
            width: this.state.width,
            height: this.state.height,
            canManage: false,
            onChange: () => {},
            onSelection: () => {},
        });
        await this.controller.load({ version: 1, meta: {}, fabric: this.canvasJson.fabric || this.canvasJson });
        const preview = this.controller.canvas;
        preview.selection = false;
        preview.skipTargetFind = true;
        preview.getObjects().forEach((object) => {
            object.selectable = false;
            object.evented = false;
            object.editable = false;
        });
        this.applyPreview();
        this.applyFont();
        await this.restoreUploads();
        this.fitPreview();
    }

    fontChoices() {
        const fonts = [...FONT_FAMILIES];
        if (this.state.fontFamily && !fonts.includes(this.state.fontFamily)) {
            fonts.unshift(this.state.fontFamily);
        }
        return fonts;
    }

    setFont(family) {
        this.state.fontFamily = family;
        this.applyFont();
    }

    applyFont() {
        if (!this.controller || !this.state.fontFamily) {
            return;
        }
        const textTypes = new Set(["textbox", "text", "i-text"]);
        this.controller.canvas.getObjects().forEach((object) => {
            if (textTypes.has(object.type)) {
                object.set("fontFamily", this.state.fontFamily);
            }
        });
        this.controller.canvas.requestRenderAll();
    }

    isArtwork(field) {
        return field.field_type === "image" || field.field_type === "color";
    }

    hasArtwork() {
        return this.state.fields.some((field) => this.isArtwork(field));
    }

    hasContent() {
        return this.state.fields.some((field) => !this.isArtwork(field));
    }

    previewUrl(name) {
        if (this.state.previews[name]) {
            return this.state.previews[name];
        }
        const mediaId = this.state.values[name];
        return mediaId ? `/marketing_design_studio/media/${mediaId}` : "";
    }

    async uploadForField(field, event) {
        const file = event.target.files && event.target.files[0];
        event.target.value = "";
        if (!file || !this.controller) {
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        try {
            const media = await this.orm.call("marketing.design.media", "create_from_upload", [], {
                name: file.name,
                datas: await fileToBase64(file),
                is_background: field.technical_name === "background",
            });
            this.state.values[field.technical_name] = media.id;
            this.state.previews[field.technical_name] = media.url;
            if (field.technical_name === "background") {
                await this.placeBackground(media.url, media.id);
            } else {
                await this.placeLogo(media.url, media.id);
            }
            this.fitPreview();
        } catch (error) {
            this.state.error = error.data?.message || error.message || "The image could not be uploaded.";
        } finally {
            this.state.busy = false;
        }
    }

    async placeLogo(url, mediaId) {
        const canvas = this.controller.canvas;
        canvas.getObjects().filter((object) => object.mdsFieldKey === "logo").forEach((object) => canvas.remove(object));
        const image = await this.controller.addImage(url, { mediaId, name: "Logo" });
        if (!image) {
            return;
        }
        const maxSide = Math.min(this.controller.baseWidth, this.controller.baseHeight) * 0.22;
        const scale = Math.min(image.scaleX || 1, maxSide / Math.max(image.width || 1, image.height || 1));
        image.set({
            mdsFieldKey: "logo",
            mdsMediaId: mediaId,
            scaleX: scale,
            scaleY: scale,
        });
        image.set({
            left: this.controller.baseWidth - image.getScaledWidth() - 36,
            top: 36,
        });
        image.selectable = false;
        image.evented = false;
        canvas.discardActiveObject();
        canvas.requestRenderAll();
    }

    async placeBackground(url, mediaId) {
        await this.controller.setBackgroundFromUrl(url, { mediaId });
        const image = this.controller.canvas.backgroundImage;
        if (image) {
            image.set({
                mdsFieldKey: "background",
                mdsMediaId: mediaId,
                opacity: this.state.backgroundOpacity / 100,
            });
        }
        this.controller.canvas.requestRenderAll();
    }

    setBackgroundOpacity(value) {
        const next = Math.max(0, Math.min(100, Math.round(Number(value) || 0)));
        this.state.backgroundOpacity = next;
        const image = this.controller && this.controller.canvas.backgroundImage;
        if (image) {
            image.set("opacity", next / 100);
            this.controller.canvas.requestRenderAll();
        }
    }

    bandRole(field) {
        if (!field || field.field_type !== "color") {
            return "";
        }
        const objects = canvasObjects(this.canvasJson);
        if (objects.some((item) => item.mdsColorKey === field.object_key && item.mdsName === "Header band")) {
            return "header";
        }
        if (objects.some((item) => item.mdsColorKey === field.object_key && item.mdsLockId === "brand-footer")) {
            return "footer";
        }
        return "";
    }

    bandCleared(role) {
        return role === "header" ? this.state.headerClear : this.state.footerClear;
    }

    bandLabel(field) {
        return this.bandCleared(this.bandRole(field)) ? "Restore colour" : "Remove colour";
    }

    toggleBand(field) {
        const role = this.bandRole(field);
        if (role === "header") {
            this.state.headerClear = !this.state.headerClear;
        } else if (role === "footer") {
            this.state.footerClear = !this.state.footerClear;
        }
        this.applyPreview();
    }

    async restoreUploads() {
        if (!this.controller) {
            return;
        }
        const backgroundId = this.state.values.background;
        const background = this.controller.canvas.backgroundImage;
        if (backgroundId && (!background || background.mdsMediaId !== backgroundId)) {
            await this.placeBackground(this.previewUrl("background"), backgroundId);
        }
        const logoId = this.state.values.logo;
        const logo = this.controller.canvas.getObjects().find((object) => object.mdsFieldKey === "logo");
        if (logoId && (!logo || logo.mdsMediaId !== logoId)) {
            await this.placeLogo(this.previewUrl("logo"), logoId);
        }
    }

    async extractColors() {
        const url = this.previewUrl("logo");
        const swatches = this.state.fields.filter((field) => field.field_type === "color");
        if (!url) {
            this.state.error = "Upload a logo first.";
            return;
        }
        if (!swatches.length) {
            this.state.error = "This template has no colour slots.";
            return;
        }
        this.state.error = "";
        try {
            const image = await loadHtmlImage(url);
            const colors = dominantColors(image, swatches.length);
            if (!colors.length) {
                this.state.error = "The logo has no colours to extract.";
                return;
            }
            swatches.forEach((field, index) => {
                const color = colors[Math.min(index, colors.length - 1)];
                this.setValue(field.technical_name, color);
            });
        } catch (error) {
            this.state.error = error.message || "The logo colours could not be read.";
        }
    }

    opacityLabel() {
        return `${this.state.backgroundOpacity}%`;
    }

    get sizeLabel() {
        return `${this.state.width} × ${this.state.height} px`;
    }

    watchStage() {
        if (this.fitObserver || !this.stageRef.el) {
            return;
        }
        this.fitObserver = new ResizeObserver(() => this.fitPreview());
        this.fitObserver.observe(this.stageRef.el);
    }

    fitPreview() {
        const stage = this.stageRef.el;
        const slot = this.slotRef.el;
        const wrap = this.controller && this.controller.canvas && this.controller.canvas.wrapperEl;
        if (!stage || !slot || !wrap) {
            return;
        }
        const scale = Math.min(
            (stage.clientWidth - 64) / this.controller.baseWidth,
            (stage.clientHeight - 64) / this.controller.baseHeight,
            1
        );
        const next = Math.max(scale, 0.12);
        slot.style.width = `${Math.round(this.controller.baseWidth * next)}px`;
        slot.style.height = `${Math.round(this.controller.baseHeight * next)}px`;
        wrap.style.transformOrigin = "top left";
        wrap.style.transform = `scale(${next})`;
    }

    visible(field) {
        if (!field.visibility_field) {
            return true;
        }
        return String(this.state.values[field.visibility_field] || "") === String(field.visibility_value || "");
    }

    setValue(name, value) {
        this.state.values[name] = value;
        this.applyPreview();
    }

    applyPreview() {
        if (!this.controller) {
            return;
        }
        const warnings = [];
        const canvas = this.controller.canvas;
        for (const field of this.state.fields) {
            if (!field.object_key || !this.visible(field)) {
                continue;
            }
            if (field.field_type === "image") {
                continue;
            }
            if (field.field_type === "color") {
                const color = String(this.state.values[field.technical_name] || "");
                if (!color) {
                    continue;
                }
                if (field.object_key === "poster") {
                    canvas.backgroundColor = color;
                    continue;
                }
                const role = this.bandRole(field);
                canvas.getObjects().forEach((object) => {
                    if (object.mdsColorKey === field.object_key) {
                        object.set("fill", color);
                        if (role) {
                            object.set("opacity", this.bandCleared(role) ? 0 : 1);
                        }
                    }
                });
                continue;
            }
            const object = canvas.getObjects().find((item) => item.mdsFieldKey === field.object_key);
            if (!object) {
                continue;
            }
            const text = String(this.state.values[field.technical_name] || "");
            object.set("text", text);
            let size = object.fontSize || 32;
            const floor = Math.max(12, Math.round(size * 0.45));
            object.set("fontSize", size);
            while (size > floor && object.height * (object.scaleY || 1) > (object._mdsBox || object.height * 1.4)) {
                size -= 1;
                object.set("fontSize", size);
            }
            if (field.char_limit && text.length > field.char_limit) {
                warnings.push(`${field.name} is longer than the template allows.`);
            }
        }
        const background = canvas.backgroundImage;
        if (background) {
            background.set("opacity", this.state.backgroundOpacity / 100);
        }
        canvas.requestRenderAll();
        this.state.warnings = warnings;
    }

    async save() {
        if (!this.state.templateId && !this.state.designId) {
            this.state.error = "Choose a template first.";
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        this.applyPreview();
        const canvas = this.controller ? this.controller.serialize() : false;
        try {
            if (!this.state.designId) {
                const action = await this.orm.call("marketing.design", "create_from_fields", [], {
                    template_id: this.state.templateId,
                    values: { ...this.state.values },
                    name: this.state.name,
                    canvas_json: canvas || false,
                });
                await this.action.doAction(action);
                return;
            }
            const result = await this.orm.call("marketing.design", "generate_from_fields", [[this.state.designId]], {
                values: { ...this.state.values },
                canvas_json: canvas || false,
                force: false,
            });
            this.revision = result.revision;
            this.state.warnings = result.warnings || this.state.warnings;
        } catch (error) {
            const message = error.data?.message || error.message || "The design could not be saved.";
            if (String(message).includes("advanced editor")) {
                this.dialog.add(ConfirmationDialog, {
                    title: "Replace the canvas?",
                    body: message,
                    confirm: () => this.forceSave(canvas),
                });
            } else {
                this.state.error = message;
            }
        } finally {
            this.state.busy = false;
        }
    }

    async forceSave(canvas) {
        const result = await this.orm.call("marketing.design", "generate_from_fields", [[this.state.designId]], {
            values: { ...this.state.values },
            canvas_json: canvas || false,
            force: true,
        });
        this.revision = result.revision;
    }

    async openEditor() {
        if (!this.state.designId) {
            await this.save();
            return;
        }
        const action = await this.orm.call("marketing.design", "action_open_editor", [[this.state.designId]]);
        await this.action.doAction(action);
    }

    exit() {
        this.action.doAction("marketing_design_studio.action_dashboard");
    }
}

function canvasObjects(canvas) {
    const fabric = (canvas && canvas.fabric) || {};
    const objects = [...(fabric.objects || [])];
    if (fabric.backgroundImage) {
        objects.push(fabric.backgroundImage);
    }
    return objects;
}

function initialValue(field, canvas) {
    if (field.field_type === "image") {
        const match = canvasObjects(canvas).find((item) => item.mdsFieldKey === field.object_key && item.mdsMediaId);
        return match ? match.mdsMediaId : false;
    }
    if (field.field_type === "color") {
        if (field.object_key === "poster") {
            const background = canvas && canvas.fabric && canvas.fabric.background;
            if (typeof background === "string" && background.startsWith("#")) {
                return background;
            }
            return field.default_value || "#f4f7f8";
        }
        const match = canvasObjects(canvas).find((item) => item.mdsColorKey === field.object_key && typeof item.fill === "string");
        return (match && match.fill) || field.default_value || "#12343b";
    }
    const match = canvasObjects(canvas).find((item) => item.mdsFieldKey === field.object_key);
    const text = match && typeof match.text === "string" ? match.text : "";
    return text || field.default_value || "";
}

function bandState(canvas) {
    const objects = canvasObjects(canvas);
    const header = objects.find((item) => item.mdsName === "Header band");
    const footer = objects.find((item) => item.mdsLockId === "brand-footer");
    const image = canvas && canvas.fabric && canvas.fabric.backgroundImage;
    const opacity = image && typeof image.opacity === "number" ? image.opacity : 1;
    return {
        headerClear: !!(header && Number(header.opacity) === 0),
        footerClear: !!(footer && Number(footer.opacity) === 0),
        backgroundOpacity: Math.max(0, Math.min(100, Math.round(opacity * 100))),
    };
}

function fontOnCanvas(canvas) {
    const text = canvasObjects(canvas).find((item) => item.fontFamily && (item.type === "textbox" || item.type === "text" || item.type === "i-text"));
    return (text && text.fontFamily) || "Inter";
}

function previewsFor(fields, values) {
    const previews = {};
    for (const field of fields) {
        if (field.field_type === "image" && values[field.technical_name]) {
            previews[field.technical_name] = `/marketing_design_studio/media/${values[field.technical_name]}`;
        }
    }
    return previews;
}

function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(file);
    });
}

function loadHtmlImage(url) {
    return new Promise((resolve, reject) => {
        const image = new Image();
        image.onload = () => resolve(image);
        image.onerror = () => reject(new Error("The logo could not be read."));
        image.src = url;
    });
}

function dominantColors(image, count) {
    const size = 40;
    const sample = document.createElement("canvas");
    sample.width = size;
    sample.height = size;
    const context = sample.getContext("2d", { willReadFrequently: true });
    context.drawImage(image, 0, 0, size, size);
    const data = context.getImageData(0, 0, size, size).data;
    const buckets = new Map();
    for (let index = 0; index < data.length; index += 4) {
        const red = data[index];
        const green = data[index + 1];
        const blue = data[index + 2];
        const alpha = data[index + 3];
        if (alpha < 200 || (red > 245 && green > 245 && blue > 245)) {
            continue;
        }
        const key = ((red >> 4) << 8) | ((green >> 4) << 4) | (blue >> 4);
        const bucket = buckets.get(key) || { count: 0, red: 0, green: 0, blue: 0 };
        bucket.count += 1;
        bucket.red += red;
        bucket.green += green;
        bucket.blue += blue;
        buckets.set(key, bucket);
    }
    const hex = (value) => Math.round(value).toString(16).padStart(2, "0");
    return [...buckets.values()]
        .sort((left, right) => right.count - left.count)
        .slice(0, count)
        .map((bucket) => `#${hex(bucket.red / bucket.count)}${hex(bucket.green / bucket.count)}${hex(bucket.blue / bucket.count)}`);
}

registry.category("actions").add("marketing_design_studio.quick", QuickDesign);
