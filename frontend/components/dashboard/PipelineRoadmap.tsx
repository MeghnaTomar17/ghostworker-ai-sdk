import { PIPELINE_PHASES } from "@/lib/constants";

export function PipelineRoadmap() {
  return (
    <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
      <h2 className="text-sm font-semibold text-zinc-200">Build progress</h2>
      <p className="mt-1 text-xs text-zinc-500">Phases 1-7 live in this UI</p>
      <ul className="mt-4 space-y-2">
        {PIPELINE_PHASES.map((phase) => (
          <li
            key={phase.id}
            className="flex items-center justify-between rounded-lg px-2 py-1.5 text-sm"
          >
            <span className="text-zinc-400">
              <span className="mr-2 font-mono text-xs text-zinc-600">
                {String(phase.id).padStart(2, "0")}
              </span>
              {phase.label}
            </span>
            <span
              className={
                phase.status === "done"
                  ? "text-[10px] font-medium uppercase tracking-wider text-emerald-400"
                  : "text-[10px] font-medium uppercase tracking-wider text-zinc-600"
              }
            >
              {phase.status === "done" ? "Live" : "Soon"}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
