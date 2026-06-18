import { createObserver } from "./observer";
import { applyAutofill } from "./autofill";
import type { GhostWorkerConfig, GhostWorkerEvent, GhostWorkerSession } from "./types";

const DEFAULT_BACKEND = "http://localhost:8000/api/v1";

class GhostWorkerClient {
  private config: GhostWorkerConfig | null = null;
  private session: GhostWorkerSession | null = null;
  private stopObserver: (() => void) | null = null;

  async init(config: GhostWorkerConfig): Promise<GhostWorkerSession> {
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
    const session = (await response.json()) as GhostWorkerSession;
    this.session = session;
    this.stopObserver?.();
    this.stopObserver = createObserver((event) => this.track(event));
    return session;
  }

  async track(event: GhostWorkerEvent): Promise<void> {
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

  destroy(): void {
    this.stopObserver?.();
    this.stopObserver = null;
  }
}

export const GhostWorker = new GhostWorkerClient();
export default GhostWorker;

