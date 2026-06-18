export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(iso));
}

export function shortId(id: string, chars = 8): string {
  return id.length > chars ? `${id.slice(0, chars)}…` : id;
}

export function docTypeLabel(type: string): string {
  if (type === "matric_certificate" || type === "income_certificate") {
    return "10th Matric Certificate";
  }
  return type
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}
