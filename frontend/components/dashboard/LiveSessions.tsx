"use client";

import type { SDKSession } from "@/lib/types";

type LiveSessionsProps = {
  sessions: SDKSession[];
  selectedSessionId: string;
  onSelect: (sessionId: string) => void;
};

const frictionStyles: Record<string, string> = {
  low: "bg-emerald-400/10 text-emerald-300 ring-emerald-400/20",
  medium: "bg-amber-400/10 text-amber-300 ring-amber-400/20",
  high: "bg-rose-400/10 text-rose-300 ring-rose-400/20",
};

export function LiveSessions({ sessions, selectedSessionId, onSelect }: LiveSessionsProps) {
  return (
    <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
      <div className="mb-5 flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-zinc-50">Live sessions</h2>
          <p className="text-sm text-zinc-500">SDK traffic across embedded client sites</p>
        </div>
        <span className="rounded-full bg-cyan-400/10 px-3 py-1 text-xs font-medium text-cyan-300 ring-1 ring-cyan-400/20">
          {sessions.length} active
        </span>
      </div>

      <div className="space-y-3">
        {sessions.length === 0 ? (
          <div className="rounded-lg border border-dashed border-white/[0.08] p-5 text-sm text-zinc-500">
            No SDK sessions are streaming yet.
          </div>
        ) : (
          sessions.map((session) => {
            const active = session.session_id === selectedSessionId;
            return (
              <button
                key={session.session_id}
                type="button"
                onClick={() => onSelect(session.session_id)}
                className={`w-full rounded-lg border p-4 text-left transition ${
                  active
                    ? "border-cyan-400/40 bg-cyan-400/[0.08]"
                    : "border-white/[0.06] bg-white/[0.02] hover:border-white/[0.12] hover:bg-white/[0.04]"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-medium text-zinc-100">{session.workflow_type}</p>
                    <p className="mt-1 max-w-72 truncate text-xs text-zinc-500">
                      {session.current_page ?? session.session_id}
                    </p>
                  </div>
                  <span className={`rounded-full px-2.5 py-1 text-xs ring-1 ${frictionStyles[session.friction_level] ?? frictionStyles.low}`}>
                    {session.friction_level}
                  </span>
                </div>
                <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                  <div
                    className="h-full rounded-full bg-cyan-300"
                    style={{ width: `${session.completion_percent}%` }}
                  />
                </div>
                <div className="mt-2 flex justify-between text-xs text-zinc-500">
                  <span>{session.status}</span>
                  <span>{session.completion_percent}%</span>
                </div>
              </button>
            );
          })
        )}
      </div>
    </section>
  );
}
