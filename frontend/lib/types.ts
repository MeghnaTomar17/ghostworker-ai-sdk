export type ApiErrorBody = {
  error: { code: string; message: string; details?: unknown };
};

export type HealthResponse = {
  status: string;
  database: string;
};

export type SDKDecision = {
  action: "wait" | "extract" | "validate" | "autofill" | "escalate";
  confidence: number;
  reason: string;
  fields: Record<string, unknown>;
};

export type SDKSession = {
  session_id: string;
  company_id: string;
  workflow_type: string;
  current_page: string | null;
  status: string;
  friction_level: string;
  completion_percent: number;
  context: Record<string, unknown>;
  updated_at: string;
};

export type SDKSessionResponse = SDKSession & {
  decision: SDKDecision;
  created_at: string;
};

export type SDKSessionsResponse = {
  sessions: SDKSession[];
};

export type SDKTimelineEvent = {
  id: string;
  event_type: string;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type SDKTimelineResponse = {
  session_id: string;
  events: SDKTimelineEvent[];
};

export type SDKEventResponse = {
  event_id: string;
  session_id: string;
  event_type: string;
  decision: SDKDecision;
  created_at: string;
};

export type UploadResponse = {
  workflow_id: string;
  document_id: string;
  doc_type: string;
  file_path: string;
  mime_type: string;
  extraction_status: string;
  created_at: string;
};

export type WorkflowStatus = {
  workflow_id: string;
  status: string;
  confidence_score: string | null;
  automation_result_path: string | null;
  document_count: number;
  extracted_field_count: number;
  validation_result_count: number;
  agent_activity_count: number;
  log_count: number;
  created_at: string;
  updated_at: string;
};

export type WorkflowLogEntry = {
  id: string;
  source: string;
  level?: string | null;
  agent_name?: string | null;
  status?: string | null;
  message?: string | null;
  input_summary?: string | null;
  output_summary?: string | null;
  error?: string | null;
  duration_ms?: number | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
};

export type WorkflowLogsResponse = {
  workflow_id: string;
  entries: WorkflowLogEntry[];
};

export type DocumentSummary = {
  id: string;
  doc_type: string;
  file_path: string;
  mime_type: string;
  extraction_status: string;
  created_at: string;
};

export type WorkflowSummary = {
  workflow_id: string;
  status: string;
  confidence_score: string | null;
  automation_result_path: string | null;
  summary: Record<string, unknown> | null;
  documents: DocumentSummary[];
  extracted_fields: { id: string; document_id: string; fields: Record<string, unknown>; confidence: string | null; created_at: string }[];
  validation_results: { id: string; errors: Record<string, unknown>[]; mismatch_flags: Record<string, unknown>; confidence: string | null; created_at: string }[];
  agent_activity: { id: string; agent_name: string; status: string; duration_ms: number | null; created_at: string }[];
  created_at: string;
  updated_at: string;
};

export type ExtractedDocumentResult = {
  document_id: string;
  doc_type: string;
  extraction_status: string;
  extracted_field_id: string | null;
  fields: Record<string, unknown>;
  raw_text: string | null;
  confidence: string | null;
  error: string | null;
};

export type ExtractResponse = {
  workflow_id: string;
  documents_processed: number;
  documents_succeeded: number;
  documents_failed: number;
  results: ExtractedDocumentResult[];
};

export type ValidationResponse = {
  workflow_id: string;
  validation_result_id: string;
  confidence: string;
  errors: Record<string, unknown>[];
  mismatch_flags: Record<string, unknown>;
  created_at: string;
};

export type StartWorkflowResponse = {
  workflow_id: string;
  status: string;
  message: string;
};

export type DocType = "aadhaar" | "pan" | "matric_certificate";
