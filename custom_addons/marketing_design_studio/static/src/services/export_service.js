/** @odoo-module */

async function waitForAssets(canvas) {
    if (document.fonts && document.fonts.ready) {
        await document.fonts.ready;
    }
    const images = [];
    canvas.getObjects().forEach((object) => collectImages(object, images));
    if (canvas.backgroundImage) {
        collectImages(canvas.backgroundImage, images);
    }
    await Promise.all(images.map((element) => {
        if (!element || element.complete) {
            return Promise.resolve();
        }
        return new Promise((resolve) => {
            element.addEventListener("load", resolve, { once: true });
            element.addEventListener("error", resolve, { once: true });
        });
    }));
}

function collectImages(object, images) {
    if (!object) {
        return;
    }
    if (object.type === "image" && object.getElement) {
        images.push(object.getElement());
    }
    if (object._objects) {
        object._objects.forEach((child) => collectImages(child, images));
    }
}

function downloadDataUrl(dataUrl, filename) {
    const link = document.createElement("a");
    link.href = dataUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
}

export async function exportDesign({ canvas, format, quality, dpi, transparent, fileName, unit, dimensionWidth, dimensionHeight, canvasWidth, canvasHeight }) {
    await waitForAssets(canvas);
    const previousBackground = canvas.backgroundColor;
    const previousImage = canvas.backgroundImage;
    const exportDpi = Math.max(parseInt(dpi, 10) || 96, 72);
    const multiplier = exportDpi / 96;
    if (transparent && format === "png") {
        canvas.backgroundColor = null;
        canvas.backgroundImage = null;
    } else if (format === "jpg" && !canvas.backgroundColor) {
        canvas.backgroundColor = "#ffffff";
    }
    canvas.renderAll();
    const mime = format === "jpg" ? "jpeg" : "png";
    const dataUrl = canvas.toDataURL({
        format: mime,
        quality: Math.max(0.1, Math.min((quality || 90) / 100, 1)),
        multiplier,
    });
    canvas.backgroundColor = previousBackground;
    canvas.backgroundImage = previousImage;
    canvas.renderAll();
    const safeName = (fileName || "design").replace(/[^\w.-]+/g, "_");
    if (format === "pdf") {
        const widthMm = unit === "mm" ? dimensionWidth : (canvasWidth / 96) * 25.4;
        const heightMm = unit === "mm" ? dimensionHeight : (canvasHeight / 96) * 25.4;
        const { jsPDF } = window.jspdf;
        const pdf = new jsPDF({
            orientation: widthMm >= heightMm ? "landscape" : "portrait",
            unit: "mm",
            format: [widthMm, heightMm],
        });
        pdf.addImage(dataUrl, "PNG", 0, 0, widthMm, heightMm, undefined, "FAST");
        pdf.save(`${safeName}.pdf`);
        return;
    }
    downloadDataUrl(dataUrl, `${safeName}.${format === "jpg" ? "jpg" : "png"}`);
}
