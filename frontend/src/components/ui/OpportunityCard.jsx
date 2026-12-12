import Icon from "./Icon.jsx";
import RiskBadge from "./RiskBadge.jsx";
import { categoryIcon, categoryLabel, formatDate } from "../../utils/constants.js";

/** One analysed opportunity: title, category, date, risk. `actions` renders on the right. */
export default function OpportunityCard({ item, dateLabel = "Analysed", date, actions }) {
  return (
    <article className="arctic-card flex flex-col gap-3 rounded-xl border border-edge bg-surface p-4 transition-all hover:border-edge-strong sm:flex-row sm:items-center sm:gap-4">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-raised text-primary">
        <Icon name={categoryIcon(item.category)} className="h-5 w-5" />
      </span>
      <div className="min-w-0 flex-1">
        <h3 className="line-clamp-2 font-body text-[0.98rem] font-bold text-ink" title={item.title}>{item.title}</h3>
        <p className="mt-0.5 text-sm text-faint">
          {categoryLabel(item.category)} <span aria-hidden="true">/</span> {dateLabel} {formatDate(date ?? item.date)}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <RiskBadge level={item.riskLevel} />
        <span className="w-14 text-sm text-dim tabular-nums">{item.score}/100</span>
        {actions}
      </div>
    </article>
  );
}
