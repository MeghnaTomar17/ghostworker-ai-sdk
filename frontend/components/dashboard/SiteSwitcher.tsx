"use client";

type Site = {
  id: string;
  label: string;
  companyId: string;
  workflowType: string;
  page: string;
};

type SiteSwitcherProps = {
  sites: Site[];
  activeSite: Site;
  onChange: (site: Site) => void;
};

export function SiteSwitcher({ sites, activeSite, onChange }: SiteSwitcherProps) {
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.03] p-1">
      {sites.map((site) => {
        const active = site.id === activeSite.id;
        return (
          <button
            key={site.id}
            type="button"
            onClick={() => onChange(site)}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
              active
                ? "bg-cyan-400 text-zinc-950 shadow-[0_0_24px_rgba(34,211,238,0.25)]"
                : "text-zinc-400 hover:bg-white/[0.05] hover:text-zinc-100"
            }`}
          >
            {site.label}
          </button>
        );
      })}
    </div>
  );
}
