import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Button from "../components/ui/Button.jsx";
import Icon from "../components/ui/Icon.jsx";
import OpportunityCard from "../components/ui/OpportunityCard.jsx";
import RiskBadge from "../components/ui/RiskBadge.jsx";
import SampleDataNotice from "../components/ui/SampleDataNotice.jsx";
import StatCard from "../components/ui/StatCard.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { CATEGORIES, categoryIcon, categoryLabel, formatDate } from "../utils/constants.js";
import { sampleAnalyses, sampleSavedReports } from "../utils/sampleData.js";

const RISK_COLORS = { high: "#DC2626", medium: "#D97706", low: "#16A34A" };
const TOOLTIP_STYLE = {
  background: "#FFFFFF",
  border: "1px solid #DCEBFA",
  borderRadius: 10,
  color: "#172B4D",
  boxShadow: "0 8px 24px -12px rgba(23,43,77,0.18)",
};

export default function Dashboard() {
  const { user } = useAuth();
  const firstName = user?.full_name?.split(" ")[0];
  const total = sampleAnalyses.length;
  const count = (lvl) => sampleAnalyses.filter((a) => a.riskLevel === lvl).length;
  const safeCount = count("low");
  const suspiciousCount = count("medium") + count("high");

  const distribution = [
    { name: "High risk", key: "high", value: count("high") },
    { name: "Medium risk", key: "medium", value: count("medium") },
    { name: "Low risk", key: "low", value: safeCount },
  ];

  const categoryData = CATEGORIES.map((c) => {
    const items = sampleAnalyses.filter((a) => a.category === c.value);
    return {
      name: c.plural,
      total: items.length,
      flagged: items.filter((a) => a.riskLevel !== "low").length,
    };
  });

  return (
    <div className="space-y-8">
      {/* Personalized welcome */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold tracking-wider text-primary uppercase">Security Overview</p>
          <h2 className="mt-1 text-2xl font-bold text-ink sm:text-3xl">Welcome, {firstName ?? "student"}</h2>
          <p className="mt-1 text-dim">Monitor your checked opportunities, risk breakdown, and saved safety reports.</p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Button to="/history" variant="secondary" icon="history">View history</Button>
          <Button to="/analyze" icon="scan">Analyze an opportunity</Button>
        </div>
      </div>

      <SampleDataNotice>
        <strong>Demonstration data.</strong> These metrics, charts, and records are sample data for previewing the dashboard. Your real checks will appear here once accounts and analysis are connected.
      </SampleDataNotice>

      {/* Overview stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total analyses" value={total} icon="scan" accent="cyan" note="Sample checks recorded" />
        <StatCard label="Safe opportunities" value={safeCount} icon="shieldCheck" accent="low" note="Low-risk offers" />
        <StatCard label="Suspicious opportunities" value={suspiciousCount} icon="alert" accent="high" note="Moderate & high risk" />
        <StatCard label="Saved reports" value={sampleSavedReports.length} icon="bookmark" accent="violet" note="Bookmarked for review" />
      </div>

      {/* Charts row */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="arctic-card min-w-0 rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="cat-chart-title">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h3 id="cat-chart-title" className="text-lg font-bold text-ink">Checks by category</h3>
              <p className="text-sm text-dim">Total vs. flagged offers (sample data)</p>
            </div>
            <span className="rounded-lg bg-raised px-2.5 py-1 text-xs font-semibold text-primary">Activity</span>
          </div>
          <div className="mt-4 h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryData} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#DCEBFA" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: "#64748B", fontSize: 12 }} axisLine={{ stroke: "#DCEBFA" }} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: "#64748B", fontSize: 12 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "#EAF3FF" }} />
                <Bar dataKey="total" name="Total checked" fill="#2563EB" radius={[6, 6, 0, 0]} barSize={26} />
                <Bar dataKey="flagged" name="Flagged" fill="#06B6D4" radius={[6, 6, 0, 0]} barSize={26} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex flex-wrap gap-5 text-xs font-medium text-dim">
            <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm bg-primary" />Total checked</span>
            <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm bg-cyan" />Flagged (medium/high)</span>
          </div>
        </section>

        <section className="arctic-card min-w-0 rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="dist-title">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h3 id="dist-title" className="text-lg font-bold text-ink">Risk distribution</h3>
              <p className="text-sm text-dim">Across {total} sample analyses</p>
            </div>
            <span className="rounded-lg bg-raised px-2.5 py-1 text-xs font-semibold text-primary">Classification</span>
          </div>
          <div className="grid items-center gap-4 sm:grid-cols-[1fr_auto]">
            <div className="relative h-56 min-w-0">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={distribution} dataKey="value" nameKey="name" innerRadius="62%" outerRadius="88%" paddingAngle={3} stroke="none">
                    {distribution.map((d) => <Cell key={d.key} fill={RISK_COLORS[d.key]} />)}
                  </Pie>
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={{ color: "#172B4D" }} />
                </PieChart>
              </ResponsiveContainer>
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                <span className="font-display text-3xl font-bold text-ink tabular-nums">{total}</span>
                <span className="text-xs text-dim">checked</span>
              </div>
            </div>
            <ul className="space-y-3 sm:w-44">
              {distribution.map((d) => (
                <li key={d.key} className="flex items-center justify-between gap-3 rounded-lg border border-edge bg-base/50 px-3 py-2 text-sm">
                  <span className="flex items-center gap-2 text-dim">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: RISK_COLORS[d.key] }} />
                    {d.name}
                  </span>
                  <span className="font-semibold text-ink tabular-nums">
                    {d.value} <span className="text-xs text-dim">({Math.round((d.value / total) * 100)}%)</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      {/* Recent reports table/list */}
      <section className="arctic-card min-w-0 rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="recent-title">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <h3 id="recent-title" className="text-lg font-bold text-ink">Recent analysis activity</h3>
            <p className="text-sm text-dim">Latest sample opportunity checks</p>
          </div>
          <Button to="/history" variant="ghost" size="sm" iconRight="chevronRight">View all</Button>
        </div>

        {/* Desktop table */}
        <div className="hidden overflow-x-auto md:block">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-edge text-xs font-semibold tracking-wider text-dim uppercase">
                <th className="pb-3 pr-4">Opportunity</th>
                <th className="pb-3 px-4">Category</th>
                <th className="pb-3 px-4">Date</th>
                <th className="pb-3 px-4">Risk level</th>
                <th className="pb-3 px-4">Score</th>
                <th className="pb-3 pl-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-edge">
              {sampleAnalyses.slice(0, 5).map((a) => (
                <tr key={a.id} className="transition-colors hover:bg-base/60">
                  <td className="py-3.5 pr-4 font-semibold text-ink">{a.title}</td>
                  <td className="py-3.5 px-4">
                    <span className="inline-flex items-center gap-1.5 rounded-md bg-raised px-2 py-0.5 text-xs font-semibold text-primary">
                      <Icon name={categoryIcon(a.category)} className="h-3.5 w-3.5" />{categoryLabel(a.category)}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-dim tabular-nums">{formatDate(a.date)}</td>
                  <td className="py-3.5 px-4"><RiskBadge level={a.riskLevel} /></td>
                  <td className="py-3.5 px-4 font-semibold text-ink tabular-nums">{a.score}/100</td>
                  <td className="py-3.5 pl-4 text-right">
                    <Button to={`/results?id=${a.id}`} variant="secondary" size="sm">View report</Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Mobile cards */}
        <div className="space-y-3 md:hidden">
          {sampleAnalyses.slice(0, 4).map((a) => (
            <OpportunityCard key={a.id} item={a}
              actions={<Button to={`/results?id=${a.id}`} variant="secondary" size="sm">View</Button>} />
          ))}
        </div>
      </section>

      {/* Quick actions */}
      <section className="arctic-card flex flex-col items-start gap-4 rounded-2xl border border-edge-strong bg-gradient-to-r from-surface via-raised to-surface p-6 sm:flex-row sm:items-center">
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-cyan text-white shadow-xs">
          <Icon name="shieldCheck" className="h-6 w-6" />
        </span>
        <div className="flex-1">
          <h3 className="text-lg font-bold text-ink">Received a new offer?</h3>
          <p className="text-sm text-dim">Paste the message, upload a screenshot or PDF, or enter the link to check for warning signs.</p>
        </div>
        <Button to="/analyze" icon="scan">Analyze an opportunity</Button>
      </section>
    </div>
  );
}
