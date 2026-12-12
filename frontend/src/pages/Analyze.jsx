import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import FormInput from "../components/ui/FormInput.jsx";
import Icon from "../components/ui/Icon.jsx";
import LoadingState from "../components/ui/LoadingState.jsx";
import UploadBox from "../components/ui/UploadBox.jsx";
import { CATEGORIES, LANGUAGES } from "../utils/constants.js";
import { isValidUrl } from "../utils/validation.js";
import { cn } from "../utils/cn.js";
import { usePreferences } from "../context/PreferencesContext.jsx";
import { useVoiceInput } from "../hooks/useVoiceAssistant.js";

const MAX_CHARS = 5000;
const MIN_CHARS = 30;

export default function Analyze() {
  const { language, setLanguage, t } = usePreferences();
  const voice = useVoiceInput(language);
  const [searchParams] = useSearchParams();

  const initialMethod = ["text", "image", "pdf", "url"].includes(searchParams.get("method")) ? searchParams.get("method") : "text";
  const initialQuery = searchParams.get("q") ?? "";

  const [category, setCategory] = useState("internship");
  const [method, setMethod] = useState(initialMethod);
  const [text, setText] = useState(initialMethod === "text" ? initialQuery : "");
  const [image, setImage] = useState(null);
  const [pdf, setPdf] = useState(null);
  const [extractedText, setExtractedText] = useState("");
  const [url, setUrl] = useState(initialMethod === "url" ? initialQuery : "");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [checking, setChecking] = useState(false);

  const METHODS = [
    { value: "text", label: t("analyze_tab_text"), icon: "text" },
    { value: "image", label: t("analyze_tab_image"), icon: "image" },
    { value: "pdf", label: t("analyze_tab_pdf"), icon: "file" },
    { value: "url", label: t("analyze_tab_url"), icon: "link" },
  ];

  const catLabel = (c) => t(`cat_${c.value}`) || c.label;

  const clearAll = () => {
    setText(""); setImage(null); setPdf(null); setExtractedText(""); setUrl("");
    setError(""); setNotice(""); setChecking(false);
    voice.clear();
  };

  const applyTranscript = () => {
    const combined = `${voice.transcript} ${voice.interim}`.trim();
    if (!combined) return;
    setText((prev) => (prev.trim() ? `${prev.trim()}\n${combined}` : combined).slice(0, MAX_CHARS));
    setMethod("text");
    setError("");
    voice.stop();
  };

  const validate = () => {
    if (method === "text") {
      if (!text.trim()) return "Paste the opportunity description first.";
      if (text.trim().length < MIN_CHARS) return `Add a bit more detail (at least ${MIN_CHARS} characters) so the check is meaningful.`;
    }
    if (method === "image" && !image) return "Choose a screenshot to upload.";
    if (method === "pdf" && !pdf) return "Choose a PDF to upload.";
    if (method === "url") {
      if (!url.trim()) return "Enter the link to the opportunity.";
      if (!isValidUrl(url)) return "Enter a full link starting with http:// or https://.";
    }
    return "";
  };

  const onAnalyse = () => {
    const err = validate();
    setError(err);
    setNotice("");
    if (err) return;
    setChecking(true);
    setTimeout(() => {
      setChecking(false);
      setNotice("Your input passed validation. The ML classification, OCR, and verification engine is not connected yet, so no AI result was generated.");
    }, 350);
  };

  const methodLabel = METHODS.find((m) => m.value === method).label;
  const activeFile = method === "image" ? image : method === "pdf" ? pdf : null;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold tracking-wider text-primary uppercase">{t("analyze_eyebrow")}</p>
        <h2 className="mt-1 text-2xl font-bold text-ink sm:text-3xl">{t("analyze_title")}</h2>
        <p className="mt-1 text-dim">{t("analyze_subtitle")}</p>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_22rem]">
        <div className="min-w-0 space-y-6">
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="cat-label">
            <h3 id="cat-label" className="font-body text-base font-bold text-ink">{t("analyze_step1")}</h3>
            <div role="radiogroup" aria-labelledby="cat-label" className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {CATEGORIES.map((c) => {
                const active = category === c.value;
                return (
                  <button key={c.value} type="button" role="radio" aria-checked={active} onClick={() => setCategory(c.value)}
                    className={cn("flex items-center justify-center gap-2.5 rounded-xl border px-4 py-3.5 font-semibold transition-all",
                      active ? "border-primary bg-raised text-primary shadow-2xs" : "border-edge bg-base/60 text-dim hover:border-edge-strong hover:text-ink")}>
                    <Icon name={c.icon} className="h-5 w-5" />{catLabel(c)}
                  </button>
                );
              })}
            </div>
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5 sm:p-6" aria-labelledby="method-label">
            <h3 id="method-label" className="font-body text-base font-bold text-ink">{t("analyze_step2")}</h3>
            <div role="tablist" aria-labelledby="method-label" className="mt-4 grid grid-cols-2 gap-2 rounded-xl bg-raised p-1.5 sm:grid-cols-4">
              {METHODS.map((m) => {
                const active = method === m.value;
                return (
                  <button key={m.value} type="button" role="tab" aria-selected={active} aria-controls="method-panel"
                    onClick={() => { setMethod(m.value); setError(""); setNotice(""); }}
                    className={cn("flex items-center justify-center gap-2 rounded-lg px-3 py-2.5 text-sm font-semibold transition-all",
                      active ? "bg-surface text-primary shadow-xs ring-1 ring-edge" : "text-dim hover:text-ink")}>
                    <Icon name={m.icon} className="h-[18px] w-[18px]" />{m.label}
                  </button>
                );
              })}
            </div>

            <div id="method-panel" role="tabpanel" aria-label={methodLabel} className="mt-5 space-y-4">
              {method === "text" && (
                <div>
                  <label htmlFor="opp-text" className="sr-only">Opportunity description</label>
                  <textarea id="opp-text" rows={9} maxLength={MAX_CHARS} value={text} onChange={(e) => { setText(e.target.value); setError(""); }}
                    placeholder="Paste the full message, job post, or email here. Include the company name, contact details, any fees, and deadlines."
                    className="w-full resize-y rounded-xl border border-edge bg-surface p-4 leading-relaxed text-ink placeholder:text-faint/75 focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none" />
                  <div className="mt-1.5 flex items-center justify-between text-xs text-dim">
                    <span>Minimum {MIN_CHARS} characters</span>
                    <span className="tabular-nums">{text.length.toLocaleString()} / {MAX_CHARS.toLocaleString()}</span>
                  </div>
                </div>
              )}

              {method === "image" && (
                <UploadBox file={image} onFileChange={(f) => { setImage(f); setError(""); if (!f) setExtractedText(""); }} icon="image"
                  title="Upload a screenshot of the offer" accept="image/png,image/jpeg,image/webp"
                  types={["image/png", "image/jpeg", "image/webp"]} maxSizeMB={5} hint="PNG, JPG, or WebP, up to 5 MB" />
              )}

              {method === "pdf" && (
                <UploadBox file={pdf} onFileChange={(f) => { setPdf(f); setError(""); if (!f) setExtractedText(""); }} icon="file"
                  title="Upload the offer letter or brochure" accept="application/pdf"
                  types={["application/pdf"]} maxSizeMB={10} hint="PDF, up to 10 MB" />
              )}

              {method === "url" && (
                <FormInput id="opp-url" label="Link to the opportunity" type="url" icon="link" value={url}
                  onChange={(e) => { setUrl(e.target.value); setError(""); }} placeholder="https://example.com/careers/intern"
                  hint="Job portal, company careers page, Google Form, or event page." />
              )}

              {/* OCR Extracted Text Review Interface (ready for backend OCR integration) */}
              {activeFile && (
                <div className="rounded-xl border border-edge bg-base/70 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <label htmlFor="ocr-review" className="text-sm font-bold text-ink">{t("analyze_ocr_title")}</label>
                    <span className="rounded-md border border-edge-strong bg-surface px-2.5 py-0.5 text-xs font-semibold text-primary">
                      {t("analyze_ocr_badge")}
                    </span>
                  </div>
                  <p className="text-xs text-dim">{t("analyze_ocr_note")}</p>
                  <textarea id="ocr-review" rows={5} value={extractedText} onChange={(e) => setExtractedText(e.target.value)}
                    placeholder="Extracted text from your screenshot or PDF will appear here once backend OCR is connected. You can also type or edit text manually now."
                    className="w-full resize-y rounded-lg border border-edge bg-surface p-3 text-sm text-ink placeholder:text-faint/75 focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none" />
                  {extractedText && (
                    <div className="flex justify-end">
                      <button type="button" onClick={() => setExtractedText("")} className="text-xs font-semibold text-dim hover:text-ink">
                        Clear extracted text
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>

            {error && (
              <p role="alert" className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-high">
                <Icon name="alert" className="h-4 w-4 shrink-0" />{error}
              </p>
            )}
            {checking && (
              <div className="mt-4 rounded-xl border border-edge bg-base p-4">
                <LoadingState label="Validating submission…" className="py-2" />
              </div>
            )}
            {notice && !checking && (
              <div role="status" className="mt-4 flex gap-3 rounded-xl border border-edge-strong bg-raised p-4 text-sm">
                <Icon name="info" className="mt-0.5 h-[18px] w-[18px] shrink-0 text-primary" />
                <p className="text-ink">{notice} <Link to="/results" className="font-semibold text-primary underline">Preview the sample report layout</Link>.</p>
              </div>
            )}

            <div className="mt-6 flex flex-col-reverse gap-3 border-t border-edge pt-5 sm:flex-row sm:justify-end">
              <Button variant="ghost" onClick={clearAll} disabled={checking}>{t("btn_clear")}</Button>
              <Button icon="scan" size="lg" onClick={onAnalyse} disabled={checking} aria-busy={checking}>
                {checking ? "Validating…" : t("btn_analyze")}
              </Button>
            </div>
          </section>
        </div>

        <aside className="space-y-6">
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5">
            <label htmlFor="lang" className="flex items-center gap-2 font-bold text-ink">
              <Icon name="globe" className="h-[18px] w-[18px] text-primary" />{t("analyze_lang_label")}
            </label>
            <select id="lang" value={language} onChange={(e) => setLanguage(e.target.value)}
              className="mt-3 h-11 w-full rounded-lg border border-edge bg-surface px-3 text-ink focus:border-primary focus:outline-none">
              {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
            <p className="mt-2 text-xs text-dim">{t("analyze_lang_hint")}</p>
          </section>

          {/* Web Speech API Voice Input Panel */}
          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5" aria-labelledby="voice-title">
            <div className="flex items-center justify-between gap-2">
              <h3 id="voice-title" className="flex items-center gap-2 font-body text-base font-bold text-ink">
                <Icon name="mic" className="h-[18px] w-[18px] text-cyan-deep" />{t("analyze_voice_title")}
              </h3>
              {voice.listening && (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-raised px-2.5 py-0.5 text-xs font-semibold text-primary">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-cyan" aria-hidden="true" />
                  Listening
                </span>
              )}
            </div>
            <p className="mt-2 text-sm text-dim">{t("analyze_voice_desc")}</p>

            {!voice.supported ? (
              <div className="mt-3 rounded-lg border border-edge bg-base p-3 text-xs text-dim">
                {t("analyze_voice_unsupported")}
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                <div className="flex gap-2">
                  {!voice.listening ? (
                    <Button variant="secondary" icon="mic" className="flex-1" onClick={voice.start}>
                      {t("analyze_voice_start")}
                    </Button>
                  ) : (
                    <Button variant="primary" icon="mic" className="flex-1" onClick={voice.stop}>
                      {t("analyze_voice_stop")}
                    </Button>
                  )}
                  {(voice.transcript || voice.interim) && (
                    <Button variant="ghost" size="md" onClick={voice.clear}>{t("btn_clear")}</Button>
                  )}
                </div>

                {voice.error && (
                  <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-high">
                    {voice.error}
                  </p>
                )}

                {(voice.transcript || voice.interim) && (
                  <div className="space-y-2 rounded-xl border border-edge bg-base p-3">
                    <p className="text-xs font-semibold text-dim">Live transcript ({language === "ta" ? "தமிழ்" : "English"})</p>
                    <p className="text-sm text-ink">
                      {voice.transcript}
                      {voice.interim && <span className="text-dim italic"> {voice.interim}</span>}
                    </p>
                    <Button size="sm" variant="secondary" className="w-full" onClick={applyTranscript}>
                      {t("analyze_voice_use")}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </section>

          <section className="arctic-card rounded-2xl border border-edge bg-surface p-5">
            <h3 className="font-body text-base font-bold text-ink">Tips for an accurate check</h3>
            <ul className="mt-3 space-y-2.5 text-sm text-dim">
              {[
                "Include the full message, not just the first line.",
                "Keep phone numbers, emails, and links in the text.",
                "Mention any fee, deposit, or “refundable” amount.",
                "Never share OTPs or bank details while checking.",
              ].map((tip) => (
                <li key={tip} className="flex gap-2">
                  <Icon name="check" className="mt-0.5 h-4 w-4 shrink-0 text-low" />{tip}
                </li>
              ))}
            </ul>
          </section>
        </aside>
      </div>
    </div>
  );
}
