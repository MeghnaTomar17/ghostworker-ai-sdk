import type {
  ApiErrorBody,
  ExtractResponse,
  HealthResponse,
  SDKDecision,
  SDKEventResponse,
  SDKSessionResponse,
  SDKSessionsResponse,
  SDKTimelineResponse,
  StartWorkflowResponse,
  UploadResponse,
  ValidationResponse,
  WorkflowLogsResponse,
  WorkflowStatus,
  WorkflowSummary,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  code: string;
  status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

const REQUEST_TIMEOUT_MS = 15_000;
const EXTRACT_TIMEOUT_MS = 120_000;

async function fetchWithTimeout(
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<Response> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } catch (e) {
    if (e instanceof Error && e.name === "AbortError") {
      throw new ApiError(
        "BACKEND_TIMEOUT",
        "Backend did not respond in time. Is PostgreSQL running and uvicorn started?",
        504
      );
    }
    throw new ApiError(
      "BACKEND_UNREACHABLE",
      "Cannot reach the API at " +
        API_BASE +
        ". Start backend: cd backend && uvicorn main:app --reload --port 8000",
      0
    );
  } finally {
    clearTimeout(timeout);
  }
}

async function parseResponse<T>(res: Response): Promise<T> {
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = body as ApiErrorBody;
    throw new ApiError(
      err.error?.code ?? "REQUEST_FAILED",
      err.error?.message ?? `Request failed (${res.status})`,
      res.status
    );
  }
  return body as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/health`, { cache: "no-store" });
  return parseResponse(res);
}

export async function initSDKSession(payload: {
  api_key: string;
  company_id: string;
  workflow_type: string;
  current_page?: string;
  context?: Record<string, unknown>;
}): Promise<SDKSessionResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/sdk/init`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseResponse(res);
}

export async function fetchSDKSessions(companyId?: string): Promise<SDKSessionsResponse> {
  const query = companyId ? `?company_id=${encodeURIComponent(companyId)}` : "";
  const res = await fetchWithTimeout(`${API_BASE}/sdk/sessions${query}`, { cache: "no-store" });
  return parseResponse(res);
}

export async function fetchSDKTimeline(sessionId: string): Promise<SDKTimelineResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/sdk/sessions/${sessionId}/timeline`, {
    cache: "no-store",
  });
  return parseResponse(res);
}

export async function sendSDKEvent(payload: {
  session_id: string;
  event_type: string;
  metadata?: Record<string, unknown>;
}): Promise<SDKEventResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/sdk/events`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...payload, metadata: payload.metadata ?? {} }),
  });
  return parseResponse(res);
}

export async function sendSDKDomState(payload: {
  session_id: string;
  url?: string;
  title?: string;
  active_form?: string;
  fields?: Record<string, unknown>;
  errors?: string[];
  completion_percent?: number;
}): Promise<SDKEventResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/sdk/dom-state`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseResponse(res);
}

export async function requestSDKDecision(sessionId: string): Promise<SDKDecision | null> {
  const timeline = await fetchSDKTimeline(sessionId);
  const last = timeline.events.at(-1);
  return last ? null : null;
}

export async function uploadDocument(
  file: File,
  docType: string,
  workflowId?: string,
  pdfPassword?: string
): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("doc_type", docType);
  if (workflowId) form.append("workflow_id", workflowId);
  if (pdfPassword?.trim()) form.append("pdf_password", pdfPassword.trim());

  const res = await fetchWithTimeout(`${API_BASE}/upload`, { method: "POST", body: form });
  return parseResponse(res);
}

export async function fetchWorkflowStatus(id: string): Promise<WorkflowStatus> {
  const res = await fetchWithTimeout(`${API_BASE}/workflow/status/${id}`, {
    cache: "no-store",
  });
  return parseResponse(res);
}

export async function fetchWorkflowSummary(id: string): Promise<WorkflowSummary> {
  const res = await fetchWithTimeout(`${API_BASE}/summary/${id}`, { cache: "no-store" });
  return parseResponse(res);
}

export async function fetchWorkflowLogs(id: string): Promise<WorkflowLogsResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/workflow/${id}/logs`, {
    cache: "no-store",
  });
  return parseResponse(res);
}

export async function extractWorkflow(id: string): Promise<ExtractResponse> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), EXTRACT_TIMEOUT_MS);
  try {
    const res = await fetch(`${API_BASE}/extract/${id}`, {
      method: "POST",
      signal: controller.signal,
    });
    return parseResponse<ExtractResponse>(res);
  } catch (e) {
    if (e instanceof Error && e.name === "AbortError") {
      throw new ApiError(
        "EXTRACT_TIMEOUT",
        "OCR extraction timed out. Large documents may take longer on first run.",
        504
      );
    }
    throw new ApiError(
      "BACKEND_UNREACHABLE",
      "Cannot reach the API at " + API_BASE + ". Is the backend running?",
      0
    );
  } finally {
    clearTimeout(timeout);
  }
}

export async function validateWorkflow(id: string): Promise<ValidationResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/validate/${id}`, {
    method: "POST",
  });
  return parseResponse(res);
}

export async function startWorkflow(id: string): Promise<StartWorkflowResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/workflow/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ workflow_id: id }),
  });
  return parseResponse(res);
}
