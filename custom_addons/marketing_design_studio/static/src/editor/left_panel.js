/** @odoo-module */

import { Component } from "@odoo/owl";

export const EDITOR_SECTIONS = [
    { id: "templates", label: "Templates", icon: "fa fa-clone" },
    { id: "text", label: "Text", icon: "fa fa-font" },
    { id: "elements", label: "Elements", icon: "fa fa-star" },
    { id: "shapes", label: "Shapes", icon: "fa fa-square-o" },
    { id: "photos", label: "Photos", icon: "fa fa-picture-o" },
    { id: "uploads", label: "Uploads", icon: "fa fa-upload" },
    { id: "backgrounds", label: "Backgrounds", icon: "fa fa-paint-brush" },
    { id: "brand", label: "Brand Kit", icon: "fa fa-bookmark" },
    { id: "qr", label: "QR Codes", icon: "fa fa-qrcode" },
    { id: "layers", label: "Layers", icon: "fa fa-bars" },
];

export class LeftPanel extends Component {
    static template = "marketing_design_studio.LeftPanel";
    static props = {
        collapsed: Boolean,
        panel: String,
        sections: Array,
        templates: Array,
        media: Array,
        brand: { type: [Object, Boolean], optional: true },
        canManage: Boolean,
        lockBrand: Boolean,
        layers: Array,
        shapes: Array,
        socials: Array,
        onPanel: Function,
        onAddText: Function,
        onAddShape: Function,
        onAddSocial: Function,
        onApplyTemplate: Function,
        onSearchMedia: Function,
        onBrowse: Function,
        onAddMedia: Function,
        onDragMedia: Function,
        onBrand: Function,
        onBrandColor: Function,
        onLockBrand: Function,
        onQrText: Function,
        onAddQr: Function,
        onLayer: Function,
        onGroup: Function,
        onUngroup: Function,
    };

    get title() {
        const section = this.props.sections.find((item) => item.id === this.props.panel);
        return section ? section.label : "";
    }
}
