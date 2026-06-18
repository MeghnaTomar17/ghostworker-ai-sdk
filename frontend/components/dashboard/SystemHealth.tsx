import { fetchHealth } from "@/lib/api";
import { Badge } from "@/components/ui/Badge";

export async function SystemHealth() {
  let ok = false;
  let database = "unknown";
  let error: string | null = null;

  try {
    const health = await fetchHealth();
    ok = health.status === "ok" && health.database === "connected";
    database = health.database;
  } catch (e) {
    error = e instanceof Error ? e.message : "Unreachable";
  }

  return (
    <section className="rounded-2xl border border-white/[0.06] bg-zinc-900/40 p-5">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-zinc-200">System health</h2>
        <Badge variant={ok ? "success" : "error"}>
          {ok ? "Operational" : "Degraded"}
        </Badge>
      </div>
      <dl className="mt-4 space-y-3 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-zinc-500">API</dt>
          <dd className="font-mono text-zinc-300">FastAPI :8000</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-zinc-500">PostgreSQL</dt>
          <dd className="font-mono text-zinc-300">{ok ? database : "—"}</dd>
        </div>
      </dl>
      {error && (
        <div className="mt-4 space-y-2 rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-300 ring-1 ring-rose-500/20">
          <p>{error}</p>
          <p className="text-rose-200/80">
            1. Start PostgreSQL (pgAdmin or{" "}
            <code className="text-rose-100">pg_ctl start</code>)<br />
            2. Then backend:{" "}
            <code className="text-rose-100">uvicorn main:app --reload --port 8000</code>
          </p>
        </div>
      )}
    </section>
  );
}
