"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  extractWorkflow,
  fetchWorkflowLogs,
  fetchWorkflowStatus,
  fetchWorkflowSummary,
  validateWorkflow,
} from "@/lib/api";
import { fieldLabel, orderedFields } from "@/lib/fields";
import { docTypeLabel, formatDate } from "@/lib/format";
import type { WorkflowLogEntry, WorkflowStatus, WorkflowSummary } from "@/lib/types";
import { Badge, statusVariant } from "@/components/ui/Badge";

export function WorkflowDetail({ workflowId }: { workflowId: string }) {
  const [status, setStatus] = useState<WorkflowStatus | null>(null);
  const [summary, setSummary] = useState<WorkflowSummary | null>(null);
  const [logs, setLogs] = useState<WorkflowLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [validating, setValidating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, sum, logRes] = await Promise.all([
        fetchWorkflowStatus(workflowId),
        fetchWorkflowSummary(workflowId),
        fetchWorkflowLogs(workflowId),
      ]);
      setStatus(s);
      setSummary(sum);
      setLogs(logRes.entries);
    } catch (e) {
      if (e instanceof ApiError) setError(`${e.code}: ${e.message}`);
      else setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, [workflowId]);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timeout);
  }, [load]);

  const runExtract = async () => {
    setExtracting(true);
    setError(null);
    try {
      await extractWorkflow(workflowId);
      await load();
    } catch (e) {
      if (e instanceof ApiError) setError(`${e.code}: ${e.message}`);
      else setError(e instanceof Error ? e.message : "Extraction failed");
    } finally {
      setExtracting(false);
    }
  };

  const runValidate = async () => {
    setValidating(true);
    setError(null);
    try {
      await validateWorkflow(workflowId);
      await load();
    } catch (e) {
      if (e instanceof ApiError) setError(`${e.code}: ${e.message}`);
      else setError(e instanceof Error ? e.message : "Validation failed");
    } finally {
      setValidating(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-24 rounded-2xl bg-zinc-900/60" />
        <div className="h-40 rounded-2xl bg-zinc-900/40" />
      </div>
    );
  }

  if (error || !status || !summary) {
    return (
      <div className="rounded-2xl border border-rose-500/20 bg-rose-500/5 p-8 text-center">
        <p className="text-rose-300">{error ?? "Workflow not found"}</p>
        <Link href="/" className="mt-4 inline-block text-sm text-cyan-400 hover:text-cyan-300">
          ← Back to dashboard
        </Link>
      </div>
    );
  }

  const confidence = status.confidence_score
    ? parseFloat(status.confidence_score)
    : null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            href="/"
            className="text-xs text-zinc-500 transition hover:text-zinc-300"
          >
            ← Dashboard
          </Link>
          <h1 className="mt-2 font-mono text-lg text-zinc-100">{workflowId}</h1>
          <p className="mt-1 text-sm text-zinc-500">
            Created {formatDate(status.created_at)}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Badge variant={statusVariant(status.status)}>{status.status}</Badge>
          <button
            type="button"
            onClick={runExtract}
            disabled={extracting}
            className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs text-cyan-200 hover:bg-cyan-500/20 disabled:opacity-40"
          >
            {extracting ? "Extracting…" : "Run OCR"}
          </button>
          <button
            type="button"
            onClick={load}
            className="rounded-lg border border-white/10 px-3 py-1.5 text-xs text-zinc-400 hover:bg-white/[0.04]"
          >
            Refresh
          </button>
          <button
            type="button"
            onClick={runValidate}
            disabled={validating}
            className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-200 hover:bg-emerald-500/20 disabled:opacity-40"
          >
            {validating ? "Validating..." : "Validate"}
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          ["Documents", status.document_count],
          ["Extracted fields", status.extracted_field_count],
          ["Validations", status.validation_result_count],
          ["Log entries", status.log_count],
        ].map(([label, value]) => (
          <div
            key={label as string}
            className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-4"
          >
            <p className="text-xs text-zinc-500">{label}</p>
            <p className="mt-1 text-3xl font-semibold tabular-nums text-zinc-100">
              {value as number}
            </p>
          </div>
        ))}
      </div>

      {confidence !== null && (
        <div className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
          <p className="text-xs text-zinc-500">Confidence score</p>
          <p className="mt-1 text-2xl font-semibold text-emerald-400">{confidence}%</p>
        </div>
      )}

      <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
        <h2 className="text-sm font-semibold text-zinc-200">Uploaded documents</h2>
        {summary.documents.length === 0 ? (
          <p className="mt-4 text-sm text-zinc-500">No documents yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-white/[0.06] text-xs text-zinc-500">
                  <th className="pb-2 pr-4 font-medium">Type</th>
                  <th className="pb-2 pr-4 font-medium">MIME</th>
                  <th className="pb-2 pr-4 font-medium">Extraction</th>
                  <th className="pb-2 font-medium">Uploaded</th>
                </tr>
              </thead>
              <tbody>
                {summary.documents.map((doc) => (
                  <tr key={doc.id} className="border-b border-white/[0.04] text-zinc-300">
                    <td className="py-3 pr-4">{docTypeLabel(doc.doc_type)}</td>
                    <td className="py-3 pr-4 font-mono text-xs">{doc.mime_type}</td>
                    <td className="py-3 pr-4">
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
                    </td>
                    <td className="py-3 text-xs text-zinc-500">{formatDate(doc.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
        <h2 className="text-sm font-semibold text-zinc-200">Extracted fields</h2>
        {summary.extracted_fields.length === 0 ? (
          <p className="mt-4 text-sm text-zinc-500">
            No extracted fields yet. Run OCR after uploading documents.
          </p>
        ) : (
          <div className="mt-4 space-y-4">
            {summary.extracted_fields.map((field) => (
              <div
                key={field.id}
                className="rounded-xl border border-white/[0.05] bg-zinc-950/40 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-zinc-200">
                    {docTypeLabel(String(field.fields.document_type ?? "document"))}
                  </p>
                  {field.confidence && (
                    <span className="text-xs text-cyan-300">
                      OCR confidence {field.confidence}%
                    </span>
                  )}
                </div>
                <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
                  {orderedFields(field.fields).map(([key, value]) => (
                      <div key={key}>
                        <dt className="text-[10px] uppercase tracking-wider text-zinc-600">
                          {fieldLabel(key)}
                        </dt>
                        <dd className="mt-0.5 text-zinc-300">{String(value)}</dd>
                      </div>
                    ))}
                </dl>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
        <h2 className="text-sm font-semibold text-zinc-200">Validation</h2>
        {summary.validation_results.length === 0 ? (
          <p className="mt-4 text-sm text-zinc-500">
            No validation result yet. Run validation after OCR extraction.
          </p>
        ) : (
          <div className="mt-4 space-y-4">
            {summary.validation_results.map((result) => (
              <div
                key={result.id}
                className="rounded-xl border border-white/[0.05] bg-zinc-950/40 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-zinc-200">
                    Confidence {result.confidence ?? "0"}%
                  </p>
                  <span className="text-xs text-zinc-500">
                    {formatDate(result.created_at)}
                  </span>
                </div>
                {result.errors.length === 0 ? (
                  <p className="mt-3 text-sm text-emerald-300">
                    All deterministic checks passed.
                  </p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {result.errors.map((issue, index) => (
                      <li
                        key={index}
                        className="rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-200 ring-1 ring-rose-500/20"
                      >
                        <span className="font-semibold">
                          {String(issue.code ?? "VALIDATION_ISSUE")}
                        </span>
                        <span className="ml-2 text-rose-100">
                          {String(issue.message ?? "")}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
        <h2 className="text-sm font-semibold text-zinc-200">Activity timeline</h2>
        {logs.length === 0 ? (
          <p className="mt-4 text-sm text-zinc-500">
            No logs yet — agent activity appears after Phase 6.
          </p>
        ) : (
          <ul className="mt-4 space-y-3">
            {logs.map((entry) => (
              <li
                key={entry.id}
                className="flex gap-4 rounded-xl border border-white/[0.04] bg-zinc-950/40 p-4"
              >
                <div className="w-2 shrink-0 rounded-full bg-cyan-500/40" />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="text-zinc-500">{formatDate(entry.created_at)}</span>
                    <Badge variant="muted">{entry.source}</Badge>
                    {entry.agent_name && (
                      <span className="text-cyan-400">{entry.agent_name}</span>
                    )}
                    {entry.status && (
                      <Badge variant={statusVariant(entry.status)}>{entry.status}</Badge>
                    )}
                  </div>
                  {entry.message && (
                    <p className="mt-2 text-sm text-zinc-300">{entry.message}</p>
                  )}
                  {entry.error && (
                    <p className="mt-1 text-sm text-rose-400">{entry.error}</p>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
