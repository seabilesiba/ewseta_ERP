/** @odoo-module */

function isField(target) {
    if (!target || !target.tagName) {
        return false;
    }
    const tag = target.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable;
}

export function bindEditorShortcuts(handlers) {
    const onKey = (event) => {
        const key = event.key.toLowerCase();
        const meta = event.ctrlKey || event.metaKey;
        const editing = handlers.isEditingText();
        if (meta && key === "s") {
            event.preventDefault();
            handlers.save();
            return;
        }
        if (isField(event.target) || editing) {
            return;
        }
        if (meta && key === "z") {
            event.preventDefault();
            handlers.undo();
        } else if (meta && key === "y") {
            event.preventDefault();
            handlers.redo();
        } else if (meta && key === "c") {
            event.preventDefault();
            handlers.copy();
        } else if (meta && key === "v") {
            event.preventDefault();
            handlers.paste();
        } else if (meta && key === "d") {
            event.preventDefault();
            handlers.duplicate();
        } else if (meta && key === "a") {
            event.preventDefault();
            handlers.selectAll();
        } else if (event.key === "Delete" || event.key === "Backspace") {
            event.preventDefault();
            handlers.remove();
        } else if (event.key.startsWith("Arrow")) {
            event.preventDefault();
            const step = event.shiftKey ? 10 : 1;
            const moves = {
                arrowleft: [-step, 0],
                arrowright: [step, 0],
                arrowup: [0, -step],
                arrowdown: [0, step],
            };
            const delta = moves[key];
            if (delta) {
                handlers.nudge(delta[0], delta[1]);
            }
        }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
}
