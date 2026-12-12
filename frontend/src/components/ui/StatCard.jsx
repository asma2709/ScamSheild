import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

export default function StatCard({ label, value, icon, accent = "cyan", note, badge }) {
  const tint = {
    cyan: "text-primary bg-raised ring-1 ring-edge",
    violet: "text-info bg-info/10 ring-1 ring-info/25",
    high: "text-high bg-high/10 ring-1 ring-high/25",
    medium: "text-medium bg-medium/12 ring-1 ring-medium/25",
    low: "text-low bg-low/12 ring-1 ring-low/25",
  }[accent] ?? "text-primary bg-raised ring-1 ring-edge";

  return (
    <div className="arctic-card group rounded-2xl border border-edge bg-surface p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-edge-strong">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-dim">{label}</p>
        <span className={cn("flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition-transform duration-200 group-hover:scale-105", tint)}>
          <Icon name={icon} className="h-[18px] w-[18px]" />
        </span>
      </div>
      <div className="mt-2.5 flex items-baseline justify-between gap-2">
        <p className="font-display text-3xl font-bold text-ink tabular-nums">{value}</p>
        {badge && <span className="rounded-md bg-raised px-2 py-0.5 text-xs font-semibold text-primary">{badge}</span>}
      </div>
      {note && <p className="mt-1.5 text-xs text-dim">{note}</p>}
    </div>
  );
}
