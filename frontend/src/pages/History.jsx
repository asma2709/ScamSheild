import { useCallback, useEffect, useMemo, useState } from "react";
import Button from "../components/ui/Button.jsx";
import ConfirmationDialog from "../components/ui/ConfirmationDialog.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import LoadingState from "../components/ui/LoadingState.jsx";
import OpportunityCard from "../components/ui/OpportunityCard.jsx";
import Pagination from "../components/ui/Pagination.jsx";
import RiskBadge from "../components/ui/RiskBadge.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { deleteHistoryRequest, getHistoryRequest } from "../services/analysisService.js";
import { CATEGORIES, RISK_LEVELS, categoryIcon, categoryLabel, formatDate } from "../utils/constants.js";

const selectCls = "h-11 rounded-lg border border-edge bg-input px-3 text-ink focus:border-primary focus:outline-none";
const PAGE_SIZE = 5;

const SORTERS = {
  newest: (a, b) => b.date.localeCompare(a.date),
  oldest: (a, b) => a.date.localeCompare(b.date),
  score_desc: (a, b) => b.score - a.score,
  score_asc: (a, b) => a.score - b.score,
};

export default function History() {
  const { t } = usePreferences();
  const notify = useToast();
  const [items, setItems] = useState([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [risk, setRisk] = useState("all");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [viewState, setViewState] = useState("loading");
  const [errorMsg, setErrorMsg] = useState("");
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadHistory = useCallback(async () => {
    setViewState("loading");
    setErrorMsg("");
    try {
      const res = await getHistoryRequest({ limit: 100 });
      const mapped = (res.items ?? []).map((item) => ({
        ...item,
        category: item.opportunity_type,
        date: item.analyzed_at,
        riskLevel: item.risk_level,
        score: item.risk_score,
      }));
      setItems(mapped);
      setViewState("ready");
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Could not load your analysis history.");
      setViewState("error");
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items
      .filter((a) =>
        (!q || a.title.toLowerCase().includes(q) || categoryLabel(a.category).toLowerCase().includes(q)) &&
        (category === "all" || a.category === category) &&
        (risk === "all" || a.riskLevel === risk))
      .sort(SORTERS[sort] ?? SORTERS.newest);
  }, [items, query, category, risk, sort]);

  useEffect(() => { setPage(1); }, [query, category, risk, sort]);

  const totalPages = Math.max(1, Math.ceil(results.length / PAGE_SIZE));
  const paged = results.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const filtered = query || category !== "all" || risk !== "all" || sort !== "newest";
  const reset = () => { setQuery(""); setCategory("all"); setRisk("all"); setSort("newest"); };

  const confirmDelete = async () => {
    if (!pendingDelete || deleting) return;
    setDeleting(true);
    try {
      await deleteHistoryRequest(pendingDelete.id);
      setItems((prev) => prev.filter((item) => item.id !== pendingDelete.id));
      notify({ type: "success", title: "Analysis deleted", message: "Removed from your analysis history." });
      setPendingDelete(null);
    } catch (err) {
      notify({ type: "error", title: "Delete failed", message: err.response?.data?.detail || "Could not delete analysis." });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold tracking-wider text-primary uppercase">{t("history_eyebrow")}</p>
        <h2 className="mt-1 text-2xl font-bold text-ink sm:text-3xl">{t("history_title")}</h2>
        <p className="mt-1 text-dim">{t("history_subtitle")}</p>
      </div>

      <div className="arctic-card grid gap-3 rounded-2xl border border-edge bg-surface p-4 md:grid-cols-[1fr_10rem_10rem_11rem_auto]">
        <FormInput id="search" type="search" icon="search" placeholder="Search by title or category" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search analyses" />
        <select aria-label="Filter by category" value={category} onChange={(e) => setCategory(e.target.value)} className={selectCls}>
          <option value="all">All categories</option>
          {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.plural}</option>)}
        </select>
        <select aria-label="Filter by risk level" value={risk} onChange={(e) => setRisk(e.target.value)} className={selectCls}>
          <option value="all">All risk levels</option>
          {RISK_LEVELS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
        </select>
        <select aria-label="Sort analyses" value={sort} onChange={(e) => setSort(e.target.value)} className={selectCls}>
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="score_desc">Highest risk</option>
          <option value="score_asc">Lowest risk</option>
        </select>
        <Button variant="ghost" onClick={reset} disabled={!filtered}>{t("btn_reset")}</Button>
      </div>

      {viewState === "ready" && (
        <p className="text-sm text-dim" aria-live="polite">Showing {results.length} of {items.length} analyses</p>
      )}

      {viewState === "loading" ? (
        <LoadingState label="Loading analysis history…" />
      ) : viewState === "error" ? (
        <ErrorState title="Could not load history" message={errorMsg} onRetry={loadHistory} />
      ) : results.length ? (
        <div className="space-y-4">
          <div className="arctic-card hidden overflow-hidden rounded-2xl border border-edge bg-surface md:block">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-edge bg-base/60 text-xs font-semibold tracking-wider text-dim uppercase">
                  <tr>
                    <th className="px-5 py-3.5">Opportunity</th>
                    <th className="px-4 py-3.5">Category</th>
                    <th className="px-4 py-3.5">Analysed</th>
                    <th className="px-4 py-3.5">Risk level</th>
                    <th className="px-4 py-3.5">Score</th>
                    <th className="px-5 py-3.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-edge">
                  {paged.map((a) => (
                    <tr key={a.id} className="transition-colors hover:bg-base/50">
                      <td className="px-5 py-4 font-semibold text-ink">{a.title}</td>
                      <td className="px-4 py-4">
                        <span className="inline-flex items-center gap-1.5 rounded-md bg-raised px-2 py-0.5 text-xs font-semibold text-primary">
                          <Icon name={categoryIcon(a.category)} className="h-3.5 w-3.5" />{categoryLabel(a.category)}
                        </span>
                      </td>
                      <td className="px-4 py-4 text-dim tabular-nums">{formatDate(a.date)}</td>
                      <td className="px-4 py-4"><RiskBadge level={a.riskLevel} /></td>
                      <td className="px-4 py-4 font-semibold text-ink tabular-nums">{a.score}/100</td>
                      <td className="px-5 py-4 text-right">
                        <div className="inline-flex items-center gap-2">
                          <Button to={`/results?id=${a.id}`} variant="secondary" size="sm">{t("btn_view_report")}</Button>
                          <Button variant="ghost" size="sm" icon="trash" onClick={() => setPendingDelete(a)} aria-label={`Delete ${a.title}`} />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="px-5 pb-4">
              <Pagination page={page} totalPages={totalPages} totalItems={results.length} pageSize={PAGE_SIZE} onPageChange={setPage} />
            </div>
          </div>

          <div className="space-y-3 md:hidden">
            {paged.map((a) => (
              <OpportunityCard key={a.id} item={a} actions={
                <div className="flex gap-2">
                  <Button to={`/results?id=${a.id}`} variant="secondary" size="sm">{t("btn_view_report")}</Button>
                  <Button variant="ghost" size="sm" icon="trash" onClick={() => setPendingDelete(a)} aria-label={`Delete ${a.title}`} />
                </div>
              } />
            ))}
            <Pagination page={page} totalPages={totalPages} totalItems={results.length} pageSize={PAGE_SIZE} onPageChange={setPage} />
          </div>
        </div>
      ) : items.length ? (
        <EmptyState title="No analyses match your filters" message="Try a different search term, or reset the filters to see everything."
          action={<Button variant="secondary" onClick={reset}>Reset filters</Button>} />
      ) : (
        <EmptyState icon="history" title="No analyses recorded yet" message="Submit an opportunity on the Analyze page to start building your private safety history."
          action={<Button to="/analyze" icon="scan">Analyze an opportunity</Button>} />
      )}

      <ConfirmationDialog
        open={Boolean(pendingDelete)}
        title="Delete analysis?"
        message={pendingDelete ? `Delete “${pendingDelete.title}” from your history? Any saved report linked to it will also be removed.` : ""}
        confirmLabel={deleting ? "Deleting…" : "Delete"}
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  );
}
