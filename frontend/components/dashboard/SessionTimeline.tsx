"use client";

import type { SDKTimelineEvent } from "@/lib/types";

type SessionTimelineProps = {
  events: SDKTimelineEvent[];
};

export function SessionTimeline({ events }: SessionTimelineProps) {
  return (
    <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
      <div className="mb-5">
        <h2 className="text-lg font-semibold text-zinc-50">Session timeline</h2>
        <p className="text-sm text-zinc-500">Terminal-grade trail of SDK events</p>
      </div>
      <div className="space-y-3 font-mono text-sm">
        {events.length === 0 ? (
          <div className="rounded-lg border border-dashed border-white/[0.08] p-5 text-zinc-500">
            Waiting for SDK telemetry.
          </div>
        ) : (
          events.map((event) => (
            <div key={event.id} className="rounded-lg border border-white/[0.06] bg-black/30 p-3">
              <div className="flex flex-wrap items-center gap-2 text-xs text-zinc-500">
                <span>{new Date(event.created_at).toLocaleTimeString()}</span>
                <span className="text-cyan-300">{event.event_type}</span>
              </div>
              <p className="mt-2 break-words text-zinc-300">
                {summarizeMetadata(event.metadata)}
              </p>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

function summarizeMetadata(metadata: Record<string, unknown>): string {
  const entries = Object.entries(metadata).filter(([, value]) => value !== null && value !== undefined);
  if (!entries.length) return "Event received";
  return entries
    .slice(0, 4)
    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`)
    .join(" | ");
}

