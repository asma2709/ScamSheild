import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

/** Clean pagination bar for lists and tables. */
export default function Pagination({ page, totalPages, totalItems, pageSize, onPageChange, className }) {
  if (totalPages <= 1) return null;
  const start = (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, totalItems);
  const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

  return (
    <nav aria-label="Pagination" className={cn("flex flex-col items-center justify-between gap-3 border-t border-edge pt-4 sm:flex-row", className)}>
      <p className="text-sm text-dim tabular-nums">
        Showing <span className="font-semibold text-ink">{start}–{end}</span> of <span className="font-semibold text-ink">{totalItems}</span>
      </p>
      <div className="flex items-center gap-1.5">
        <button type="button" onClick={() => onPageChange(page - 1)} disabled={page <= 1}
          className="inline-flex h-9 items-center gap-1 rounded-lg border border-edge bg-surface px-3 text-sm font-semibold text-ink transition-colors hover:bg-raised disabled:cursor-not-allowed disabled:opacity-45">
          <Icon name="chevronRight" className="h-4 w-4 rotate-180" />Prev
        </button>
        {pages.map((p) => (
          <button key={p} type="button" onClick={() => onPageChange(p)} aria-current={p === page ? "page" : undefined}
            className={cn("h-9 min-w-9 rounded-lg px-2.5 text-sm font-semibold tabular-nums transition-colors",
              p === page ? "bg-primary text-surface shadow-xs" : "border border-edge bg-surface text-dim hover:bg-raised hover:text-ink")}>
            {p}
          </button>
        ))}
        <button type="button" onClick={() => onPageChange(page + 1)} disabled={page >= totalPages}
          className="inline-flex h-9 items-center gap-1 rounded-lg border border-edge bg-surface px-3 text-sm font-semibold text-ink transition-colors hover:bg-raised disabled:cursor-not-allowed disabled:opacity-45">
          Next<Icon name="chevronRight" className="h-4 w-4" />
        </button>
      </div>
    </nav>
  );
}
