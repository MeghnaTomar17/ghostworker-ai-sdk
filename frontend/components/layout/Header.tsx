import Link from "next/link";

export function Header() {
  return (
    <header className="sticky top-0 z-50 border-b border-white/[0.06] bg-[#07080c]/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-[1400px] items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="group flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400/20 to-violet-500/20 ring-1 ring-cyan-400/30">
            <span className="text-sm font-bold text-cyan-300">GW</span>
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight text-zinc-100">
              GhostWorker SDK
            </p>
            <p className="text-[11px] text-zinc-500">Invisible AI workforce</p>
          </div>
        </Link>

        <nav className="flex items-center gap-1 text-sm">
          <Link href="/" className="rounded-lg px-3 py-2 text-zinc-400 transition hover:bg-white/[0.04] hover:text-zinc-100">
            Control center
          </Link>
          <Link href="/demo/university" className="rounded-lg px-3 py-2 text-zinc-500 transition hover:bg-white/[0.04] hover:text-zinc-300">
            University demo
          </Link>
          <Link href="/demo/kyc" className="rounded-lg px-3 py-2 text-zinc-500 transition hover:bg-white/[0.04] hover:text-zinc-300">
            KYC demo
          </Link>
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-lg px-3 py-2 text-zinc-500 transition hover:bg-white/[0.04] hover:text-zinc-300"
          >
            API docs
          </a>
        </nav>
      </div>
    </header>
  );
}
