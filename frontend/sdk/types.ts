export type GhostWorkerConfig = {
  apiKey: string;
  companyId: string;
  workflowType?: string;
  backendURL?: string;
};

export type GhostWorkerEvent = {
  type: string;
  metadata: Record<string, unknown>;
};

export type GhostWorkerSession = {
  session_id: string;
  company_id: string;
  workflow_type: string;
  current_page: string | null;
  status: string;
  friction_level: string;
  completion_percent: number;
  context: Record<string, unknown>;
};
