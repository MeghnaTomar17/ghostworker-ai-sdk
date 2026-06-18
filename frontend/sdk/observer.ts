import type { GhostWorkerEvent } from "./types";

const STUCK_MS = 30_000;

export function createObserver(track: (event: GhostWorkerEvent) => void): () => void {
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

  const onChange = (event: Event) => {
    resetInactivity();
    const target = event.target as HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement | null;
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

function estimateCompletion(form: HTMLFormElement | null): number {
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
    return Boolean((field as HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement).value);
  });
  return Math.round((filled.length / fields.length) * 100);
}
