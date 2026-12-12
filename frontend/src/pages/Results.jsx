import { useSearchParams } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import Icon from "../components/ui/Icon.jsx";
import RiskBadge from "../components/ui/RiskBadge.jsx";
import SampleDataNotice from "../components/ui/SampleDataNotice.jsx";
import { sampleReport as r } from "../utils/sampleData.js";
import { LANGUAGES, categoryIcon, categoryLabel, formatDate } from "../utils/constants.js";
import { cn } from "../utils/cn.js";
import { notConnected, useToast } from "../context/ToastContext.jsx";
import { usePreferences } from "../context/PreferencesContext.jsx";
import { useReadAloud } from "../hooks/useVoiceAssistant.js";

const RISK_COLOR = { high: "#DC2626", medium: "#D97706", low: "#16A34A" };
const VERIFY = {
  verified: { label: "Verified", cls: "text-emerald-700 bg-emerald-50 border border-emerald-200", icon: "check" },
  unverified: { label: "Not checked yet", cls: "text-dim bg-raised border border-edge", icon: "clock" },
  not_found: { label: "Not found", cls: "text-amber-800 bg-amber-50 border border-amber-200", icon: "alert" },
  failed: { label: "Failed", cls: "text-high bg-red-50 border border-red-200", icon: "x" },
};

function ScoreRing({ score, level }) {
  const c = 2 * Math.PI * 52;
  return (
    <div className="relative h-36 w-36 shrink-0">
      <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90" aria-hidden="true">
        <circle cx="60" cy="60" r="52" fill="none" stroke="#EAF3FF" strokeWidth="10" />
        <circle cx="60" cy="60" r="52" fill="none" stroke={RISK_COLOR[level]} strokeWidth="10" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - score / 100)} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-4xl font-extrabold text-ink tabular-nums">{score}</span>
        <span className="text-xs font-medium text-dim">out of 100</span>
      </div>
    </div>
  );
}

function buildTextReport(report) {
  const lines = [
    "SCAMSHIELD AI - SECURITY REPORT (ILLUSTRATIVE SAMPLE DATA)",
    "===========================================================",
    `Title: ${report.title}`,
    `Category: ${categoryLabel(report.category)}`,
    `Analysed on: ${report.analysedOn}`,
    `Source: ${report.source}`,
    `Risk Score: ${report.riskScore}/100 (${report.riskLevel.toUpperCase()} RISK)`,
    `ML Prediction (Sample): ${report.modelLabel} (${report.modelConfidence}% confidence)`,
    "",
    "WARNING SIGNS FOUND:",
    ...report.indicators.map((i) => `- [${i.severity.toUpperCase()}] ${i.label}: ${i.detail}`),
    "",
    "EVIDENCE-BASED EXPLANATION:",
    ...report.explanation.map((p, idx) => `${idx + 1}. ${p}`),
    "",
    "VERIFICATION CHECKS:",
    ...report.verification.map((v) => `- ${v.check}: ${v.status.toUpperCase()} (${v.note})`),
    "",
    "Note: This file was exported from sample demonstration data.",
  ];
  return lines.join("\n");
}

export default function Results() {
  const notify = useToast();
  const { language, setLanguage, t } = usePreferences();
  const speech = useReadAloud();
  const [params] = useSearchParams();
  const requestedId = params.get("id");

  const handleDownload = () => {
    const content = buildTextReport(r);
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `scamshield-sample-report-${requestedId || "preview"}.txt`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    notify({ type: "info", title: "Sample report downloaded", message: "Downloaded as a .txt summary file." });
  };

  const handleListen = () => {
    const text = language === "ta"
      ? `ScamShield AI ஆய்வு அறிக்கை. ${r.title}. ஆபத்து மதிப்பெண் 100க்கு ${r.riskScore}. இது ஒரு மாதிரி அறிக்கை மட்டுமே. ${r.explanation.join(" ")}`
      : `ScamShield AI Security Report for ${r.title}. Risk score is ${r.riskScore} out of 100, classified as ${r.riskLevel} risk. Note that this is illustrative sample data. ${r.explanation.join(" ")}`;
    speech.speak(text, language);
  };

  return (
    <div className="space-y-6">
      <SampleDataNotice>
        <strong>Illustrative sample report.</strong> This page shows the AI security report layout using made-up data. It is not an actual AI result, and no model has analysed this text.
        {requestedId && " Opening a specific report from your history will work once saved reports are connected, so the same sample is shown for every item."}
      </SampleDataNotice>

      {/* Primary AI risk score & summary */}
      <section className="arctic-card-lg rounded-2xl border border-edge bg-surface p-5 sm:p-7">
        <div className="flex flex-col gap-6 md:flex-row md:items-center">
          <ScoreRing score={r.riskScore} level={r.riskLevel} />
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2 text-sm text-dim">
              <span className="inline-flex items-center gap-1.5 rounded-md bg-raised px-2.5 py-0.5 font-semibold text-primary">
                <Icon name={categoryIcon(r.category)} className="h-4 w-4" />{categoryLabel(r.category)}
              </span>
              <span>Analysed {formatDate(r.analysedOn)}</span>
              <span>/ {r.source}</span>
            </div>
            <h2 className="mt-2.5 text-2xl font-bold text-ink sm:text-3xl">{r.title}</h2>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <RiskBadge level={r.riskLevel} size="lg" />
              <span className="text-sm font-semibold text-dim">Risk score {r.riskScore}/100</span>
            </div>
            <p className="mt-3 text-sm text-dim">
              Summary: This sample offer requests an upfront registration fee, skips standard interviews, and uses a free email provider.
            </p>
          </div>
          <div className="rounded-xl border border-edge bg-raised/75 p-4 md:w-60">
            <p className="text-xs font-semibold tracking-wide text-primary uppercase">ML model prediction</p>
            <p className="mt-1 text-lg font-bold text-ink">{r.modelLabel}</p>
            <p className="mt-3 text-xs font-medium text-dim">Model confidence</p>
            <div className="mt-1.5 flex items-center gap-2">
              <div className="h-2 flex-1 rounded-full bg-surface ring-1 ring-edge">
                <div className="h-2 rounded-full bg-gradient-to-r from-primary to-cyan" style={{ width: `${r.modelConfidence}%` }} />
              </div>
              <span className="text-sm font-bold text-ink tabular-nums">{r.modelConfidence}%</span>
            </div>
            <p className="mt-2 text-[0.72rem] leading-snug text-dim">Confidence is the model’s certainty, separate from the risk score.</p>
          </div>
        </div>

        {/* Report Actions & SpeechSynthesis Read-Aloud */}
        <div className="no-print mt-6 flex flex-col gap-4 border-t border-edge pt-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2.5">
            <Button icon="bookmark" onClick={() => notify(notConnected("Saving reports", "the backend reports API"))}>
              {t("btn_save_report")}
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
              className="h-9 rounded-lg border border-edge bg-surface px-2.5 text-xs font-semibold text-ink focus:border-primary focus:outline-none">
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

        {speech.error && (
          <p role="alert" className="mt-3 text-xs text-high">{speech.error}</p>
        )}
      </section>

      {/* Evidence, explanations, and verification checks */}
      <div className="grid gap-6 lg:grid-cols-[1.35fr_1fr]">
        <div className="min-w-0 space-y-6">
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="hl-title">
            <h3 id="hl-title" className="text-lg font-bold text-ink">{t("results_suspicious_title")}</h3>
            <p className="mt-1 text-sm text-dim">Highlighted phrases show the exact wording that raised concern.</p>
            <blockquote className="mt-4 rounded-xl border border-edge bg-base p-4 leading-relaxed text-ink">
              {r.segments.map((s, i) => s.flag ? <mark key={i} className={cn("flag-mark", s.flag === "medium" && "medium")}>{s.text}</mark> : <span key={i}>{s.text}</span>)}
            </blockquote>
            <div className="mt-3 flex flex-wrap gap-4 text-xs font-medium text-dim">
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-high/45" />Strong warning sign</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-medium/45" />Possible warning sign</span>
            </div>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="exp-title">
            <h3 id="exp-title" className="text-lg font-bold text-ink">{t("results_explanation_title")}</h3>
            <p className="mt-1 text-sm text-dim">Why these signals matter for students:</p>
            <ol className="mt-4 space-y-3">
              {r.explanation.map((p, idx) => (
                <li key={p} className="flex gap-3 rounded-xl border border-edge bg-base/50 p-3.5 text-sm text-ink">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-raised text-xs font-bold text-primary">{idx + 1}</span>
                  <span>{p}</span>
                </li>
              ))}
            </ol>
          </section>
        </div>

        <div className="space-y-6">
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="ind-title">
            <h3 id="ind-title" className="text-lg font-bold text-ink">{t("results_warnings_title")}</h3>
            <ul className="mt-4 space-y-3.5">
              {r.indicators.map((ind) => (
                <li key={ind.label} className="flex gap-3 rounded-xl border border-edge bg-base/40 p-3">
                  <Icon name="alert" className={cn("mt-0.5 h-5 w-5 shrink-0", ind.severity === "high" ? "text-high" : "text-medium")} />
                  <div>
                    <p className="font-semibold text-ink">{ind.label}</p>
                    <p className="text-sm text-dim">{ind.detail}</p>
                  </div>
                </li>
              ))}
            </ul>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="ver-title">
            <h3 id="ver-title" className="text-lg font-bold text-ink">{t("results_verification_title")}</h3>
            <ul className="mt-4 divide-y divide-edge">
              {r.verification.map((v) => {
                const s = VERIFY[v.status];
                return (
                  <li key={v.check} className="flex items-start justify-between gap-3 py-3 first:pt-0 last:pb-0">
                    <div>
                      <p className="font-semibold text-ink">{v.check}</p>
                      <p className="text-sm text-dim">{v.note}</p>
                    </div>
                    <span className={cn("inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold", s.cls)}>
                      <Icon name={s.icon} className="h-3.5 w-3.5" />{s.label}
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>
        </div>
      </div>

      {/* Recommended next steps */}
      <section className="arctic-card rounded-2xl border border-edge-strong bg-gradient-to-r from-surface via-raised/70 to-surface p-5 sm:p-6">
        <h3 className="text-lg font-bold text-ink">{t("results_next_steps_title")}</h3>
        <ul className="mt-3 grid gap-3 text-dim sm:grid-cols-3">
          {[
            "Don’t pay any registration fee or share bank details or OTPs.",
            "Find the company’s official website and verify HR contact details there.",
            "Report suspicious placement messages to your college placement cell.",
          ].map((step) => (
            <li key={step} className="flex gap-2.5 rounded-xl border border-edge bg-surface p-3.5 text-sm text-ink">
              <Icon name="shieldCheck" className="h-5 w-5 shrink-0 text-primary" />{step}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
