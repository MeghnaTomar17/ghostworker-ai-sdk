"use client";

import type { SDKDecision } from "@/lib/types";

type DecisionPanelProps = {
  decision: SDKDecision | null;
};

const actionStyles: Record<string, string> = {
  wait: "text-zinc-300 bg-zinc-400/10 ring-zinc-400/20",
  extract: "text-cyan-300 bg-cyan-400/10 ring-cyan-400/20",
  validate: "text-violet-300 bg-violet-400/10 ring-violet-400/20",
  autofill: "text-emerald-300 bg-emerald-400/10 ring-emerald-400/20",
  escalate: "text-rose-300 bg-rose-400/10 ring-rose-400/20",
};

export function DecisionPanel({ decision }: DecisionPanelProps) {
  return (
    <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
      <div className="mb-5 flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-zinc-50">AI decision</h2>
          <p className="text-sm text-zinc-500">Current orchestration state</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase ring-1 ${actionStyles[decision?.action ?? "wait"]}`}>
          {decision?.action ?? "wait"}
        </span>
      </div>
      <div className="flex items-end justify-between gap-6">
        <div>
          <p className="text-5xl font-semibold tracking-tight text-zinc-50">
            {decision?.confidence ?? 0}<span className="text-2xl text-zinc-500">%</span>
          </p>
          <p className="mt-2 text-sm text-zinc-500">Decision confidence</p>
        </div>
        <div className="h-24 w-24 rounded-full border border-cyan-300/20 bg-cyan-300/10 shadow-[0_0_35px_rgba(34,211,238,0.18)]" />
      </div>
      <p className="mt-5 text-sm leading-6 text-zinc-300">
        {decision?.reason ?? "Session is being observed."}
      </p>
    </section>
  );
}
