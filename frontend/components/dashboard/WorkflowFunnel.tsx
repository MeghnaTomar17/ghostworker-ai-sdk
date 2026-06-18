"use client";

import type { SDKSession } from "@/lib/types";

type WorkflowFunnelProps = {
  session: SDKSession | null;
};

const stages = ["Landing", "Form", "Upload", "Verification", "Complete"];

export function WorkflowFunnel({ session }: WorkflowFunnelProps) {
  const completion = session?.completion_percent ?? 0;
  const activeIndex = Math.min(stages.length - 1, Math.floor(completion / 25));

  return (
    <section className="rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30">
      <div className="mb-5">
        <h2 className="text-lg font-semibold text-zinc-50">Workflow funnel</h2>
        <p className="text-sm text-zinc-500">Cross-site progress and drop-off pressure</p>
      </div>
      <div className="space-y-3">
        {stages.map((stage, index) => {
          const active = index <= activeIndex;
          return (
            <div key={stage} className="flex items-center gap-3">
              <div className={`h-3 w-3 rounded-full ${active ? "bg-cyan-300 shadow-[0_0_18px_rgba(34,211,238,0.7)]" : "bg-zinc-800"}`} />
              <div className="min-w-28 text-sm text-zinc-300">{stage}</div>
              <div className="h-1 flex-1 overflow-hidden rounded-full bg-white/[0.06]">
                <div
                  className="h-full rounded-full bg-cyan-300"
                  style={{ width: active ? "100%" : "0%" }}
                />
              </div>
            </div>
          );
        })}
      </div>
      <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
          <p className="text-zinc-500">Completion</p>
          <p className="mt-1 text-2xl font-semibold text-zinc-50">{completion}%</p>
        </div>
        <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
          <p className="text-zinc-500">Drop-off risk</p>
          <p className="mt-1 text-2xl font-semibold text-zinc-50">
            {session?.friction_level === "high" ? "High" : session?.friction_level === "medium" ? "Med" : "Low"}
          </p>
        </div>
      </div>
    </section>
  );
}
