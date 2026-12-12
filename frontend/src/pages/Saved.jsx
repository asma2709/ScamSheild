import { useCallback, useEffect, useMemo, useState } from "react";
import Button from "../components/ui/Button.jsx";
import ConfirmationDialog from "../components/ui/ConfirmationDialog.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import LoadingState from "../components/ui/LoadingState.jsx";
import Pagination from "../components/ui/Pagination.jsx";
import RiskBadge from "../components/ui/RiskBadge.jsx";
import SampleDataNotice from "../components/ui/SampleDataNotice.jsx";
import { RISK_LEVELS, categoryIcon, categoryLabel, formatDate } from "../utils/constants.js";
import { sampleSavedReports } from "../utils/sampleData.js";
import { useToast } from "../context/ToastContext.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";

const PAGE_SIZE = 6;
const selectCls = "h-11 rounded-lg border border-edge bg-surface px-3 text-ink focus:border-primary focus:outline-none";

const SORTERS = {
  newest: (a, b) => b.savedOn.localeCompare(a.savedOn),
  score_desc: (a, b) => b.score - a.score,
  score_asc: (a, b) => a.score - b.score,
};

export default function Saved() {
  const notify = useToast();
  const { t } = usePreferences();
  const [reports, setReports] = useState(sampleSavedReports);
  const [query, setQuery] = useState("");
  const [risk, setRisk] = useState("all");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [pending, setPending] = useState(null);
  const [viewState, setViewState] = useState("ready"); // API-ready: ready | loading | error
  const cancel = useCallback(() => setPending(null), []);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return reports
      .filter((r) =>
        (!q || r.title.toLowerCase().includes(q) || categoryLabel(r.category).toLowerCase().includes(q)) &&
        (risk === "all" || r.riskLevel === risk))
      .sort(SORTERS[sort] ?? SORTERS.newest);
  }, [reports, query, risk, sort]);

  useEffect(() => { setPage(1); }, [query, risk, sort, reports.length]);

  const totalPages = Math.max(1, Math.ceil(visible.length / PAGE_SIZE));
  const paged = visible.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const filtered = query || risk !== "all" || sort !== "newest";
  const reset = () => { setQuery(""); setRisk("all"); setSort("newest"); };

  const confirmRemove = () => {
    setReports((list) => list.filter((r) => r.id !== pending.id));
    notify({ type: "info", title: "Removed from this preview", message: "This only changed the demo list in your browser. Saved reports will be stored in your account in a later phase." });
    setPending(null);
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold tracking-wider text-primary uppercase">{t("saved_eyebrow")}</p>
        <h2 className="mt-1 text-2xl font-bold text-ink sm:text-3xl">{t("saved_title")}</h2>
        <p className="mt-1 text-dim">{t("saved_subtitle")}</p>
      </div>
      <SampleDataNotice><strong>Demonstration data.</strong> Removing a card here only affects this preview and resets when you reload.</SampleDataNotice>

      {reports.length > 0 && (
        <div className="arctic-card grid gap-3 rounded-2xl border border-edge bg-surface p-4 md:grid-cols-[1fr_11rem_11rem_auto]">
          <FormInput id="saved-search" type="search" icon="search" placeholder="Search saved reports" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search saved reports" />
          <select aria-label="Filter saved reports by risk" value={risk} onChange={(e) => setRisk(e.target.value)} className={selectCls}>
            <option value="all">All risk levels</option>
            {RISK_LEVELS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
          </select>
          <select aria-label="Sort saved reports" value={sort} onChange={(e) => setSort(e.target.value)} className={selectCls}>
            <option value="newest">Recently saved</option>
            <option value="score_desc">Highest risk</option>
            <option value="score_asc">Lowest risk</option>
          </select>
          <Button variant="ghost" onClick={reset} disabled={!filtered}>{t("btn_reset")}</Button>
        </div>
      )}

      {viewState === "loading" ? (
        <LoadingState label="Loading saved reports…" />
      ) : viewState === "error" ? (
        <ErrorState title="Could not load saved reports" onRetry={() => setViewState("ready")} />
      ) : visible.length ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {paged.map((r) => (
              <article key={r.id} className="arctic-card flex flex-col rounded-2xl border border-edge bg-surface p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-edge-strong">
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex items-center gap-1.5 rounded-md bg-raised px-2.5 py-0.5 text-sm font-semibold text-primary">
                    <Icon name={categoryIcon(r.category)} className="h-4 w-4" />{categoryLabel(r.category)}
                  </span>
                  <RiskBadge level={r.riskLevel} />
                </div>
                <h3 className="mt-4 flex-1 font-body text-base font-bold text-ink">{r.title}</h3>
                <div className="mt-3 flex items-center justify-between text-sm text-dim">
                  <span className="flex items-center gap-1.5"><Icon name="bookmark" className="h-4 w-4 text-primary" />Saved {formatDate(r.savedOn)}</span>
                  <span className="font-semibold text-ink tabular-nums">{r.score}/100</span>
                </div>
                <div className="mt-4 flex gap-2 border-t border-edge pt-4">
                  <Button to={`/results?id=${r.id}`} variant="secondary" size="sm" className="flex-1">{t("btn_view_report")}</Button>
                  <Button variant="ghost" size="sm" icon="trash" onClick={() => setPending(r)} aria-label={`Remove ${r.title}`}>Remove</Button>
                </div>
              </article>
            ))}
          </div>
          <Pagination page={page} totalPages={totalPages} totalItems={visible.length} pageSize={PAGE_SIZE} onPageChange={setPage} />
        </div>
      ) : reports.length ? (
        <EmptyState title="No saved reports match your search" message="Try clearing the search or selecting another risk level."
          action={<Button variant="secondary" onClick={reset}>Reset filters</Button>} />
      ) : (
        <EmptyState icon="bookmark" title="No saved reports" message="Save a report from its results page to keep it here."
          action={<div className="flex flex-wrap justify-center gap-3"><Button to="/analyze" icon="scan">Analyze an opportunity</Button><Button variant="secondary" onClick={() => setReports(sampleSavedReports)}>Restore demo data</Button></div>} />
      )}

      <ConfirmationDialog open={Boolean(pending)} title="Remove this saved report?" danger confirmLabel="Remove report"
        message={pending ? `“${pending.title}” will be removed from your saved reports. Its entry in Analysis History stays.` : ""}
        onConfirm={confirmRemove} onCancel={cancel} />
    </div>
  );
}
