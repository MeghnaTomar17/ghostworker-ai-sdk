export function applyAutofill(fields: Record<string, unknown>): void {
  Object.entries(fields).forEach(([name, value]) => {
    const selector = [
      `[name="${cssEscape(name)}"]`,
      `#${cssEscape(name)}`,
      `[data-ghostworker-field="${cssEscape(name)}"]`,
    ].join(",");
    const element = document.querySelector(selector);
    if (!element) return;
    setElementValue(element, value);
  });
}

function setElementValue(element: Element, value: unknown): void {
  const text = String(value ?? "");
  if (element instanceof HTMLInputElement) {
    if (element.type === "checkbox") {
      element.checked = Boolean(value);
    } else if (element.type === "radio") {
      element.checked = element.value === text;
    } else {
      element.value = text;
    }
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
    return;
  }
  if (element instanceof HTMLTextAreaElement || element instanceof HTMLSelectElement) {
    element.value = text;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  }
}

function cssEscape(value: string): string {
  if (typeof CSS !== "undefined" && CSS.escape) return CSS.escape(value);
  return value.replace(/[^a-zA-Z0-9_-]/g, "\\$&");
}
