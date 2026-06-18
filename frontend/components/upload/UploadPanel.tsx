"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { ApiError, uploadDocument } from "@/lib/api";
import { DOC_TYPES, LAST_WORKFLOW_KEY } from "@/lib/constants";
import type { DocType, UploadResponse } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";

type Props = {
  initialWorkflowId?: string;
  onWorkflowChange?: (workflowId: string) => void;
  onUploaded?: (result: UploadResponse) => void;
};

function isAllowedFile(f: File): boolean {
  const allowedMimeTypes = new Set(["application/pdf", "image/png", "image/jpeg"]);
  return allowedMimeTypes.has(f.type) || /\.(pdf|png|jpe?g)$/i.test(f.name);
}

export function UploadPanel({
  initialWorkflowId = "",
  onWorkflowChange,
  onUploaded,
}: Props) {
  const [docType, setDocType] = useState<DocType>("aadhaar");
  const [file, setFile] = useState<File | null>(null);
  const [pdfPassword, setPdfPassword] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);

  const onFile = useCallback((f: File | null) => {
    if (f && !isAllowedFile(f)) {
      setFile(null);
      setError("Only PDF, PNG, JPG, and JPEG files are supported.");
      setResult(null);
      return;
    }
    setFile(f);
    if (!f || (f.type !== "application/pdf" && !/\.pdf$/i.test(f.name))) {
      setPdfPassword("");
    }
    setError(null);
    setResult(null);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const dropped = e.dataTransfer.files[0];
      if (dropped) onFile(dropped);
    },
    [onFile]
  );

  const submit = async () => {
    if (!file) {
      setError("Choose a PDF, JPEG, or PNG file.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await uploadDocument(
        file,
        docType,
        initialWorkflowId.trim() || undefined,
        pdfPassword
      );
      setResult(res);
      localStorage.setItem(LAST_WORKFLOW_KEY, res.workflow_id);
      onUploaded?.(res);
    } catch (e) {
      setResult(null);
      if (e instanceof ApiError) setError(`${e.code}: ${e.message}`);
      else setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold text-zinc-200">Upload documents</h2>
          <p className="mt-1 text-xs text-zinc-500">
            PDF, JPEG, PNG · max 10MB · one file per doc type per workflow
          </p>
        </div>
        <Badge variant="info">Phase 3</Badge>
      </div>

      <div className="mt-5 grid gap-4 sm:grid-cols-3">
        {DOC_TYPES.map((d) => (
          <button
            key={d.value}
            type="button"
            onClick={() => setDocType(d.value)}
            className={`rounded-xl border p-3 text-left transition ${
              docType === d.value
                ? "border-cyan-500/40 bg-cyan-500/10 ring-1 ring-cyan-500/30"
                : "border-white/[0.06] bg-zinc-950/40 hover:border-white/10"
            }`}
          >
            <p className="text-sm font-medium text-zinc-200">{d.label}</p>
            <p className="mt-0.5 text-xs text-zinc-500">{d.hint}</p>
          </button>
        ))}
      </div>

      <label className="mt-4 block text-xs font-medium text-zinc-500">Active workflow</label>
      <input
        type="text"
        value={initialWorkflowId}
        onChange={(e) => onWorkflowChange?.(e.target.value)}
        placeholder="New workflow will be created on first upload"
        className="mt-1 w-full rounded-xl border border-white/[0.08] bg-zinc-950/60 px-3 py-2.5 font-mono text-xs text-zinc-300 placeholder:text-zinc-600 focus:border-cyan-500/50 focus:outline-none focus:ring-1 focus:ring-cyan-500/30"
      />
      {initialWorkflowId && (
        <p className="mt-1 text-[11px] text-zinc-600">
          New uploads are added to this workflow automatically.
        </p>
      )}

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className={`mt-4 flex min-h-[140px] cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed transition ${
          dragOver
            ? "border-cyan-400/50 bg-cyan-500/5"
            : "border-white/10 bg-zinc-950/30 hover:border-white/20"
        }`}
      >
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
          className="hidden"
          id="file-input"
          onChange={(e) => onFile(e.target.files?.[0] ?? null)}
        />
        <label htmlFor="file-input" className="cursor-pointer px-6 py-8 text-center">
          {file ? (
            <>
              <p className="text-sm font-medium text-zinc-200">{file.name}</p>
              <p className="mt-1 text-xs text-zinc-500">
                {(file.size / 1024).toFixed(1)} KB · click to change
              </p>
            </>
          ) : (
            <>
              <p className="text-sm text-zinc-300">Drop file here or click to browse</p>
              <p className="mt-1 text-xs text-zinc-600">PDF, PNG, JPEG only</p>
            </>
          )}
        </label>
      </div>

      {file && (file.type === "application/pdf" || /\.pdf$/i.test(file.name)) && (
        <div className="mt-4">
          <label className="block text-xs font-medium text-zinc-500">
            PDF password (optional)
          </label>
          <input
            type="password"
            value={pdfPassword}
            onChange={(e) => setPdfPassword(e.target.value)}
            placeholder="For e-PAN, usually DOB as DDMMYYYY"
            className="mt-1 w-full rounded-xl border border-white/[0.08] bg-zinc-950/60 px-3 py-2.5 text-xs text-zinc-300 placeholder:text-zinc-600 focus:border-cyan-500/50 focus:outline-none focus:ring-1 focus:ring-cyan-500/30"
          />
          <p className="mt-1 text-[11px] text-zinc-600">
            Password is used only to open protected PDFs during OCR.
          </p>
        </div>
      )}

      {error && (
        <p className="mt-3 rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-300 ring-1 ring-rose-500/20">
          {error}
        </p>
      )}

      <button
        type="button"
        onClick={submit}
        disabled={loading || !file}
        className="mt-4 w-full rounded-xl bg-gradient-to-r from-cyan-600 to-cyan-500 px-4 py-3 text-sm font-semibold text-zinc-950 transition hover:from-cyan-500 hover:to-cyan-400 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {loading ? "Uploading…" : "Upload to pipeline"}
      </button>

      {result && (
        <div className="mt-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
          <p className="text-xs font-medium uppercase tracking-wider text-emerald-400">
            Upload successful
          </p>
          <p className="mt-2 font-mono text-xs text-zinc-400">
            workflow: {result.workflow_id}
          </p>
          <Link
            href={`/workflow/${result.workflow_id}`}
            className="mt-3 inline-flex text-sm font-medium text-cyan-400 hover:text-cyan-300"
          >
            Open workflow dashboard →
          </Link>
        </div>
      )}
    </section>
  );
}
