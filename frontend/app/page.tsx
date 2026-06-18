import { DashboardClient } from "@/components/dashboard/DashboardClient";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="max-w-4xl">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-cyan-400/90">
          Invisible AI workforce infrastructure
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-zinc-50 sm:text-5xl">
          GhostWorker SDK control center
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-zinc-500">
          Observe embedded client sessions, monitor document intelligence, and watch AI decisions move from friction detection to secure autofill across multiple websites.
        </p>
      </section>

      <DashboardClient />
    </div>
  );
}
