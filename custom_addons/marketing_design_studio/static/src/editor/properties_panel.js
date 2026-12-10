/** @odoo-module */

import { Component, onWillUpdateProps, useState } from "@odoo/owl";

export class PropertiesPanel extends Component {
    static template = "marketing_design_studio.Properties";
    static props = {
        collapsed: Boolean,
        selection: Object,
        fonts: Array,
        dimensions: String,
        gradientStart: String,
        gradientEnd: String,
        hex: Function,
        onProperty: Function,
        onAlign: Function,
        onBackground: Function,
        onGradient: Function,
        onGradientStart: Function,
        onGradientEnd: Function,
        onTransparent: Function,
        onDuplicate: Function,
        onDelete: Function,
        onGroup: Function,
        onSetBackground: Function,
    };

    setup() {
        this.state = useState({ open: "" });
        onWillUpdateProps((next) => {
            const previous = this.props.selection && this.props.selection.type;
            const upcoming = next.selection && next.selection.type;
            if (previous !== upcoming) {
                this.state.open = "";
            }
        });
    }

    isOpen(section) {
        return this.state.open === section;
    }

    toggleSection(section) {
        this.state.open = this.state.open === section ? "" : section;
    }

    degrees(value) {
        return `${Math.round(Number(value) || 0)}°`;
    }

    percent(value) {
        return `${Math.round((Number(value) || 0) * 100)}%`;
    }

    points(value) {
        return `${Math.round(Number(value) || 0)}`;
    }

    slide(key, event, commit) {
        const number = parseFloat(event.target.value);
        this.props.onProperty(key, Number.isFinite(number) ? number : 0, !!commit);
    }

    turn(delta) {
        const current = Number(this.props.selection.angle) || 0;
        const next = (current + delta) % 360;
        this.props.onProperty("angle", next < 0 ? next + 360 : next, true);
    }
}

export function toHex(color) {
    if (typeof color === "string" && color.startsWith("#")) {
        if (color.length === 4) {
            return `#${color[1]}${color[1]}${color[2]}${color[2]}${color[3]}${color[3]}`;
        }
        return color.slice(0, 7);
    }
    return "#12343b";
}
