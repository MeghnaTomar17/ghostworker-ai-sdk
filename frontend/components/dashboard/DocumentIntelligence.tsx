"use client";

import type { SDKSession } from "@/lib/types";

type DocumentIntelligenceProps = {
  session: SDKSession | null;
};

const docs = [
  { key: "aadhaar", label: "Aadhaar" },
  { key: "pan", label: "PAN" },
  { key: "matric_certificate", label: "Matric certificate" },
];

export function DocumentIntelligence({ session }: DocumentIntelligenceProps) {
  const context = session?.context ?? {};
  const uploaded = new Set(asStringArray(context.uploaded_docs));
  const fields = asRecord(context.extracted_fields);

  return (
    <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
      <div className="mb-5">
        <h2 className="text-lg font-semibold text-zinc-50">Document intelligence</h2>
        <p className="text-sm text-zinc-500">Identity documents processed by the invisible worker</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        {docs.map((doc) => {
          const active = uploaded.has(doc.key) || uploaded.has(doc.label.toLowerCase());
          return (
            <div key={doc.key} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-4">
              <div className="flex items-center justify-between gap-2">
                <p className="font-medium text-zinc-100">{doc.label}</p>
                <span className={active ? "text-xs text-emerald-300" : "text-xs text-zinc-600"}>
                  {active ? "seen" : "idle"}
                </span>
              </div>
              <p className="mt-3 text-2xl font-semibold text-zinc-50">
                {active ? "96" : "--"}<span className="text-sm text-zinc-500">%</span>
              </p>
              <p className="mt-1 text-xs text-zinc-500">confidence</p>
            </div>
          );
        })}
      </div>
      <div className="mt-4 rounded-lg border border-white/[0.06] bg-black/20 p-4 text-sm text-zinc-400">
        {Object.keys(fields).length ? formatFields(fields) : "No extracted fields streamed yet."}
      </div>
    </section>
  );
}

function asStringArray(value: unknown): string[] {
  return Array.isArray(value) ? value.map(String) : [];
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
}

function formatFields(fields: Record<string, unknown>): string {
  return Object.entries(fields)
    .slice(0, 8)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(" | ");
}

