import { useEffect, useMemo, useState } from "react";
import { useLocation, useSearchParams } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import ErrorState from "../components/ui/ErrorState.jsx";
import Icon from "../components/ui/Icon.jsx";
import LoadingState from "../components/ui/LoadingState.jsx";
import RiskBadge from "../components/ui/RiskBadge.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { useReadAloud } from "../hooks/useVoiceAssistant.js";
import { getAnalysisDetailRequest, getHistoryRequest, saveReportRequest } from "../services/analysisService.js";
import { cn } from "../utils/cn.js";
import { LANGUAGES, categoryIcon, categoryLabel, formatDate } from "../utils/constants.js";

const RISK_COLOR = { critical: "#B85C50", high: "#B85C50", medium: "#C28B42", low: "#527A60" };
const VERIFY = {
  pass: { label: "Passed", cls: "text-low bg-low/12 border border-low/30", icon: "check" },
  warn: { label: "Caution", cls: "text-medium bg-medium/12 border border-medium/30", icon: "alert" },
  fail: { label: "Flagged", cls: "text-high bg-high/10 border border-high/30", icon: "x" },
};
const ENTITY_VERIFY = {
  verified: { label: "Verified", cls: "text-low bg-low/12 border border-low/30", icon: "check" },
  unverified: { label: "Unverified", cls: "text-medium bg-medium/12 border border-medium/30", icon: "clock" },
  suspicious: { label: "Suspicious", cls: "text-high bg-high/10 border border-high/30", icon: "alert" },
  unavailable: { label: "Unavailable", cls: "text-dim bg-raised border border-edge", icon: "info" },
};

function ScoreRing({ score, level }) {
  const c = 2 * Math.PI * 52;
  const color = RISK_COLOR[level] ?? RISK_COLOR.medium;
  return (
    <div className="relative h-36 w-36 shrink-0">
      <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90" aria-hidden="true">
        <circle cx="60" cy="60" r="52" fill="none" stroke="#EDE5D8" strokeWidth="10" />
        <circle cx="60" cy="60" r="52" fill="none" stroke={color} strokeWidth="10" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - score / 100)} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-4xl font-extrabold text-ink tabular-nums">{score}</span>
        <span className="text-xs font-medium text-dim">out of 100</span>
      </div>
    </div>
  );
}

function highlightSegments(text, segments = []) {
  if (!text) return [{ text: "No text content was recorded for this analysis.", flag: null }];
  if (!segments?.length) return [{ text, flag: null }];
  const escaped = segments
    .map((s) => s.text?.trim())
    .filter(Boolean)
    .sort((a, b) => b.length - a.length)
    .map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!escaped.length) return [{ text, flag: null }];

  const regex = new RegExp(`(${escaped.join("|")})`, "gi");
  const sevMap = new Map(segments.map((s) => [s.text.trim().toLowerCase(), s.severity]));
  return text.split(regex).filter(Boolean).map((part) => {
    const sev = sevMap.get(part.toLowerCase());
    return { text: part, flag: sev ? (sev === "medium" || sev === "low" ? "medium" : "high") : null };
  });
}

function buildTextReport(report) {
  const lines = [
    "SCAMSHIELD AI - SECURITY ANALYSIS REPORT",
    "========================================",
    `Title: ${report.title}`,
    `Category: ${categoryLabel(report.opportunity_type)}`,
    `Analysed on: ${formatDate(report.analyzed_at)}`,
    `Source: ${report.source_channel}`,
    `Prediction: ${report.prediction}`,
    `Risk Score: ${report.risk_score}/100 (${report.risk_level.toUpperCase()} RISK)`,
    `Model: ${report.model_version} (${Math.round((report.confidence ?? 0) * 100)}% confidence)`,
    "",
    "SUMMARY EXPLANATION:",
    report.explanation,
    "",
    "SUSPICIOUS INDICATORS:",
    ...(report.suspicious_indicators?.length
      ? report.suspicious_indicators.map((i) => `- [${i.severity.toUpperCase()}] ${i.label}: ${i.reason}`)
      : ["- None detected"]),
    "",
    "VERIFICATION CHECKS:",
    ...(report.verification_checks?.map((v) => `- ${v.name}: ${v.status.toUpperCase()} (${v.detail})`) ?? []),
    "",
    "RECOMMENDED NEXT STEPS:",
    ...(report.next_steps?.map((s, i) => `${i + 1}. ${s}`) ?? []),
  ];
  return lines.join("\n");
}

export default function Results() {
  const notify = useToast();
  const { language, setLanguage, t } = usePreferences();
  const speech = useReadAloud();
  const location = useLocation();
  const [params] = useSearchParams();
  const requestedId = params.get("id");

  const [report, setReport] = useState(() => location.state?.report ?? null);
  const [loading, setLoading] = useState(!location.state?.report);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadReport = async () => {
    setLoading(true);
    setError("");
    try {
      if (requestedId) {
        const data = await getAnalysisDetailRequest(requestedId);
        setReport(data);
      } else {
        const hist = await getHistoryRequest({ limit: 1 });
        if (hist.items?.length) {
          const detail = await getAnalysisDetailRequest(hist.items[0].id);
          setReport(detail);
        } else {
          setReport(null);
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load analysis report from the server.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (location.state?.report && (!requestedId || location.state.report.id === requestedId)) {
      setReport(location.state.report);
      setLoading(false);
      return;
    }
    loadReport();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestedId]);

  const segments = useMemo(
    () => highlightSegments(report?.analyzed_text, report?.highlighted_segments),
    [report?.analyzed_text, report?.highlighted_segments]
  );

  const handleSave = async () => {
    if (!report || report.is_saved || saving) return;
    setSaving(true);
    try {
      const saved = await saveReportRequest({ analysisId: report.id, title: report.title });
      setReport((prev) => ({ ...prev, is_saved: true, saved_report_id: saved.id }));
      notify({ type: "success", title: "Report saved", message: "Added to your Saved Reports in MongoDB." });
    } catch (err) {
      notify({ type: "error", title: "Could not save report", message: err.response?.data?.detail || "Please try again." });
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = () => {
    if (!report) return;
    const content = buildTextReport(report);
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `scamshield-report-${report.id}.txt`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    notify({ type: "info", title: "Report downloaded", message: "Downloaded as a .txt summary file." });
  };

  const handleListen = () => {
    if (!report) return;
    const text = language === "ta"
      ? `ScamShield AI ஆய்வு அறிக்கை. ${report.title}. கணிப்பு: ${report.prediction === "Potentially Fraudulent" ? "மோசடி வாய்ப்பு" : "நம்பகமானது"}. ஆபத்து மதிப்பெண் 100க்கு ${report.risk_score}. ${report.explanation}`
      : `ScamShield AI Security Report for ${report.title}. Classification: ${report.prediction}. Risk score is ${report.risk_score} out of 100, ${report.risk_level} risk. ${report.explanation}`;
    speech.speak(text, language);
  };

  if (loading) return <LoadingState label="Loading security report…" className="py-16" />;
  if (error) return <ErrorState title="Could not load report" message={error} onRetry={loadReport} />;
  if (!report) {
    return (
      <EmptyState
        icon="scan"
        title="No analysis report yet"
        message="Submit a job, internship, or hackathon posting to generate an ML-powered risk report."
        action={<Button to="/analyze" icon="scan">Analyze an opportunity</Button>}
      />
    );
  }

  const confidencePct = Math.round((report.confidence ?? 0) * 100);

  return (
    <div className="space-y-6">
      {/* Primary AI risk score & summary */}
      <section className="arctic-card-lg rounded-2xl border border-edge bg-surface p-5 sm:p-7">
        <div className="flex flex-col gap-6 md:flex-row md:items-center">
          <ScoreRing score={report.risk_score} level={report.risk_level} />
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2 text-sm text-dim">
              <span className="inline-flex items-center gap-1.5 rounded-md bg-raised px-2.5 py-0.5 font-semibold text-primary">
                <Icon name={categoryIcon(report.opportunity_type)} className="h-4 w-4" />{categoryLabel(report.opportunity_type)}
              </span>
              <span>Analysed {formatDate(report.analyzed_at)}</span>
              <span>/ {report.source_channel}</span>
            </div>
            <h2 className="mt-2.5 text-2xl font-bold text-ink sm:text-3xl">{report.title}</h2>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <RiskBadge level={report.risk_level} size="lg" />
              <span className="text-sm font-semibold text-dim">Risk score {report.risk_score}/100</span>
            </div>
            <p className="mt-3 text-sm text-dim">{report.explanation}</p>
          </div>
          <div className="rounded-xl border border-edge bg-raised/75 p-4 md:w-64">
            <p className="text-xs font-semibold tracking-wide text-primary uppercase">ML model prediction</p>
            <p className="mt-1 text-lg font-bold text-ink">{report.prediction}</p>
            <p className="mt-3 text-xs font-medium text-dim">Model confidence</p>
            <div className="mt-1.5 flex items-center gap-2">
              <div className="h-2 flex-1 rounded-full bg-surface ring-1 ring-edge">
                <div className="h-2 rounded-full bg-gradient-to-r from-primary to-info" style={{ width: `${confidencePct}%` }} />
              </div>
              <span className="text-sm font-bold text-ink tabular-nums">{confidencePct}%</span>
            </div>
            <p className="mt-2 text-[0.72rem] leading-snug text-dim">
              Engine: {report.model_version} (ML prob {Math.round((report.ml_fraud_probability ?? 0) * 100)}%, signals {report.rule_risk_score}/100).
            </p>
          </div>
        </div>

        {/* Report Actions & SpeechSynthesis Read-Aloud */}
        <div className="no-print mt-6 flex flex-col gap-4 border-t border-edge pt-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2.5">
            <Button icon={report.is_saved ? "check" : "bookmark"} onClick={handleSave} disabled={report.is_saved || saving}>
              {report.is_saved ? "Saved to reports" : saving ? "Saving…" : t("btn_save_report")}
            </Button>
            <Button variant="secondary" icon="download" onClick={handleDownload}>
              {t("btn_download_txt")}
            </Button>
            <Button variant="secondary" icon="file" onClick={() => window.print()}>
              {t("btn_print_pdf")}
            </Button>
          </div>

          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-edge bg-base/70 px-3 py-2">
            <label htmlFor="results-voice-lang" className="sr-only">Voice language</label>
            <select id="results-voice-lang" value={language} onChange={(e) => { speech.stop(); setLanguage(e.target.value); }}
              className="h-9 rounded-lg border border-edge bg-input px-2.5 text-xs font-semibold text-ink focus:border-primary focus:outline-none">
              {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>

            {!speech.supported ? (
              <span className="text-xs text-dim">Read aloud unsupported in this browser</span>
            ) : speech.status === "idle" ? (
              <Button variant="secondary" size="sm" icon="volume" onClick={handleListen}>{t("btn_listen")}</Button>
            ) : (
              <>
                {speech.status === "speaking" ? (
                  <Button variant="secondary" size="sm" onClick={speech.pause}>{t("btn_pause")}</Button>
                ) : (
                  <Button variant="primary" size="sm" onClick={speech.resume}>{t("btn_resume")}</Button>
                )}
                <Button variant="ghost" size="sm" onClick={speech.stop}>{t("btn_stop")}</Button>
              </>
            )}
          </div>
        </div>

        {speech.error && <p role="alert" className="mt-3 text-xs text-high">{speech.error}</p>}
      </section>

      {/* Evidence, explanations, and verification checks */}
      <div className="grid gap-6 lg:grid-cols-[1.35fr_1fr]">
        <div className="min-w-0 space-y-6">
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="hl-title">
            <h3 id="hl-title" className="text-lg font-bold text-ink">{t("results_suspicious_title")}</h3>
            <p className="mt-1 text-sm text-dim">Highlighted phrases show the exact wording that raised concern.</p>
            <blockquote className="mt-4 rounded-xl border border-edge bg-base p-4 leading-relaxed whitespace-pre-wrap text-ink">
              {segments.map((s, i) => s.flag ? <mark key={i} className={cn("flag-mark", s.flag === "medium" && "medium")}>{s.text}</mark> : <span key={i}>{s.text}</span>)}
            </blockquote>
            <div className="mt-3 flex flex-wrap gap-4 text-xs font-medium text-dim">
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-high/45" />Strong warning sign</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-medium/45" />Possible warning sign</span>
            </div>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="exp-title">
            <h3 id="exp-title" className="text-lg font-bold text-ink">{t("results_explanation_title")}</h3>
            <p className="mt-1 text-sm text-dim">Evidence collected from ML & verification checks:</p>
            {report.evidence?.length ? (
              <ol className="mt-4 space-y-3">
                {report.evidence.map((ev, idx) => (
                  <li key={`${ev}-${idx}`} className="flex gap-3 rounded-xl border border-edge bg-base/50 p-3.5 text-sm text-ink">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-raised text-xs font-bold text-primary">{idx + 1}</span>
                    <span>{ev}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-4 rounded-xl border border-edge bg-base/50 p-3.5 text-sm text-dim">
                No suspicious phrases or payment red flags were triggered in this text.
              </p>
            )}
          </section>
        </div>

        <div className="space-y-6">
          {report.positive_indicators?.length > 0 && (
            <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="pos-title">
              <h3 id="pos-title" className="text-lg font-bold text-ink">Positive Trust Indicators</h3>
              <ul className="mt-3 space-y-2.5">
                {report.positive_indicators.map((pos) => (
                  <li key={pos} className="flex gap-2.5 rounded-xl border border-low/25 bg-low/8 p-3 text-sm text-ink">
                    <Icon name="check" className="mt-0.5 h-4 w-4 shrink-0 text-low" />
                    <span>{pos}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="ind-title">
            <h3 id="ind-title" className="text-lg font-bold text-ink">{t("results_warnings_title")}</h3>
            {report.suspicious_indicators?.length ? (
              <ul className="mt-4 space-y-3.5">
                {report.suspicious_indicators.map((ind) => (
                  <li key={ind.id} className="flex gap-3 rounded-xl border border-edge bg-base/40 p-3">
                    <Icon name="alert" className={cn("mt-0.5 h-5 w-5 shrink-0", (ind.severity === "high" || ind.severity === "critical") ? "text-high" : "text-medium")} />
                    <div>
                      <p className="font-semibold text-ink">{ind.label}</p>
                      <p className="text-sm text-dim">{ind.reason}</p>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 text-sm text-dim">No specific scam indicators matched this submission.</p>
            )}
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="ver-title">
            <h3 id="ver-title" className="text-lg font-bold text-ink">{t("results_verification_title")}</h3>
            {report.verification_summary && (
              <div className="mt-4 grid gap-2.5 sm:grid-cols-2">
                {[
                  ["Company", report.verification_summary.company],
                  ["Recruiter", report.verification_summary.recruiter],
                  ["Email domain", report.verification_summary.email],
                  ["Application URL", report.verification_summary.url],
                ].map(([label, item]) => {
                  const st = ENTITY_VERIFY[item?.status] ?? ENTITY_VERIFY.unavailable;
                  return (
                    <div key={label} className="rounded-xl border border-edge bg-base/50 p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-dim uppercase">{label}</span>
                        <span className={cn("inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold", st.cls)}>
                          <Icon name={st.icon} className="h-3 w-3" />{st.label}
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs text-ink">{item?.detail}</p>
                    </div>
                  );
                })}
              </div>
            )}
            <ul className="mt-4 divide-y divide-edge">
              {report.verification_checks?.map((v) => {
                const s = VERIFY[v.status] ?? VERIFY.warn;
                return (
                  <li key={v.name} className="flex items-start justify-between gap-3 py-3 first:pt-0 last:pb-0">
                    <div>
                      <p className="font-semibold text-ink">{v.name}</p>
                      <p className="text-sm text-dim">{v.detail}</p>
                    </div>
                    <span className={cn("inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold", s.cls)}>
                      <Icon name={s.icon} className="h-3.5 w-3.5" />{s.label}
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>

          {report.top_ml_features?.length > 0 && (
            <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="ml-feat-title">
              <h3 id="ml-feat-title" className="text-lg font-bold text-ink">Top ML Classifier Signals</h3>
              <p className="mt-1 text-sm text-dim">Words and metadata features that influenced the Linear SVM score.</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {report.top_ml_features.map((f) => (
                  <span key={f.feature} className={cn(
                    "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold",
                    f.direction === "fraud" ? "border-high/30 bg-high/10 text-high" : "border-low/30 bg-low/12 text-low"
                  )}>
                    <span>{f.feature}</span>
                    <span className="tabular-nums opacity-80">{f.contribution > 0 ? `+${f.contribution.toFixed(2)}` : f.contribution.toFixed(2)}</span>
                  </span>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>

      {/* Recommended next steps */}
      <section className="arctic-card rounded-2xl border border-edge-strong bg-gradient-to-r from-surface via-raised/70 to-surface p-5 sm:p-6">
        <h3 className="text-lg font-bold text-ink">{t("results_next_steps_title")}</h3>
        <ul className="mt-3 grid gap-3 text-dim sm:grid-cols-3">
          {(report.next_steps ?? []).map((step) => (
            <li key={step} className="flex gap-2.5 rounded-xl border border-edge bg-surface p-3.5 text-sm text-ink">
              <Icon name="shieldCheck" className="h-5 w-5 shrink-0 text-primary" />{step}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
