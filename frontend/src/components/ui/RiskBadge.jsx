import { cn } from "../../utils/cn.js";

const STYLES = {
  high: { label: "High risk", cls: "bg-red-50 text-red-700 border-red-200", dot: "bg-high" },
  medium: { label: "Medium risk", cls: "bg-amber-50 text-amber-800 border-amber-200", dot: "bg-medium" },
  low: { label: "Low risk", cls: "bg-emerald-50 text-emerald-700 border-emerald-200", dot: "bg-low" },
};

export default function RiskBadge({ level, size = "sm", className }) {
  const s = STYLES[level] ?? STYLES.medium;
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full border font-semibold whitespace-nowrap",
      size === "lg" ? "px-3.5 py-1 text-sm" : "px-2.5 py-0.5 text-xs", s.cls, className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", s.dot)} aria-hidden="true" />
      {s.label}
    </span>
  );
}
