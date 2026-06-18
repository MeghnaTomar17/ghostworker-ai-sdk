"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  extractWorkflow,
  fetchWorkflowLogs,
  fetchWorkflowStatus,
  fetchWorkflowSummary,
  startWorkflow,
  validateWorkflow,
} from "@/lib/api";
import { LAST_WORKFLOW_KEY } from "@/lib/constants";
import { fieldLabel, orderedFields } from "@/lib/fields";
import { docTypeLabel, formatDate, shortId } from "@/lib/format";
import type { WorkflowLogEntry, WorkflowStatus, WorkflowSummary } from "@/lib/types";
import { Badge, statusVariant } from "@/components/ui/Badge";

type Props = {
  workflowId?: string;
  onWorkflowChange?: (workflowId: string) => void;
};

const WORKFLOW_ID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function errorMessage(e: unknown, fallback: string): string {
  if (e instanceof ApiError) return `${e.code}: ${e.message}`;
  return e instanceof Error ? e.message : fallback;
}

export function WorkflowDashboard({ workflowId: initialId = "", onWorkflowChange }: Props) {
  const [workflowId, setWorkflowId] = useState(initialId);
  const [status, setStatus] = useState<WorkflowStatus | null>(null);
  const [summary, setSummary] = useState<WorkflowSummary | null>(null);
  const [logs, setLogs] = useState<WorkflowLogEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [validating, setValidating] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState<Date | null>(null);

  const activeId = workflowId.trim();

  const load = useCallback(
    async (id: string, options?: { quiet?: boolean }) => {
      const trimmed = id.trim();
      if (!trimmed) return;
      if (!options?.quiet) setLoading(true);
      setError(null);
      try {
        const [s, sum, logRes] = await Promise.all([
          fetchWorkflowStatus(trimmed),
          fetchWorkflowSummary(trimmed),
          fetchWorkflowLogs(trimmed),
        ]);
        setStatus(s);
        setSummary(sum);
        setLogs(logRes.entries);
        setWorkflowId(trimmed);
        localStorage.setItem(LAST_WORKFLOW_KEY, trimmed);
        onWorkflowChange?.(trimmed);
        setLastSyncedAt(new Date());
      } catch (e) {
        setStatus(null);
        setSummary(null);
        setLogs([]);
        setError(errorMessage(e, "Failed to load workflow"));
      } finally {
        if (!options?.quiet) setLoading(false);
      }
    },
    [onWorkflowChange]
  );

  useEffect(() => {
    if (!initialId) return;
    const timeout = window.setTimeout(() => {
      void load(initialId);
    }, 0);
    return () => window.clearTimeout(timeout);
  }, [initialId, load]);

  useEffect(() => {
    if (!WORKFLOW_ID_PATTERN.test(activeId) || status?.workflow_id === activeId) return;
    const timeout = window.setTimeout(() => {
      void load(activeId);
    }, 650);
    return () => window.clearTimeout(timeout);
  }, [activeId, status?.workflow_id, load]);

  useEffect(() => {
    if (!activeId || !status) return;
    const interval = window.setInterval(() => {
      void load(activeId, { quiet: true });
    }, status.status === "processing" ? 2500 : 7000);
    return () => window.clearInterval(interval);
  }, [activeId, status, load]);

  const runExtract = async () => {
    if (!activeId) return;
    setExtracting(true);
    setError(null);
    setNotice(null);
    try {
      const result = await extractWorkflow(activeId);
      setNotice(`OCR complete: ${result.documents_succeeded}/${result.documents_processed} succeeded`);
      await load(activeId);
    } catch (e) {
      setError(errorMessage(e, "Extraction failed"));
    } finally {
      setExtracting(false);
    }
  };

  const runValidate = async () => {
    if (!activeId) return;
    setValidating(true);
    setError(null);
    setNotice(null);
    try {
      const result = await validateWorkflow(activeId);
      setNotice(`Validation complete: confidence ${result.confidence}%`);
      await load(activeId);
    } catch (e) {
      setError(errorMessage(e, "Validation failed"));
    } finally {
      setValidating(false);
    }
  };

  const runStart = async () => {
    if (!activeId) return;
    setStarting(true);
    setError(null);
    setNotice(null);
    try {
      const result = await startWorkflow(activeId);
      setNotice(result.message);
      await load(activeId);
    } catch (e) {
      setError(errorMessage(e, "Workflow start failed"));
    } finally {
      setStarting(false);
    }
  };

  const stats = useMemo(
    () =>
      status
        ? [
            { label: "Documents", value: status.document_count, color: "text-cyan-300" },
            { label: "Extracted", value: status.extracted_field_count, color: "text-violet-300" },
            { label: "Validations", value: status.validation_result_count, color: "text-amber-300" },
            { label: "Agent steps", value: status.agent_activity_count, color: "text-emerald-300" },
          ]
        : [],
    [status]
  );

  const busy = loading || extracting || validating || starting;

  return (
    <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-zinc-200">Workflow monitor</h2>
          <p className="mt-1 text-xs text-zinc-500">
            Auto-syncing status, documents, OCR, validation, and agent activity.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {lastSyncedAt && (
            <span className="text-[11px] text-zinc-600">
              Synced {lastSyncedAt.toLocaleTimeString()}
            </span>
          )}
          {status && <Badge variant={statusVariant(status.status)}>{status.status}</Badge>}
        </div>
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-[minmax(0,1fr)_auto]">
        <input
          type="text"
          value={workflowId}
          onChange={(e) => setWorkflowId(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") void load(activeId);
          }}
          placeholder="Workflow UUID"
          className="min-w-0 rounded-xl border border-white/[0.08] bg-zinc-950/60 px-3 py-2.5 font-mono text-xs text-zinc-300 placeholder:text-zinc-600 focus:border-cyan-500/50 focus:outline-none focus:ring-1 focus:ring-cyan-500/30"
        />
        <div className="grid grid-cols-2 gap-2 sm:flex">
          <button
            type="button"
            onClick={() => load(activeId)}
            disabled={loading || !activeId}
            className="rounded-xl border border-white/10 bg-zinc-800 px-4 py-2.5 text-sm font-medium text-zinc-200 transition hover:bg-zinc-700 disabled:opacity-40"
          >
            {loading ? "Syncing" : "Sync"}
          </button>
          <button
            type="button"
            onClick={runExtract}
            disabled={busy || !activeId}
            className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-2.5 text-sm font-medium text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-40"
          >
            {extracting ? "OCR running" : "Run OCR"}
          </button>
          <button
            type="button"
            onClick={runValidate}
            disabled={busy || !activeId}
            className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-sm font-medium text-emerald-200 transition hover:bg-emerald-500/20 disabled:opacity-40"
          >
            {validating ? "Validating" : "Validate"}
          </button>
          <button
            type="button"
            onClick={runStart}
            disabled={busy || !activeId || status?.status === "processing"}
            className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-sm font-medium text-amber-200 transition hover:bg-amber-500/20 disabled:opacity-40"
          >
            {starting ? "Starting" : "Start"}
          </button>
        </div>
      </div>

      <p className="mt-2 text-[11px] text-zinc-600">
        Uploads attach to the active workflow automatically. Paste a workflow UUID and it loads itself.
      </p>

      {notice && (
        <p className="mt-3 rounded-lg bg-cyan-500/10 px-3 py-2 text-xs text-cyan-200 ring-1 ring-cyan-500/20">
          {notice}
        </p>
      )}

      {error && (
        <p className="mt-3 rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-300 ring-1 ring-rose-500/20">
          {error}
        </p>
      )}

      {!status && !loading && !error && (
        <div className="mt-8 rounded-xl border border-dashed border-white/10 py-12 text-center">
          <p className="text-sm text-zinc-500">Upload a document to start a workflow.</p>
        </div>
      )}

      {status && (
        <>
          <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {stats.map((s) => (
              <div
                key={s.label}
                className="rounded-xl border border-white/[0.05] bg-zinc-950/50 px-3 py-3"
              >
                <p className="text-[10px] uppercase tracking-wider text-zinc-600">{s.label}</p>
                <p className={`mt-1 text-2xl font-semibold tabular-nums ${s.color}`}>
                  {s.value}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-zinc-500">
            <span className="font-mono">ID {shortId(status.workflow_id, 12)}</span>
            <span>-</span>
            <span>Updated {formatDate(status.updated_at)}</span>
            <Link href={`/workflow/${status.workflow_id}`} className="text-cyan-400 hover:text-cyan-300">
              Full view
            </Link>
            {status.automation_result_path && (
              <a
                href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"}/workflow/${status.workflow_id}/screenshot`}
                target="_blank"
                rel="noreferrer"
                className="text-amber-300 hover:text-amber-200"
              >
                Screenshot
              </a>
            )}
          </div>
        </>
      )}

      {summary && summary.documents.length > 0 && (
        <div className="mt-6">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Documents</h3>
          <ul className="mt-2 space-y-2">
            {summary.documents.map((doc) => (
              <li
                key={doc.id}
                className="flex items-center justify-between gap-3 rounded-lg border border-white/[0.05] bg-zinc-950/40 px-3 py-2.5"
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium text-zinc-200">{docTypeLabel(doc.doc_type)}</p>
                  <p className="truncate font-mono text-[10px] text-zinc-600">{doc.file_path}</p>
                </div>
                <Badge
                  variant={
                    doc.extraction_status === "completed"
                      ? "success"
                      : doc.extraction_status === "failed"
                        ? "error"
                        : "warning"
                  }
                >
                  {doc.extraction_status}
                </Badge>
              </li>
            ))}
          </ul>
        </div>
      )}

      {summary && summary.extracted_fields.length > 0 && (
        <div className="mt-6">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
            Extracted fields
          </h3>
          <div className="mt-2 space-y-3">
            {summary.extracted_fields.map((field) => {
              const fields = orderedFields(field.fields);
              return (
                <div key={field.id} className="rounded-lg border border-white/[0.05] bg-zinc-950/40 px-3 py-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-medium text-zinc-200">
                      {docTypeLabel(String(field.fields.document_type ?? "document"))}
                    </p>
                    {field.confidence && <span className="text-[10px] text-cyan-300">{field.confidence}% OCR</span>}
                  </div>
                  <dl className="mt-3 grid gap-2 sm:grid-cols-2">
                    {fields.slice(0, 8).map(([key, value]) => (
                      <div key={key}>
                        <dt className="text-[10px] uppercase tracking-wider text-zinc-600">
                          {fieldLabel(key)}
                        </dt>
                        <dd className="mt-0.5 break-words text-xs text-zinc-300">{String(value)}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {summary && summary.validation_results.length > 0 && (
        <div className="mt-6">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Validation</h3>
          <div className="mt-2 space-y-3">
            {summary.validation_results.map((result) => (
              <div key={result.id} className="rounded-lg border border-white/[0.05] bg-zinc-950/40 px-3 py-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-medium text-zinc-200">Confidence {result.confidence ?? "0"}%</p>
                  <span className="text-[10px] text-zinc-500">
                    {result.errors.length} issue{result.errors.length === 1 ? "" : "s"}
                  </span>
                </div>
                {result.errors.length === 0 ? (
                  <p className="mt-2 text-xs text-emerald-300">All deterministic checks passed.</p>
                ) : (
                  <ul className="mt-2 space-y-1">
                    {result.errors.slice(0, 3).map((issue, index) => (
                      <li key={index} className="text-xs text-rose-300">
                        {String(issue.code ?? "VALIDATION_ISSUE")}: {String(issue.message ?? "")}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {logs.length > 0 && (
        <div className="mt-6">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Activity</h3>
          <ul className="mt-2 max-h-56 space-y-2 overflow-y-auto">
            {logs.slice(0, 6).map((entry) => (
              <li key={entry.id} className="rounded-lg border border-white/[0.04] bg-zinc-950/30 px-3 py-2 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-zinc-500">{formatDate(entry.created_at)}</span>
                  <span className="text-zinc-700">-</span>
                  <span className="text-zinc-400">{entry.agent_name ?? entry.source}</span>
                  {entry.status && <Badge variant={statusVariant(entry.status)}>{entry.status}</Badge>}
                </div>
                {entry.message && <p className="mt-1 text-zinc-300">{entry.message}</p>}
                {entry.output_summary && <p className="mt-1 text-zinc-400">{entry.output_summary}</p>}
                {entry.error && <p className="mt-1 text-rose-300">{entry.error}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
