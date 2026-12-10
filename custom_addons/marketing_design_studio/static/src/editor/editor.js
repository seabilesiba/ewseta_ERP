/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";

import { AutosaveController } from "../services/autosave_service";
import { CanvasController } from "../services/canvas_service";
import { exportDesign } from "../services/export_service";
import { bindEditorShortcuts } from "../services/keyboard_service";
import { FONT_FAMILIES, loadEditorLibs } from "../services/libs";
import { EDITOR_SECTIONS, LeftPanel } from "./left_panel";
import { PropertiesPanel, toHex } from "./properties_panel";

const SHAPES = ["rect", "rounded", "circle", "triangle", "line", "arrow", "star", "frame", "dots"];
const SOCIALS = ["facebook", "instagram", "linkedin", "whatsapp", "x"];

export class DesignEditor extends Component {
    static template = "marketing_design_studio.Editor";
    static components = { LeftPanel, PropertiesPanel };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.canvasRef = useRef("canvas");
        this.slotRef = useRef("slot");
        this.fileRef = useRef("file");
        this.sections = EDITOR_SECTIONS;
        this.shapes = SHAPES;
        this.socials = SOCIALS;
        this.fonts = FONT_FAMILIES;
        this.toHex = toHex;
        this.state = useState({
            ready: false,
            error: "",
            name: "Untitled design",
            saveStatus: "saved",
            panel: "text",
            leftCollapsed: false,
            rightCollapsed: false,
            preview: false,
            grid: false,
            snap: true,
            zoom: 1,
            selection: { type: "none" },
            layers: [],
            templates: [],
            media: [],
            brand: false,
            canManage: false,
            lockBrand: false,
            approvalMode: "optional",
            design: null,
            sizes: [],
            versions: [],
            transparent: false,
            gradientStart: "#12343b",
            gradientEnd: "#e3b23c",
            qrText: "https://example.com",
            exportOpen: false,
            resizeOpen: false,
            historyOpen: false,
            rejectOpen: false,
            rejectReason: "",
            exporting: false,
            exportForm: { fileName: "design", format: "png", quality: 90, dpi: 96, transparent: false },
        });
        onWillStart(async () => {
            await loadEditorLibs();
            await this.loadPayload();
        });
        onMounted(async () => {
            await this.mountCanvas();
            this._unbindKeys = bindEditorShortcuts({
                save: () => this.saveNow(),
                undo: () => this.undo(),
                redo: () => this.redo(),
                copy: () => this.controller && this.controller.copy(),
                paste: () => this.controller && this.controller.paste(),
                duplicate: () => this.duplicate(),
                selectAll: () => this.controller && this.controller.selectAll(),
                remove: () => this.removeSelection(),
                nudge: (dx, dy) => this.controller && this.controller.nudge(dx, dy),
                isEditingText: () => this.controller && this.controller.isEditingText(),
            });
            this.autosave = new AutosaveController({
                onSave: () => this.persist(false),
                onStatus: (status, message) => {
                    this.state.saveStatus = status;
                    this.state.error = status === "error" ? message : "";
                },
            });
        });
        onWillUnmount(() => {
            if (this._unbindKeys) {
                this._unbindKeys();
            }
            if (this.autosave) {
                this.autosave.dispose();
            }
            if (this.controller) {
                this.controller.dispose();
            }
        });
    }

    get designId() {
        const context = this.props.action.context || {};
        const params = this.props.action.params || {};
        return context.design_id || params.design_id;
    }

    get statusLabel() {
        return { saved: "Saved", saving: "Saving…", unsaved: "Unsaved changes", error: "Save failed" }[this.state.saveStatus] || "";
    }

    get dimensionLabel() {
        const design = this.state.design;
        if (!design) {
            return "";
        }
        return `${design.dimension_width} × ${design.dimension_height} ${design.unit} · ${design.canvas_width} × ${design.canvas_height} px`;
    }

    get zoomLabel() {
        return `${Math.round(this.state.zoom * 100)}%`;
    }

    async loadPayload() {
        if (!this.designId) {
            this.state.error = "Open a design from the dashboard before using the editor.";
            return;
        }
        const payload = await this.orm.call("marketing.design", "get_editor_payload", [[this.designId]]);
        this.state.design = payload.design;
        this.state.name = payload.design.name;
        this.state.templates = payload.templates;
        this.state.brand = payload.brand || false;
        this.state.canManage = payload.can_manage;
        this.state.approvalMode = payload.approval_mode;
        this.state.sizes = payload.sizes;
        this.state.versions = payload.versions;
        this.state.exportForm.fileName = payload.design.name;
        this.state.exportForm.dpi = payload.design.dpi || 96;
        this.revision = payload.revision;
    }

    async mountCanvas() {
        if (!this.state.design || !this.canvasRef.el) {
            return;
        }
        const design = this.state.design;
        this.controller = new CanvasController(this.canvasRef.el, {
            width: design.canvas_width,
            height: design.canvas_height,
            canManage: this.state.canManage,
            onChange: () => {
                if (this.autosave) {
                    this.autosave.markDirty();
                }
                this.refreshSelection();
            },
            onSelection: (selection, layers) => {
                this.state.selection = selection;
                this.state.layers = layers;
            },
        });
        await this.controller.load(design.canvas_json);
        this.state.ready = true;
        this.state.transparent = !!design.canvas_json.meta?.transparent;
        this.applyZoom(1);
        this.fit();
        await this.searchMedia("");
    }

    refreshSelection() {
        if (!this.controller) {
            return;
        }
        this.state.selection = this.controller.selectionSnapshot();
        this.state.layers = this.controller.getLayers();
        this.state.transparent = this.controller.transparent;
    }

    applyZoom(zoom) {
        const next = Math.min(3, Math.max(0.1, zoom));
        this.state.zoom = next;
        const slot = this.slotRef.el;
        const wrap = this.controller.canvas.wrapperEl;
        slot.style.width = `${this.controller.baseWidth * next}px`;
        slot.style.height = `${this.controller.baseHeight * next}px`;
        wrap.style.transformOrigin = "top left";
        wrap.style.transform = `scale(${next})`;
    }

    zoomBy(delta) {
        this.applyZoom(this.state.zoom + delta);
    }

    fit() {
        const stage = this.slotRef.el.parentElement;
        const scale = Math.min(
            (stage.clientWidth - 64) / this.controller.baseWidth,
            (stage.clientHeight - 64) / this.controller.baseHeight
        );
        this.applyZoom(Math.min(Math.max(scale, 0.1), 1.5));
    }

    setPanel(panel) {
        this.state.panel = panel;
        this.state.leftCollapsed = false;
        if (panel === "photos") {
            this.searchMedia(this._mediaQuery || "", null);
        } else if (panel === "uploads") {
            this.searchMedia(this._mediaQuery || "", null);
        } else if (panel === "backgrounds") {
            this.searchMedia(this._mediaQuery || "", "background");
        }
    }

    addText(preset) {
        this.controller.addText(preset);
    }

    addShape(kind) {
        this.controller.addShape(kind);
    }

    addSocial(kind) {
        this.controller.addSocial(kind);
    }

    async applyTemplate(templateId) {
        this.confirm("Use this template?", "The current canvas will be replaced by a copy of the template.", async () => {
            await this.persist(true);
            const result = await this.orm.call("marketing.design", "apply_template", [[this.designId]], {
                template_id: templateId,
                expected_revision: this.revision,
            });
            this.revision = result.revision;
            await this.loadPayload();
            await this.controller.load(this.state.design.canvas_json);
            this.controller.resize(this.state.design.canvas_width, this.state.design.canvas_height);
            this.fit();
        });
    }

    async searchMedia(query, kind) {
        this._mediaQuery = query;
        const requested = kind === undefined ? (this.state.panel === "backgrounds" ? "background" : null) : kind;
        this.state.media = await this.orm.call("marketing.design.media", "search_library", [], {
            query,
            kind: requested,
            limit: 60,
        });
    }

    browse() {
        this.fileRef.el.click();
    }

    async onUpload(event) {
        const files = [...event.target.files];
        for (const file of files) {
            const datas = await fileToBase64(file);
            const media = await this.orm.call("marketing.design.media", "create_from_upload", [], {
                name: file.name,
                datas,
                is_background: this.state.panel === "backgrounds",
            });
            if (this.state.panel === "backgrounds") {
                await this.controller.setBackgroundFromUrl(media.url, { mediaId: media.id });
            } else {
                await this.controller.addImage(media.url, { mediaId: media.id, name: media.name });
            }
        }
        event.target.value = "";
        await this.searchMedia(this._mediaQuery || "");
    }

    addMedia(item) {
        if (this.state.panel === "backgrounds" || item.is_background) {
            this.controller.setBackgroundFromUrl(item.url, { mediaId: item.id });
            return;
        }
        this.controller.addImage(item.url, { mediaId: item.id, name: item.name });
    }

    dragMedia(event, item) {
        event.dataTransfer.setData("application/mds-media", JSON.stringify(item));
    }

    async onDrop(event) {
        const raw = event.dataTransfer.getData("application/mds-media");
        if (raw) {
            const item = JSON.parse(raw);
            const pointer = this.controller.canvas.getPointer(event);
            await this.controller.addImage(item.url, { mediaId: item.id, name: item.name, left: pointer.x, top: pointer.y });
            return;
        }
        const file = event.dataTransfer.files && event.dataTransfer.files[0];
        if (!file) {
            return;
        }
        const datas = await fileToBase64(file);
        const media = await this.orm.call("marketing.design.media", "create_from_upload", [], {
            name: file.name,
            datas,
        });
        const pointer = this.controller.canvas.getPointer(event);
        await this.controller.addImage(media.url, { mediaId: media.id, name: media.name, left: pointer.x, top: pointer.y });
    }

    insertBrand(kind) {
        const brand = this.state.brand;
        if (!brand) {
            return;
        }
        const lock = this.state.lockBrand && this.state.canManage;
        const lockId = lock ? `brand-${kind}-${Date.now()}` : false;
        if (kind.startsWith("logo")) {
            const field = kind === "logo" ? "logo" : kind;
            this.controller.addImage(`/web/image/marketing.design.brand/${brand.id}/${field}`, {
                name: kind,
                brandField: field,
                brandId: brand.id,
                brandLock: lock,
                lockId,
            });
            return;
        }
        const lines = {
            name: brand.name,
            slogan: brand.slogan,
            contact: [brand.phone, brand.email, brand.website].filter(Boolean).join("  ·  "),
            footer: brand.footer,
            watermark: brand.watermark,
        };
        const text = lines[kind];
        if (!text) {
            return;
        }
        this.controller.addText(kind === "name" || kind === "slogan" ? "heading" : "body");
        this.controller.setProperty("text", text);
        if (lock) {
            this.controller.setProperty("mdsBrandLock", true);
            this.controller.setProperty("mdsLockId", lockId);
        }
    }

    insertColor(color) {
        this.controller.addShape("rect");
        this.controller.setProperty("fill", color.hex);
        this.controller.setProperty("mdsName", color.name);
    }

    setLockBrand(value) {
        this.state.lockBrand = value;
    }

    setQrText(value) {
        this.state.qrText = value;
    }

    addQr() {
        this.controller.addQr(this.state.qrText);
    }

    layerAction(index, action, value) {
        const result = this.controller.layerAction(index, action, value);
        if (result === "locked") {
            this.notification.add("Mandatory branding cannot be removed.", { type: "warning" });
        }
        this.refreshSelection();
    }

    group() {
        this.controller.group();
    }

    ungroup() {
        this.controller.ungroup();
    }

    setProperty(key, value, commit = true) {
        this.controller.setProperty(key, value, commit);
    }

    align(where) {
        this.controller.align(where);
    }

    setBackground(color) {
        this.controller.setBackgroundColor(color);
    }

    setGradientStart(value) {
        this.state.gradientStart = value;
    }

    setGradientEnd(value) {
        this.state.gradientEnd = value;
    }

    setGradient() {
        this.controller.setGradient(this.state.gradientStart, this.state.gradientEnd);
    }

    setTransparent() {
        this.controller.setTransparent(true);
        this.state.transparent = true;
    }

    useSelectionAsBackground() {
        this.controller.useSelectionAsBackground();
    }

    duplicate() {
        this.controller.duplicate();
    }

    removeSelection() {
        const result = this.controller.removeSelection();
        if (result === "locked") {
            this.notification.add("Mandatory branding cannot be deleted.", { type: "warning" });
        }
    }

    undo() {
        this.controller.undo();
    }

    redo() {
        this.controller.redo();
    }

    toggleGrid(event) {
        this.state.grid = event.target.checked;
        this.controller.showGrid = this.state.grid;
        this.controller.toggleGrid(this.state.grid);
    }

    toggleSnap(event) {
        this.state.snap = event.target.checked;
        this.controller.snapGuides = this.state.snap;
        this.controller.snapGrid = this.state.snap;
    }

    togglePreview() {
        this.state.preview = !this.state.preview;
    }

    togglePanels() {
        this.state.leftCollapsed = !this.state.leftCollapsed;
        this.state.rightCollapsed = !this.state.rightCollapsed;
    }

    toggleFullscreen() {
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen();
        } else {
            document.exitFullscreen();
        }
    }

    onNameChange() {
        if (this.autosave) {
            this.autosave.markDirty();
        }
    }

    async saveNow() {
        if (!this.autosave) {
            return;
        }
        this.autosave.markDirty();
        const result = await this.autosave.flush();
        if (result && result.ok) {
            this.notification.add("Design saved.", { type: "success" });
        }
    }

    async persist(includeThumbnail) {
        const payload = this.controller.serialize();
        const result = await this.orm.call("marketing.design", "save_canvas", [[this.designId]], {
            canvas_json: payload,
            expected_revision: this.revision,
            thumbnail: this.controller.thumbnail(),
            meta: {
                name: this.state.name,
                canvas_width: this.controller.baseWidth,
                canvas_height: this.controller.baseHeight,
                dimension_width: this.state.design.dimension_width,
                dimension_height: this.state.design.dimension_height,
                unit: this.state.design.unit,
                dpi: this.state.design.dpi,
                orientation: this.state.design.orientation,
                size_id: this.state.design.size_id || false,
                design_type: this.state.design.design_type,
                category_id: this.state.design.category_id || false,
            },
        });
        this.revision = result.revision;
        this.state.design.state = result.state;
        this.state.design.name = result.name;
    }

    openExport() {
        this.state.exportOpen = true;
    }

    async download() {
        this.state.exporting = true;
        try {
            await this.orm.call("marketing.design", "log_export", [[this.designId]], {
                file_format: this.state.exportForm.format,
                quality: this.state.exportForm.quality,
                dpi: this.state.exportForm.dpi,
                transparent: this.state.exportForm.transparent && this.state.exportForm.format === "png",
                width: this.controller.baseWidth,
                height: this.controller.baseHeight,
            });
            await exportDesign({
                canvas: this.controller.canvas,
                format: this.state.exportForm.format,
                quality: this.state.exportForm.quality,
                dpi: this.state.exportForm.dpi,
                transparent: this.state.exportForm.transparent && this.state.exportForm.format === "png",
                fileName: this.state.exportForm.fileName,
                unit: this.state.design.unit,
                dimensionWidth: this.state.design.dimension_width,
                dimensionHeight: this.state.design.dimension_height,
                canvasWidth: this.controller.baseWidth,
                canvasHeight: this.controller.baseHeight,
            });
            this.state.exportOpen = false;
            this.notification.add("Download started.", { type: "success" });
        } catch (error) {
            this.notification.add(error?.data?.message || "The design could not be exported.", { type: "danger" });
        } finally {
            this.state.exporting = false;
        }
    }

    openResize() {
        this.state.resizeOpen = true;
    }

    resizeTo(size) {
        const orientation = this.state.design.orientation || size.orientation;
        let width = size.width;
        let height = size.height;
        if (orientation === "landscape" && height > width) {
            [width, height] = [height, width];
        } else if (orientation === "portrait" && width > height) {
            [width, height] = [height, width];
        } else if (orientation === "square") {
            const side = Math.max(width, height);
            width = side;
            height = side;
        }
        let pixelWidth = width;
        let pixelHeight = height;
        if (size.unit === "mm") {
            pixelWidth = Math.max(Math.round(width * 96 / 25.4), 1);
            pixelHeight = Math.max(Math.round(height * 96 / 25.4), 1);
        }
        this.state.design.dimension_width = width;
        this.state.design.dimension_height = height;
        this.state.design.unit = size.unit;
        this.state.design.canvas_width = pixelWidth;
        this.state.design.canvas_height = pixelHeight;
        this.state.design.size_id = size.id;
        this.state.design.design_type = size.design_type;
        this.state.design.dpi = size.dpi;
        this.controller.resize(pixelWidth, pixelHeight);
        this.fit();
        this.state.resizeOpen = false;
        this.autosave.markDirty();
    }

    openHistory() {
        this.state.historyOpen = true;
    }

    restore(versionId) {
        this.confirm("Restore this version?", "The current canvas will be replaced and saved as a new revision.", async () => {
            const result = await this.orm.call("marketing.design", "restore_version", [[this.designId]], {
                version_id: versionId,
            });
            this.revision = result.revision;
            await this.loadPayload();
            await this.controller.load(this.state.design.canvas_json);
            this.state.historyOpen = false;
        });
    }

    async submit() {
        await this.saveNow();
        await this.orm.call("marketing.design", "action_submit", [[this.designId]]);
        this.state.design.state = "pending";
        this.notification.add("Submitted for approval.", { type: "success" });
    }

    async approve() {
        await this.orm.call("marketing.design", "action_approve", [[this.designId]]);
        this.state.design.state = "approved";
        this.notification.add("Design approved.", { type: "success" });
    }

    openReject() {
        this.state.rejectOpen = true;
    }

    async reject() {
        await this.orm.call("marketing.design", "action_reject", [[this.designId]], {
            reason: this.state.rejectReason,
        });
        this.state.design.state = "draft";
        this.state.rejectOpen = false;
        this.notification.add("Design returned for corrections.", { type: "warning" });
    }

    async publish() {
        await this.orm.call("marketing.design", "action_publish", [[this.designId]]);
        this.state.design.state = "published";
        this.notification.add("Design published.", { type: "success" });
    }

    async saveTemplate() {
        await this.saveNow();
        await this.orm.call("marketing.design", "action_save_as_template", [[this.designId]]);
        this.notification.add("Template created. Publish it from Templates when it is ready.", { type: "success" });
    }

    exit() {
        const leave = () => this.action.doAction({
            type: "ir.actions.client",
            tag: "marketing_design_studio.dashboard",
        });
        if (this.autosave && this.autosave.dirty) {
            this.confirm("Leave without saving?", "Unsaved changes will stay in the browser only until you reload.", leave);
            return;
        }
        leave();
    }

    confirm(title, body, confirm) {
        this.dialog.add(ConfirmationDialog, { title, body, confirm });
    }
}

function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(file);
    });
}

registry.category("actions").add("marketing_design_studio.editor", DesignEditor);
