import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

export default function StatCard({ label, value, icon, accent = "cyan", note, badge }) {
  const tint = {
    cyan: "text-primary bg-raised ring-1 ring-edge",
    violet: "text-cyan-deep bg-cyan/10 ring-1 ring-cyan/20",
    high: "text-high bg-red-50 ring-1 ring-red-200/70",
    medium: "text-medium bg-amber-50 ring-1 ring-amber-200/70",
    low: "text-low bg-emerald-50 ring-1 ring-emerald-200/70",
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
