/** @odoo-module */

export function qrDataUrl(value) {
    const factory = window.qrcode;
    if (typeof factory !== "function") {
        throw new Error("The QR library did not load.");
    }
    const qr = factory(0, "M");
    qr.addData(value || "https://example.com");
    qr.make();
    return qr.createDataURL(6, 2);
}

export function starPoints(spikes = 5, outer = 60, inner = 26) {
    const points = [];
    const step = Math.PI / spikes;
    for (let index = 0; index < spikes * 2; index++) {
        const radius = index % 2 === 0 ? outer : inner;
        const angle = index * step - Math.PI / 2;
        points.push({ x: outer + Math.cos(angle) * radius, y: outer + Math.sin(angle) * radius });
    }
    return points;
}

export function createShape(fabric, kind) {
    const common = { mdsType: "shape", mdsName: kind, left: 120, top: 120 };
    if (kind === "rect") {
        return new fabric.Rect({ ...common, width: 220, height: 140, fill: "#1F6F8B", rx: 0, ry: 0 });
    }
    if (kind === "rounded") {
        return new fabric.Rect({ ...common, mdsName: "Rounded rectangle", width: 220, height: 140, fill: "#E3B23C", rx: 28, ry: 28 });
    }
    if (kind === "circle") {
        return new fabric.Circle({ ...common, radius: 70, fill: "#12343B" });
    }
    if (kind === "triangle") {
        return new fabric.Triangle({ ...common, width: 160, height: 140, fill: "#C2410C" });
    }
    if (kind === "line") {
        return new fabric.Line([0, 0, 240, 0], { ...common, stroke: "#12343B", strokeWidth: 6, fill: "" });
    }
    if (kind === "arrow") {
        return new fabric.Path("M 0 18 L 150 18 L 150 4 L 210 28 L 150 52 L 150 38 L 0 38 Z", {
            ...common,
            fill: "#1F6F8B",
            scaleX: 1,
            scaleY: 1,
        });
    }
    if (kind === "star") {
        return new fabric.Polygon(starPoints(), { ...common, fill: "#E3B23C" });
    }
    if (kind === "frame") {
        return new fabric.Rect({
            ...common,
            mdsName: "Frame",
            width: 280,
            height: 180,
            fill: "transparent",
            stroke: "#12343B",
            strokeWidth: 8,
            rx: 12,
            ry: 12,
        });
    }
    if (kind === "dots") {
        const dots = [0, 1, 2].map((index) => new fabric.Circle({
            radius: 10,
            left: index * 32,
            top: 0,
            fill: "#1F6F8B",
            originX: "left",
            originY: "top",
        }));
        return new fabric.Group(dots, { ...common, mdsName: "Dots" });
    }
    return new fabric.Rect({ ...common, width: 120, height: 120, fill: "#1F6F8B" });
}

export function createSocial(fabric, kind) {
    const labels = { facebook: "f", instagram: "Ig", linkedin: "in", whatsapp: "Wa", x: "X" };
    const circle = new fabric.Circle({
        radius: 36,
        fill: "#12343B",
        originX: "center",
        originY: "center",
        left: 0,
        top: 0,
    });
    const text = new fabric.Text(labels[kind] || "•", {
        fontSize: 22,
        fill: "#ffffff",
        fontFamily: "Inter",
        fontWeight: "bold",
        originX: "center",
        originY: "center",
        left: 0,
        top: 0,
    });
    return new fabric.Group([circle, text], {
        left: 80,
        top: 80,
        mdsType: "shape",
        mdsName: `${kind} icon`,
    });
}

export function createText(fabric, preset) {
    const presets = {
        heading: { text: "Add a heading", fontSize: 64, fontWeight: "bold", fontFamily: "Playfair Display", name: "Heading" },
        subheading: { text: "Add a subheading", fontSize: 36, fontWeight: "bold", fontFamily: "Montserrat", name: "Subheading" },
        body: { text: "Add a short paragraph that stays easy to edit.", fontSize: 22, fontWeight: "normal", fontFamily: "Inter", name: "Body" },
    };
    const item = presets[preset] || presets.body;
    return new fabric.Textbox(item.text, {
        left: 80,
        top: 80,
        width: 520,
        fontSize: item.fontSize,
        fontWeight: item.fontWeight,
        fontFamily: item.fontFamily,
        fill: "#12343B",
        textAlign: "left",
        mdsType: "text",
        mdsName: item.name,
    });
}
