type BadgeVariant = "default" | "success" | "warning" | "error" | "info" | "muted";

const variants: Record<BadgeVariant, string> = {
  default: "bg-zinc-800 text-zinc-200 ring-zinc-700",
  success: "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30",
  warning: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
  error: "bg-rose-500/15 text-rose-300 ring-rose-500/30",
  info: "bg-cyan-500/15 text-cyan-300 ring-cyan-500/30",
  muted: "bg-zinc-800/60 text-zinc-500 ring-zinc-800",
};

export function Badge({
  children,
  variant = "default",
}: {
  children: React.ReactNode;
  variant?: BadgeVariant;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${variants[variant]}`}
    >
      {children}
    </span>
  );
}

export function statusVariant(status: string): BadgeVariant {
  switch (status) {
    case "completed":
      return "success";
    case "processing":
      return "info";
    case "failed":
      return "error";
    case "pending":
      return "warning";
    default:
      return "default";
  }
}
