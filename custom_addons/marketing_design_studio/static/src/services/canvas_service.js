/** @odoo-module */

import { EXTRA_PROPS } from "./libs";
import { createShape, createSocial, createText, qrDataUrl } from "./shapes";

function walk(node, visitor) {
    if (!node || typeof node !== "object") {
        return;
    }
    if (Array.isArray(node)) {
        node.forEach((child) => walk(child, visitor));
        return;
    }
    visitor(node);
    Object.values(node).forEach((child) => walk(child, visitor));
}

function hydrate(json) {
    walk(json, (node) => {
        if (node.mdsMediaId) {
            node.src = `/marketing_design_studio/media/${node.mdsMediaId}`;
        } else if (node.mdsBrandField && node.mdsBrandId) {
            node.src = `/web/image/marketing.design.brand/${node.mdsBrandId}/${node.mdsBrandField}`;
        } else if (node.mdsQrText) {
            node.src = qrDataUrl(node.mdsQrText);
        }
    });
}

function stripSources(json) {
    walk(json, (node) => {
        if ((node.mdsMediaId || node.mdsBrandField || node.mdsQrText) && typeof node.src === "string") {
            node.src = "";
        }
    });
}

export class CanvasController {
    constructor(element, { width, height, onChange, onSelection, canManage }) {
        const fabric = window.fabric;
        this.fabric = fabric;
        this.baseWidth = width;
        this.baseHeight = height;
        this.onChange = onChange;
        this.onSelection = onSelection;
        this.canManage = canManage;
        this.snapGuides = true;
        this.snapGrid = false;
        this.showGrid = false;
        this.transparent = false;
        this._suspend = false;
        this.history = [];
        this.historyIndex = -1;
        this.clipboard = null;
        const originalToObject = fabric.Object.prototype.toObject;
        if (!fabric.Object.prototype._mdsPatched) {
            fabric.Object.prototype.toObject = function (properties) {
                const extra = Array.isArray(properties) ? properties.concat(EXTRA_PROPS) : EXTRA_PROPS;
                return originalToObject.call(this, extra);
            };
            fabric.Object.prototype._mdsPatched = true;
        }
        fabric.Object.prototype.cornerColor = "#1f6f8b";
        fabric.Object.prototype.cornerStyle = "circle";
        fabric.Object.prototype.borderColor = "#1f6f8b";
        fabric.Object.prototype.cornerSize = 12;
        this.canvas = new fabric.Canvas(element, {
            width,
            height,
            preserveObjectStacking: true,
            backgroundColor: "#ffffff",
            selection: true,
        });
        this.canvas.on("object:modified", () => this._commit());
        this.canvas.on("object:added", (event) => {
            if (this._suspend || !event.target || event.target.mdsGuide) {
                return;
            }
            this._commit();
        });
        this.canvas.on("object:removed", (event) => {
            if (this._suspend || !event.target || event.target.mdsGuide) {
                return;
            }
            this._commit();
        });
        this.canvas.on("selection:created", () => this._emitSelection());
        this.canvas.on("selection:updated", () => this._emitSelection());
        this.canvas.on("selection:cleared", () => this._emitSelection());
        this.canvas.on("object:moving", (event) => this._onMoving(event));
    }

    async load(payload) {
        const documentJson = payload && payload.fabric ? payload : { version: 1, meta: {}, fabric: payload };
        const fabricJson = JSON.parse(JSON.stringify(documentJson.fabric || { objects: [], background: "#ffffff" }));
        hydrate(fabricJson);
        this.transparent = !!(documentJson.meta && documentJson.meta.transparent);
        this._suspend = true;
        await new Promise((resolve) => {
            this.canvas.loadFromJSON(fabricJson, () => {
                if (!this.canManage) {
                    this.canvas.getObjects().forEach((object) => {
                        if (object.mdsBrandLock) {
                            this._applyLock(object, true);
                        }
                    });
                }
                this.canvas.renderAll();
                this._suspend = false;
                this.history = [this.serialize()];
                this.historyIndex = 0;
                this._emitSelection();
                resolve();
            });
        });
    }

    serialize() {
        this._clearGuides();
        const fabricJson = this.canvas.toJSON(EXTRA_PROPS);
        fabricJson.objects = (fabricJson.objects || []).filter((object) => !object.mdsGuide && !object.mdsGrid);
        stripSources(fabricJson);
        return {
            version: 1,
            meta: { transparent: this.transparent },
            fabric: fabricJson,
        };
    }

    thumbnail() {
        const scale = Math.min(1, 480 / this.baseWidth);
        return this.canvas.toDataURL({ format: "jpeg", quality: 0.7, multiplier: scale }).split(",")[1];
    }

    addText(preset) {
        const text = createText(this.fabric, preset);
        this.canvas.add(text);
        this.canvas.setActiveObject(text);
        this.canvas.requestRenderAll();
    }

    addShape(kind) {
        const shape = createShape(this.fabric, kind);
        this.canvas.add(shape);
        this.canvas.setActiveObject(shape);
        this.canvas.requestRenderAll();
    }

    addSocial(kind) {
        const icon = createSocial(this.fabric, kind);
        this.canvas.add(icon);
        this.canvas.setActiveObject(icon);
        this.canvas.requestRenderAll();
    }

    addImage(url, options = {}) {
        return new Promise((resolve) => {
            this.fabric.Image.fromURL(url, (image) => {
                if (!image) {
                    resolve(null);
                    return;
                }
                const maxSide = Math.min(this.baseWidth, this.baseHeight) * 0.45;
                const scale = Math.min(1, maxSide / Math.max(image.width || 1, image.height || 1));
                image.set({
                    left: options.left ?? (this.baseWidth - image.width * scale) / 2,
                    top: options.top ?? (this.baseHeight - image.height * scale) / 2,
                    scaleX: scale,
                    scaleY: scale,
                    mdsType: options.mdsType || "image",
                    mdsName: options.name || "Image",
                    mdsMediaId: options.mediaId || false,
                    mdsBrandField: options.brandField || false,
                    mdsBrandId: options.brandId || false,
                    mdsBrandLock: !!options.brandLock,
                    mdsLockId: options.lockId || false,
                    mdsQrText: options.qrText || false,
                });
                if (options.brandLock) {
                    this._applyLock(image, true);
                }
                this.canvas.add(image);
                this.canvas.setActiveObject(image);
                this.canvas.requestRenderAll();
                resolve(image);
            });
        });
    }

    addQr(value) {
        const text = (value || "").trim();
        if (!text) {
            return;
        }
        return this.addImage(qrDataUrl(text), { name: "QR code", mdsType: "qr", qrText: text });
    }

    setProperty(key, value, commit = true) {
        const object = this.canvas.getActiveObject();
        if (!object || (object.mdsBrandLock && !this.canManage)) {
            return;
        }
        if (key === "fontWeight") {
            object.set("fontWeight", value ? "bold" : "normal");
        } else if (key === "fontStyle") {
            object.set("fontStyle", value ? "italic" : "normal");
        } else if (key === "opacity") {
            object.set("opacity", Number(value));
        } else if (key === "angle") {
            object.rotate(Number(value));
        } else if (key === "shadowBlur" || key === "shadowColor") {
            const current = object.shadow || {};
            object.set("shadow", new this.fabric.Shadow({
                color: key === "shadowColor" ? value : current.color || "#000000",
                blur: key === "shadowBlur" ? Number(value) : current.blur || 0,
                offsetX: 4,
                offsetY: 4,
            }));
        } else if (key === "radius") {
            const radius = Number(value) || 0;
            object.set("mdsRadius", radius);
            object.set("clipPath", new this.fabric.Rect({
                width: object.width,
                height: object.height,
                rx: radius,
                ry: radius,
                originX: "center",
                originY: "center",
            }));
        } else if (key === "flipX" || key === "flipY") {
            object.set(key, !object[key]);
        } else if (key === "mdsBrandLock") {
            object.set("mdsBrandLock", !!value);
            if (value) {
                this._applyLock(object, true);
            }
        } else if (key === "text") {
            object.set("text", value);
        } else {
            object.set(key, value);
        }
        object.setCoords();
        this.canvas.requestRenderAll();
        if (commit) {
            this._commit();
        }
        this._emitSelection();
    }

    align(where) {
        const object = this.canvas.getActiveObject();
        if (!object || object.lockMovementX) {
            return;
        }
        const center = object.getCenterPoint();
        const box = object.getBoundingRect(true);
        let point = new this.fabric.Point(center.x, center.y);
        if (where === "left") {
            point = new this.fabric.Point(center.x - box.left, center.y);
        } else if (where === "center") {
            point = new this.fabric.Point(this.baseWidth / 2, center.y);
        } else if (where === "right") {
            point = new this.fabric.Point(this.baseWidth - (box.width / 2), center.y);
        } else if (where === "top") {
            point = new this.fabric.Point(center.x, center.y - box.top);
        } else if (where === "middle") {
            point = new this.fabric.Point(center.x, this.baseHeight / 2);
        } else if (where === "bottom") {
            point = new this.fabric.Point(center.x, this.baseHeight - box.height / 2);
        }
        object.setPositionByOrigin(point, "center", "center");
        object.setCoords();
        this.canvas.requestRenderAll();
        this._commit();
    }

    removeSelection() {
        const objects = this._selectedObjects();
        if (!objects.length) {
            return;
        }
        if (!this.canManage && objects.some((object) => object.mdsBrandLock)) {
            return "locked";
        }
        objects.forEach((object) => this.canvas.remove(object));
        this.canvas.discardActiveObject();
        this.canvas.requestRenderAll();
        return true;
    }

    duplicate() {
        const object = this.canvas.getActiveObject();
        if (!object) {
            return;
        }
        object.clone((cloned) => {
            cloned.set({ left: (object.left || 0) + 24, top: (object.top || 0) + 24 });
            this.canvas.add(cloned);
            this.canvas.setActiveObject(cloned);
            this.canvas.requestRenderAll();
        }, EXTRA_PROPS);
    }

    copy() {
        const object = this.canvas.getActiveObject();
        if (!object) {
            return;
        }
        this.clipboard = object.toObject(EXTRA_PROPS);
    }

    paste() {
        if (!this.clipboard) {
            return;
        }
        const payload = JSON.parse(JSON.stringify(this.clipboard));
        payload.left = (payload.left || 0) + 24;
        payload.top = (payload.top || 0) + 24;
        this.fabric.util.enlivenObjects([payload], (objects) => {
            objects.forEach((object) => this.canvas.add(object));
            if (objects[0]) {
                this.canvas.setActiveObject(objects[0]);
            }
            this.canvas.requestRenderAll();
        });
    }

    selectAll() {
        const objects = this.canvas.getObjects().filter((object) => !object.mdsGuide && object.selectable !== false);
        if (!objects.length) {
            return;
        }
        this.canvas.discardActiveObject();
        const selection = new this.fabric.ActiveSelection(objects, { canvas: this.canvas });
        this.canvas.setActiveObject(selection);
        this.canvas.requestRenderAll();
    }

    nudge(dx, dy) {
        const object = this.canvas.getActiveObject();
        if (!object || object.lockMovementX) {
            return;
        }
        object.set({ left: (object.left || 0) + dx, top: (object.top || 0) + dy });
        object.setCoords();
        this.canvas.requestRenderAll();
        this._commit();
    }

    isEditingText() {
        const object = this.canvas.getActiveObject();
        return !!(object && object.isEditing);
    }

    async undo() {
        if (this.historyIndex <= 0) {
            return;
        }
        this.historyIndex -= 1;
        await this._restore(this.history[this.historyIndex]);
        if (this.onChange) {
            this.onChange(this.history[this.historyIndex]);
        }
    }

    async redo() {
        if (this.historyIndex >= this.history.length - 1) {
            return;
        }
        this.historyIndex += 1;
        await this._restore(this.history[this.historyIndex]);
        if (this.onChange) {
            this.onChange(this.history[this.historyIndex]);
        }
    }

    setBackgroundColor(color) {
        this.transparent = false;
        this.canvas.setBackgroundImage(null, () => {});
        this.canvas.setBackgroundColor(color, () => {
            this.canvas.renderAll();
            this._commit();
        });
    }

    setGradient(start, end) {
        this.transparent = false;
        const gradient = new this.fabric.Gradient({
            type: "linear",
            gradientUnits: "percentage",
            coords: { x1: 0, y1: 0, x2: 0, y2: 1 },
            colorStops: [
                { offset: 0, color: start },
                { offset: 1, color: end },
            ],
        });
        this.canvas.setBackgroundColor(gradient, () => {
            this.canvas.renderAll();
            this._commit();
        });
    }

    setTransparent(enabled) {
        this.transparent = enabled;
        this.canvas.setBackgroundColor(enabled ? "" : "#ffffff", () => {
            this.canvas.renderAll();
            this._commit();
        });
    }

    async setBackgroundFromUrl(url, options = {}) {
        await new Promise((resolve) => {
            this.fabric.Image.fromURL(url, (image) => {
                if (!image) {
                    resolve();
                    return;
                }
                image.set({
                    originX: "left",
                    originY: "top",
                    left: 0,
                    top: 0,
                    scaleX: this.baseWidth / (image.width || 1),
                    scaleY: this.baseHeight / (image.height || 1),
                    mdsMediaId: options.mediaId || false,
                    mdsBrandField: options.brandField || false,
                    mdsBrandId: options.brandId || false,
                    mdsType: "image",
                });
                this.transparent = false;
                this.canvas.setBackgroundImage(image, () => {
                    this.canvas.renderAll();
                    this._commit();
                    resolve();
                });
            });
        });
    }

    useSelectionAsBackground() {
        const object = this.canvas.getActiveObject();
        if (!object || object.type !== "image") {
            return;
        }
        object.clone((cloned) => {
            cloned.set({
                left: 0,
                top: 0,
                originX: "left",
                originY: "top",
                scaleX: this.baseWidth / (cloned.width || 1),
                scaleY: this.baseHeight / (cloned.height || 1),
            });
            this.canvas.setBackgroundImage(cloned, () => {
                this.canvas.renderAll();
                this._commit();
            });
        }, EXTRA_PROPS);
    }

    resize(width, height) {
        this.baseWidth = width;
        this.baseHeight = height;
        this._suspend = true;
        this.canvas.setWidth(width);
        this.canvas.setHeight(height);
        this._suspend = false;
        this._drawGrid();
        this._commit();
    }

    toggleGrid(enabled) {
        this.showGrid = enabled;
        this._drawGrid();
    }

    getLayers() {
        return this.canvas.getObjects().filter((object) => !object.mdsGuide).map((object, index) => ({
            index,
            name: object.mdsName || object.type,
            type: object.mdsType || object.type,
            visible: object.visible !== false,
            locked: !!(object.lockMovementX && object.lockMovementY),
            brandLock: !!object.mdsBrandLock,
        })).reverse();
    }

    layerAction(index, action, value) {
        const objects = this.canvas.getObjects().filter((object) => !object.mdsGuide);
        const object = objects[index];
        if (!object) {
            return;
        }
        if (action === "rename") {
            object.mdsName = value || object.type;
        } else if (action === "forward") {
            this.canvas.bringForward(object);
        } else if (action === "backward") {
            this.canvas.sendBackwards(object);
        } else if (action === "front") {
            this.canvas.bringToFront(object);
        } else if (action === "back") {
            this.canvas.sendToBack(object);
        } else if (action === "hide") {
            object.visible = !object.visible;
        } else if (action === "lock") {
            this._applyLock(object, !(object.lockMovementX && object.lockMovementY));
        } else if (action === "delete") {
            if (object.mdsBrandLock && !this.canManage) {
                return "locked";
            }
            this.canvas.remove(object);
        }
        this.canvas.requestRenderAll();
        this._commit();
        return true;
    }

    group() {
        const selection = this.canvas.getActiveObject();
        if (!selection || selection.type !== "activeSelection") {
            return;
        }
        this._suspend = true;
        const group = selection.toGroup();
        group.mdsType = "group";
        group.mdsName = "Group";
        this._suspend = false;
        this.canvas.requestRenderAll();
        this._commit();
    }

    ungroup() {
        const selection = this.canvas.getActiveObject();
        if (!selection || selection.type !== "group") {
            return;
        }
        this._suspend = true;
        selection.toActiveSelection();
        this._suspend = false;
        this.canvas.requestRenderAll();
        this._commit();
    }

    selectionSnapshot() {
        const object = this.canvas.getActiveObject();
        if (!object || object.type === "activeSelection") {
            return {
                type: object ? "multi" : "none",
                count: object ? object._objects.length : 0,
            };
        }
        const fill = typeof object.fill === "string" ? object.fill : "#12343B";
        return {
            type: object.mdsType || (object.type === "textbox" || object.type === "i-text" ? "text" : object.type === "image" ? "image" : "shape"),
            name: object.mdsName || object.type,
            fill,
            stroke: object.stroke || "#12343B",
            strokeWidth: object.strokeWidth || 0,
            opacity: object.opacity ?? 1,
            angle: Math.round(object.angle || 0),
            fontFamily: object.fontFamily || "Inter",
            fontSize: object.fontSize || 24,
            bold: object.fontWeight === "bold",
            italic: object.fontStyle === "italic",
            underline: !!object.underline,
            textAlign: object.textAlign || "left",
            charSpacing: object.charSpacing || 0,
            lineHeight: object.lineHeight || 1.16,
            shadowBlur: object.shadow ? object.shadow.blur : 0,
            shadowColor: object.shadow ? object.shadow.color : "#000000",
            flipX: !!object.flipX,
            flipY: !!object.flipY,
            radius: object.mdsRadius || 0,
            cropX: object.cropX || 0,
            cropY: object.cropY || 0,
            brandLock: !!object.mdsBrandLock,
            locked: !!(object.lockMovementX && object.lockMovementY),
        };
    }

    dispose() {
        this.canvas.dispose();
    }

    _selectedObjects() {
        const object = this.canvas.getActiveObject();
        if (!object) {
            return [];
        }
        if (object.type === "activeSelection") {
            return object._objects || [];
        }
        return [object];
    }

    _applyLock(object, locked) {
        object.set({
            lockMovementX: locked,
            lockMovementY: locked,
            lockScalingX: locked,
            lockScalingY: locked,
            lockRotation: locked,
            hasControls: !locked,
            editable: object.mdsBrandLock && !this.canManage ? false : object.editable,
        });
    }

    _emitSelection() {
        if (this.onSelection) {
            this.onSelection(this.selectionSnapshot(), this.getLayers());
        }
    }

    _commit() {
        if (this._suspend) {
            return;
        }
        this._clearGuides();
        const json = this.serialize();
        const previous = this.history[this.historyIndex];
        if (previous && JSON.stringify(previous) === JSON.stringify(json)) {
            return;
        }
        this.history = this.history.slice(0, this.historyIndex + 1);
        this.history.push(json);
        if (this.history.length > 50) {
            this.history.shift();
        }
        this.historyIndex = this.history.length - 1;
        if (this.onChange) {
            this.onChange(json);
        }
    }

    async _restore(snapshot) {
        const fabricJson = JSON.parse(JSON.stringify(snapshot.fabric));
        hydrate(fabricJson);
        this.transparent = !!(snapshot.meta && snapshot.meta.transparent);
        this._suspend = true;
        await new Promise((resolve) => {
            this.canvas.loadFromJSON(fabricJson, () => {
                this.canvas.renderAll();
                this._suspend = false;
                this._emitSelection();
                resolve();
            });
        });
    }

    _clearGuides() {
        const guides = this.canvas.getObjects().filter((object) => object.mdsGuide && !object.mdsGrid);
        if (!guides.length) {
            return;
        }
        const previous = this._suspend;
        this._suspend = true;
        guides.forEach((object) => this.canvas.remove(object));
        this._suspend = previous;
    }

    _guideLine(x1, y1, x2, y2) {
        const line = new this.fabric.Line([x1, y1, x2, y2], {
            stroke: "#e11d48",
            strokeWidth: 1,
            selectable: false,
            evented: false,
            excludeFromExport: true,
            mdsGuide: true,
        });
        const previous = this._suspend;
        this._suspend = true;
        this.canvas.add(line);
        this._suspend = previous;
    }

    _onMoving(event) {
        const object = event.target;
        if (!object || object.mdsGuide || object.lockMovementX) {
            return;
        }
        this._clearGuides();
        if (this.snapGrid) {
            const grid = 20;
            object.set({
                left: Math.round((object.left || 0) / grid) * grid,
                top: Math.round((object.top || 0) / grid) * grid,
            });
        }
        if (!this.snapGuides) {
            return;
        }
        const center = object.getCenterPoint();
        const threshold = 8;
        [0, this.baseWidth / 2, this.baseWidth].forEach((position) => {
            if (Math.abs(center.x - position) <= threshold) {
                object.setPositionByOrigin(new this.fabric.Point(position, center.y), "center", "center");
                this._guideLine(position, 0, position, this.baseHeight);
            }
        });
        [0, this.baseHeight / 2, this.baseHeight].forEach((position) => {
            if (Math.abs(center.y - position) <= threshold) {
                const next = object.getCenterPoint();
                object.setPositionByOrigin(new this.fabric.Point(next.x, position), "center", "center");
                this._guideLine(0, position, this.baseWidth, position);
            }
        });
    }

    _drawGrid() {
        const previous = this._suspend;
        this._suspend = true;
        this.canvas.getObjects().filter((object) => object.mdsGrid).forEach((object) => this.canvas.remove(object));
        if (this.showGrid) {
            for (let x = 0; x <= this.baseWidth; x += 40) {
                this.canvas.add(new this.fabric.Line([x, 0, x, this.baseHeight], {
                    stroke: "rgba(120,130,150,0.35)",
                    selectable: false,
                    evented: false,
                    excludeFromExport: true,
                    mdsGuide: true,
                    mdsGrid: true,
                }));
            }
            for (let y = 0; y <= this.baseHeight; y += 40) {
                this.canvas.add(new this.fabric.Line([0, y, this.baseWidth, y], {
                    stroke: "rgba(120,130,150,0.35)",
                    selectable: false,
                    evented: false,
                    excludeFromExport: true,
                    mdsGuide: true,
                    mdsGrid: true,
                }));
            }
            this.canvas.getObjects().filter((object) => object.mdsGrid).forEach((object) => this.canvas.sendToBack(object));
        }
        this._suspend = previous;
        this.canvas.requestRenderAll();
    }
}
