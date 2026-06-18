// GhostWorker SDK - Bundled JavaScript Version
// Auto-generated from TypeScript sources

(function() {
    'use strict';

    const DEFAULT_BACKEND = "http://localhost:8000/api/v1";

    // CSS escape utility
    function cssEscape(value) {
        if (typeof CSS !== "undefined" && CSS.escape) return CSS.escape(value);
        return value.replace(/[^a-zA-Z0-9_-]/g, "\\$&");
    }

    // Autofill module
    function applyAutofill(fields) {
        Object.entries(fields).forEach(([name, value]) => {
            const selector = [
                `[name="${cssEscape(name)}"]`,
                `#${cssEscape(name)}`,
                `[data-ghostworker-field="${cssEscape(name)}"]`
            ].join(",");
            const element = document.querySelector(selector);
            if (!element) return;
            setElementValue(element, value);
        });
    }

    function setElementValue(element, value) {
    const text = String(value ?? "");

    if (element instanceof HTMLInputElement) {
        if (element.type === "checkbox") {
            element.checked = Boolean(value);
        } 
        else if (element.type === "radio") {
            element.checked = element.value === text;
        } 
        else {
            let finalValue = text;

            // Convert DD/MM/YYYY or DD-MM-YYYY -> YYYY-MM-DD
            if (element.type === "date" && text) {
                const match = text.match(/^(\d{2})[\/-](\d{2})[\/-](\d{4})$/);

                if (match) {
                    const [, dd, mm, yyyy] = match;
                    finalValue = `${yyyy}-${mm}-${dd}`;
                }
            }

            element.value = finalValue;
        }

        element.dispatchEvent(new Event("input", { bubbles: true }));
        element.dispatchEvent(new Event("change", { bubbles: true }));
        return;
    }

    if (
        element instanceof HTMLTextAreaElement ||
        element instanceof HTMLSelectElement
    ) {
        element.value = text;
        element.dispatchEvent(new Event("input", { bubbles: true }));
        element.dispatchEvent(new Event("change", { bubbles: true }));
    }
}
    // Observer module
    const STUCK_MS = 30000;

    function estimateCompletion(form) {
        if (!form) return 0;
        const fields = Array.from(form.querySelectorAll("input, select, textarea"));
        if (!fields.length) return 0;
        const filled = fields.filter((field) => {
            if (field instanceof HTMLInputElement && field.type === "file") {
                return field.files && field.files.length > 0;
            }
            if (field instanceof HTMLInputElement && ["checkbox", "radio"].includes(field.type)) {
                return field.checked;
            }
            return Boolean(field.value);
        });
        return Math.round((filled.length / fields.length) * 100);
    }

    function createObserver(track) {
        let lastClick = 0;
        let rageClicks = 0;
        let inactivityTimer = window.setTimeout(() => {
            track({ type: "friction_detected", metadata: { stuck_duration: 30 } });
        }, STUCK_MS);

        const resetInactivity = () => {
            window.clearTimeout(inactivityTimer);
            inactivityTimer = window.setTimeout(() => {
                track({ type: "friction_detected", metadata: { stuck_duration: 30 } });
            }, STUCK_MS);
        };

        const onClick = () => {
            const now = Date.now();
            rageClicks = now - lastClick < 700 ? rageClicks + 1 : 0;
            lastClick = now;
            resetInactivity();
            if (rageClicks >= 3) {
                track({ type: "rage_click", metadata: { rage_clicks: rageClicks } });
            }
        };

        const onChange = (event) => {
            resetInactivity();
            const target = event.target;
            if (!target) return;
            if (target instanceof HTMLInputElement && target.type === "file") {
                track({
                    type: "document_uploaded",
                    metadata: {
                        uploaded_docs: [target.name || target.id || "document"],
                        field: target.name || target.id || null,
                    },
                });
                return;
            }
            track({
                type: "field_changed",
                metadata: {
                    field: target.name || target.id || null,
                    form_completion: estimateCompletion(target.form),
                },
            });
        };

        window.addEventListener("click", onClick, true);
        window.addEventListener("change", onChange, true);
        window.addEventListener("input", resetInactivity, true);

        track({ type: "page_view", metadata: { current_page: window.location.href } });

        return () => {
            window.clearTimeout(inactivityTimer);
            window.removeEventListener("click", onClick, true);
            window.removeEventListener("change", onChange, true);
            window.removeEventListener("input", resetInactivity, true);
        };
    }

    // Main client class
    class GhostWorkerClient {
        constructor() {
            this.config = null;
            this.session = null;
            this.stopObserver = null;
        }

        async init(config) {
            this.config = { backendURL: DEFAULT_BACKEND, workflowType: "generic", ...config };
            const response = await fetch(`${this.config.backendURL}/sdk/init`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    api_key: this.config.apiKey,
                    company_id: this.config.companyId,
                    workflow_type: this.config.workflowType,
                    backend_url: this.config.backendURL,
                    current_page: window.location.href,
                    context: { user_agent: navigator.userAgent, form_completion: 0 },
                }),
            });
            const session = await response.json();
            this.session = session;
            this.stopObserver?.();
            this.stopObserver = createObserver((event) => this.track(event));
            return session;
        }

        async track(event) {
            if (!this.config || !this.session) return;
            const response = await fetch(`${this.config.backendURL}/sdk/events`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    session_id: this.session.session_id,
                    event_type: event.type,
                    metadata: event.metadata,
                }),
            });
            const result = await response.json();
            if (result?.decision?.action === "autofill") {
                applyAutofill(result.decision.fields ?? {});
            }
        }

        destroy() {
            this.stopObserver?.();
            this.stopObserver = null;
        }
    }

    // Export to global scope
    window.GhostWorker = new GhostWorkerClient();
    window.GhostWorkerSDK = window.GhostWorker;

})();
