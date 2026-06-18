"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  extractWorkflow,
  initSDKSession,
  sendSDKEvent,
  uploadDocument,
  validateWorkflow,
} from "@/lib/api";
import type { DocType, SDKDecision } from "@/lib/types";

type DemoKind = "university" | "kyc";

type DemoPortalProps = {
  kind: DemoKind;
};

type FormState = Record<string, string>;

type Step = {
  time: string;
  label: string;
};

const DOCS: { type: DocType; label: string }[] = [
  { type: "aadhaar", label: "Aadhaar" },
  { type: "pan", label: "PAN" },
  { type: "matric_certificate", label: "10th certificate" },
];

const COPY = {
  university: {
    title: "University Admission Portal",
    companyId: "demo_university",
    workflowType: "university_admission",
    subtitle: "Student verification flow with GhostWorker running invisibly inside the form.",
    primary: "Submit admission profile",
    fields: [
      ["name", "Student name"],
      ["dob", "Date of birth"],
      ["board_name", "Education board"],
      ["passing_year", "Passing year"],
      ["marks_summary", "Total marks"],
      ["school_name", "School name"],
    ],
  },
  kyc: {
    title: "KYC / HR Onboarding Portal",
    companyId: "demo_kyc",
    workflowType: "hr_kyc_onboarding",
    subtitle: "Identity verification flow using the same SDK in a different client site.",
    primary: "Complete onboarding",
    fields: [
      ["name", "Full name"],
      ["dob", "Date of birth"],
      ["pan_number", "PAN number"],
      ["aadhaar_number", "Aadhaar number"],
      ["address", "Address"],
    ],
  },
} as const;

export function SDKDemoPortal({ kind }: DemoPortalProps) {
  const config = COPY[kind];
  const [sessionId, setSessionId] = useState("");
  const [workflowId, setWorkflowId] = useState("");
  const [form, setForm] = useState<FormState>({});
  const [steps, setSteps] = useState<Step[]>([]);
  const [decision, setDecision] = useState<SDKDecision | null>(null);
  const [busyDoc, setBusyDoc] = useState<DocType | "">("");
  const [pdfPasswords, setPdfPasswords] = useState<Partial<Record<DocType, string>>>({});
  const [passwordPrompt, setPasswordPrompt] = useState<DocType | "">("");
  const initializedRef = useRef(false);

  const completion = useMemo(() => {
    const total = config.fields.length;
    const filled = config.fields.filter(([name]) => Boolean(form[name])).length;
    return Math.round((filled / total) * 100);
  }, [config.fields, form]);

  const log = useCallback((label: string) => {
    setSteps((current) => [...current.slice(-8), { time: new Date().toLocaleTimeString(), label }]);
  }, []);

  useEffect(() => {
    if (initializedRef.current) return;
    initializedRef.current = true;

    const boot = async () => {
      const session = await initSDKSession({
        api_key: "demo_client_key",
        company_id: config.companyId,
        workflow_type: config.workflowType,
        current_page: window.location.href,
        context: { form_completion: 0, demo_site: kind },
      });
      setSessionId(session.session_id);
      setDecision(session.decision);
      log("SDK initialized invisibly");
    };

    void boot().catch(() => log("SDK initialization failed"));
  }, [config.companyId, config.workflowType, kind, log]);

  const updateForm = useCallback((key: string, value: string) => {
    setForm((current) => ({ ...current, [key]: value }));
  }, []);

  const handleFile = useCallback(
    async (docType: DocType, file: File | undefined) => {
      if (!file || !sessionId) return;
      setBusyDoc(docType);
      try {
        log(`${docType} uploaded by user`);
        const uploaded = await uploadDocument(
          file,
          docType,
          workflowId || undefined,
          pdfPasswords[docType]
        );
        setWorkflowId(uploaded.workflow_id);
        const uploadEvent = await sendSDKEvent({
          session_id: sessionId,
          event_type: "document_uploaded",
          metadata: {
            uploaded_docs: [docType],
            workflow_id: uploaded.workflow_id,
            form_completion: completion,
          },
        });
        setDecision(uploadEvent.decision);

        log("OCR started");
        const extracted = await extractWorkflow(uploaded.workflow_id);
        const protectedFailure = extracted.results.find(
          (result) =>
            result.doc_type === docType &&
            isPasswordError(result.error)
        );
        if (protectedFailure) {
          setPasswordPrompt(docType);
          log("This PDF is password protected. Enter the password and upload it again.");
          await sendSDKEvent({
            session_id: sessionId,
            event_type: "friction_detected",
            metadata: { error_count: 1, stuck_duration: 45, reason: "pdf_password_required" },
          }).then((result) => setDecision(result.decision)).catch(() => undefined);
          return;
        }
        setPasswordPrompt("");
        const mergedFields = mergeExtractedFields(extracted.results);
        const extractEvent = await sendSDKEvent({
          session_id: sessionId,
          event_type: "ocr_completed",
          metadata: {
            uploaded_docs: DOCS.map((doc) => doc.type),
            extracted_fields: mergedFields,
            form_completion: Math.max(completion, 58),
          },
        });
        setDecision(extractEvent.decision);
        setForm((current) => ({ ...current, ...pickDemoFields(mergedFields, kind) }));
        log(`OCR completed (${extracted.documents_succeeded}/${extracted.documents_processed})`);

        const validation = await validateWorkflow(uploaded.workflow_id);
        const validationEvent = await sendSDKEvent({
          session_id: sessionId,
          event_type: "validation_completed",
          metadata: {
            validated: validation.errors.length === 0,
            confidence: validation.confidence,
            extracted_fields: pickDemoFields(mergedFields, kind),
            form_completion: 88,
          },
        });
        setDecision(validationEvent.decision);
        log("Validation completed and fields autofilled");
      } catch (error) {
        log(error instanceof Error ? error.message : "Document processing failed");
        await sendSDKEvent({
          session_id: sessionId,
          event_type: "friction_detected",
          metadata: { error_count: 1, stuck_duration: 45, form_completion: completion },
        }).then((result) => setDecision(result.decision)).catch(() => undefined);
      } finally {
        setBusyDoc("");
      }
    },
    [completion, kind, log, pdfPasswords, sessionId, workflowId]
  );

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-[#07080c] px-4 py-8 text-zinc-100 sm:px-6 lg:px-8">
      <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-12">
        <section className="lg:col-span-8">
          <div className="mb-6">
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-cyan-300">Client website</p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-5xl">{config.title}</h1>
            <p className="mt-3 max-w-2xl text-zinc-500">{config.subtitle}</p>
          </div>

          <form className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
            <div className="grid gap-4 md:grid-cols-2">
              {config.fields.map(([name, label]) => (
                <label key={name} className="block text-sm">
                  <span className="text-zinc-400">{label}</span>
                  <input
                    name={name}
                    data-ghostworker-field={name}
                    value={form[name] ?? ""}
                    onChange={(event) => updateForm(name, event.target.value)}
                    className="mt-2 w-full rounded-lg border border-white/[0.08] bg-black/30 px-3 py-3 text-zinc-100 outline-none transition focus:border-cyan-300/50"
                  />
                </label>
              ))}
            </div>

            <div className="mt-6 grid gap-3 md:grid-cols-3">
              {DOCS.map((doc) => (
                <label key={doc.type} className="rounded-lg border border-dashed border-white/[0.1] bg-white/[0.02] p-4 text-sm transition hover:border-cyan-300/40">
                  <span className="block font-medium text-zinc-200">{doc.label}</span>
                  <span className="mt-1 block text-xs text-zinc-500">Upload PDF, PNG, or JPEG</span>
                  <input
                    type="password"
                    value={pdfPasswords[doc.type] ?? ""}
                    onChange={(event) =>
                      setPdfPasswords((current) => ({ ...current, [doc.type]: event.target.value }))
                    }
                    placeholder="PDF password if protected"
                    className={`mt-3 w-full rounded-md border px-3 py-2 text-xs text-zinc-100 outline-none transition ${
                      passwordPrompt === doc.type
                        ? "border-amber-300/50 bg-amber-300/10 placeholder:text-amber-100/50"
                        : "border-white/[0.08] bg-black/30 placeholder:text-zinc-600 focus:border-cyan-300/50"
                    }`}
                  />
                  {passwordPrompt === doc.type ? (
                    <span className="mt-2 block text-xs text-amber-200">
                      Password required. For most e-PAN PDFs, use DOB in DDMMYYYY format.
                    </span>
                  ) : null}
                  <input
                    type="file"
                    name={doc.type}
                    accept="application/pdf,image/png,image/jpeg"
                    className="mt-3 block w-full text-xs text-zinc-500 file:mr-3 file:rounded-md file:border-0 file:bg-cyan-300 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-zinc-950"
                    disabled={busyDoc !== ""}
                    onChange={(event) => void handleFile(doc.type, event.target.files?.[0])}
                  />
                  {busyDoc === doc.type ? <span className="mt-2 block text-xs text-cyan-300">Processing...</span> : null}
                </label>
              ))}
            </div>

            <button
              type="button"
              className="mt-6 rounded-lg bg-cyan-300 px-5 py-3 text-sm font-semibold text-zinc-950 transition hover:bg-cyan-200"
            >
              {config.primary}
            </button>
          </form>
        </section>

        <aside className="space-y-6 lg:col-span-4">
          <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
            <h2 className="text-lg font-semibold">Invisible worker state</h2>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
                <p className="text-zinc-500">Completion</p>
                <p className="mt-1 text-2xl font-semibold">{completion}%</p>
              </div>
              <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
                <p className="text-zinc-500">Decision</p>
                <p className="mt-1 text-2xl font-semibold capitalize">{decision?.action ?? "wait"}</p>
              </div>
            </div>
            <p className="mt-4 text-sm leading-6 text-zinc-400">{decision?.reason ?? "The SDK is observing this page silently."}</p>
          </section>

          <section className="rounded-xl border border-white/[0.08] bg-black/40 p-5 font-mono text-sm shadow-2xl shadow-black/30">
            <h2 className="font-sans text-lg font-semibold text-zinc-100">Local event stream</h2>
            <div className="mt-4 space-y-3">
              {steps.length ? steps.map((step, index) => (
                <div key={`${step.time}-${index}`} className="rounded-lg border border-white/[0.06] bg-zinc-950/60 p-3">
                  <span className="text-xs text-zinc-600">{step.time}</span>
                  <p className="mt-1 text-zinc-300">{step.label}</p>
                </div>
              )) : <p className="text-zinc-500">Waiting for SDK initialization.</p>}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}

function mergeExtractedFields(results: { doc_type: string; fields: Record<string, unknown> }[]): Record<string, unknown> {
  return results.reduce<Record<string, unknown>>((merged, result) => {
    const fields = result.fields;
    if (result.doc_type === "aadhaar") {
      copyFields(merged, fields, ["name", "dob", "gender", "address", "aadhaar_number"]);
      return merged;
    }
    if (result.doc_type === "pan") {
      copyFields(merged, fields, ["pan_number"]);
      if (!merged.name) copyFields(merged, fields, ["name"]);
      if (!merged.dob) copyFields(merged, fields, ["dob"]);
      return merged;
    }
    if (result.doc_type === "matric_certificate") {
      copyFields(merged, fields, [
        "board_name",
        "passing_year",
        "marks_obtained",
        "total_marks",
        "marks_summary",
        "percentage",
        "school_name",
        "roll_number",
        "registration_number",
        "subject_results",
      ]);
      return merged;
    }
    return merged;
  }, {});
}

function copyFields(
  target: Record<string, unknown>,
  source: Record<string, unknown>,
  keys: string[]
): void {
  keys.forEach((key) => {
    const value = source[key];
    if (value !== null && value !== undefined && value !== "") target[key] = value;
  });
}

function pickDemoFields(fields: Record<string, unknown>, kind: DemoKind): Record<string, string> {
  const source = Object.fromEntries(Object.entries(fields).map(([key, value]) => [key, String(value ?? "")]));
  if (kind === "kyc") {
    return {
      name: source.name ?? "",
      dob: source.dob ?? "",
      pan_number: source.pan_number ?? "",
      aadhaar_number: source.aadhaar_number ?? "",
      address: source.aadhaar_number ? (source.address ?? "") : "",
    };
  }
  return {
    name: source.name ?? "",
    dob: source.dob ?? "",
    board_name: source.board_name ?? "",
    passing_year: source.passing_year ?? "",
    marks_summary: formatTotalMarks(fields) || "",
    school_name: cleanSchoolName(source.school_name ?? ""),
  };
}


function isPasswordError(error: string | null): boolean {
  return Boolean(error && /password/i.test(error));
}







function calculateTotalMarks(value: unknown): string {
  if (!Array.isArray(value)) return "";
  const totals = value
    .map((item) => {
      if (!item || typeof item !== "object") return Number.NaN;
      const total = (item as Record<string, unknown>).total;
      return Number(String(total ?? "").replace(/\D/g, ""));
    })
    .filter((total) => Number.isFinite(total));

  if (!totals.length) return "";
  const obtained = totals.reduce((sum, total) => sum + total, 0);
  return `${obtained}/${totals.length * 100}`;
}

function formatTotalMarks(fields: Record<string, unknown>): string {
  const obtained = String(fields.marks_obtained ?? "").replace(/\D/g, "");
  const maximum = String(fields.total_marks ?? "").replace(/\D/g, "");
  if (obtained && maximum) return `${obtained}/${maximum}`;

  const summary = String(fields.marks_summary ?? "");
  const match = summary.match(/(\d{1,4})\s*\/\s*(\d{2,4})/);
  if (match) return `${match[1]}/${match[2]}`;

  return calculateTotalMarks(fields.subject_results);
}


function cleanSchoolName(value: string): string {
  return value.replace(/^\s*\d{3,8}\s*[-:]\s*/, "").trim();
}

