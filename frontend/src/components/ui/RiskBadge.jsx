import { cn } from "../../utils/cn.js";

const STYLES = {
  critical: { label: "Critical risk", cls: "bg-high/15 text-high border-high/50", dot: "bg-high" },
  high: { label: "High risk", cls: "bg-high/10 text-high border-high/35", dot: "bg-high" },
  medium: { label: "Medium risk", cls: "bg-medium/12 text-medium border-medium/35", dot: "bg-medium" },
  low: { label: "Low risk", cls: "bg-low/12 text-low border-low/35", dot: "bg-low" },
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
