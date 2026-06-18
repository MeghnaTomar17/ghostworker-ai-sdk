import type { DocType } from "./types";

export const DOC_TYPES: { value: DocType; label: string; hint: string }[] = [
  { value: "aadhaar", label: "Aadhaar", hint: "Government ID card" },
  { value: "pan", label: "PAN", hint: "Tax identification" },
  {
    value: "matric_certificate",
    label: "10th matric",
    hint: "Class 10 marksheet",
  },
];

export const PIPELINE_PHASES = [
  { id: 1, label: "Foundation", status: "done" as const },
  { id: 2, label: "Database", status: "done" as const },
  { id: 3, label: "REST API", status: "done" as const },
  { id: 4, label: "OCR", status: "done" as const },
  { id: 5, label: "Validation", status: "done" as const },
  { id: 6, label: "Agents", status: "done" as const },
  { id: 7, label: "Automation", status: "done" as const },
  { id: 8, label: "Live feed", status: "upcoming" as const },
];

export const LAST_WORKFLOW_KEY = "ghostworker:last_workflow_id";
