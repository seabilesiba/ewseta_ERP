/** @odoo-module */

import { loadJS } from "@web/core/assets";

let libsPromise;

export function loadEditorLibs() {
    if (!libsPromise) {
        libsPromise = (async () => {
            await loadJS("/marketing_design_studio/static/lib/fabric/fabric.min.js");
            await loadJS("/marketing_design_studio/static/lib/jspdf/jspdf.umd.min.js");
            await loadJS("/marketing_design_studio/static/lib/qrcode/qrcode.js");
            if (!window.fabric) {
                throw new Error("Fabric.js did not load.");
            }
        })();
    }
    return libsPromise;
}

export const EXTRA_PROPS = [
    "mdsMediaId",
    "mdsType",
    "mdsName",
    "mdsBrandLock",
    "mdsLockId",
    "mdsBrandField",
    "mdsBrandId",
    "mdsRole",
    "mdsFieldKey",
    "mdsColorKey",
    "mdsQrText",
    "mdsRadius",
    "selectable",
    "evented",
    "lockMovementX",
    "lockMovementY",
    "lockScalingX",
    "lockScalingY",
    "lockRotation",
    "hasControls",
    "editable",
];

export const FONT_FAMILIES = [
    "Inter",
    "Roboto",
    "Montserrat",
    "Poppins",
    "Source Sans 3",
    "Playfair Display",
    "Lora",
    "Merriweather",
];
