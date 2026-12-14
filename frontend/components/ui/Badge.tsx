import type { ReactNode } from "react";

type Variant = "neutral" | "info" | "success" | "warning" | "danger";

const VARIANT_CLASSES: Record<Variant, string> = {
  neutral: "bg-slate-100 text-slate-700 border-slate-200",
  info: "bg-indigo-50 text-indigo-700 border-indigo-200",
  success: "bg-emerald-50 text-emerald-700 border-emerald-200",
  warning: "bg-amber-50 text-amber-800 border-amber-200",
  danger: "bg-rose-50 text-rose-700 border-rose-200",
};

export function Badge({
  children,
  variant = "neutral",
}: {
  children: ReactNode;
  variant?: Variant;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]}`}
    >
      {children}
    </span>
  );
}

export function statusVariant(status: string): Variant {
  switch (status) {
    case "OPEN":
    case "PENDING":
      return "warning";
    case "IN_PROGRESS":
    case "PROCESSING":
    case "SHIPPED":
    case "CONFIRMED":
      return "info";
    case "RESOLVED":
    case "DELIVERED":
      return "success";
    case "CLOSED":
    case "CANCELLED":
    case "RETURNED":
    case "URGENT":
    case "HIGH":
      return "danger";
    default:
      return "neutral";
  }
}
