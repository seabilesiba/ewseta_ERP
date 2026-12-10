/** @odoo-module */

export class AutosaveController {
    constructor({ delay = 1500, onSave, onStatus }) {
        this.delay = delay;
        this.onSave = onSave;
        this.onStatus = onStatus;
        this.timer = null;
        this.dirty = false;
        this.saving = false;
        this.queued = false;
        this.lastError = "";
        this._beforeUnload = (event) => {
            if (this.dirty || this.saving) {
                event.preventDefault();
                event.returnValue = "";
            }
        };
        window.addEventListener("beforeunload", this._beforeUnload);
    }

    markDirty() {
        this.dirty = true;
        this.onStatus("unsaved");
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.flush(), this.delay);
    }

    async flush() {
        clearTimeout(this.timer);
        if (this.saving) {
            this.queued = true;
            return { ok: false, pending: true };
        }
        if (!this.dirty) {
            this.onStatus("saved");
            return { ok: true };
        }
        this.saving = true;
        this.onStatus("saving");
        try {
            await this.onSave();
            this.dirty = false;
            this.lastError = "";
            this.onStatus("saved");
            return { ok: true };
        } catch (error) {
            this.lastError = error?.data?.message || error?.message || "The design could not be saved.";
            this.onStatus("error", this.lastError);
            return { ok: false, error };
        } finally {
            this.saving = false;
            if (this.queued) {
                this.queued = false;
                if (this.dirty) {
                    await this.flush();
                }
            }
        }
    }

    dispose() {
        clearTimeout(this.timer);
        window.removeEventListener("beforeunload", this._beforeUnload);
    }
}
