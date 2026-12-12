import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import Icon from "../components/ui/Icon.jsx";
import { CATEGORIES } from "../utils/constants.js";
import { isValidUrl } from "../utils/validation.js";

const PLATFORM_STATS = [
  { value: "15,528", label: "Cleaned EMSCAD records", detail: "Verified job & internship dataset scope" },
  { value: "4 Modes", label: "Input formats supported", detail: "Text, URL, screenshot & PDF" },
  { value: "0–100", label: "Explainable risk score", detail: "Highlighted evidence & checks" },
  { value: "EN & TA", label: "Bilingual support", detail: "English & Tamil interface + voice" },
];

const QUICK_METHODS = [
  { method: "text", icon: "text", label: "Paste Offer Text", desc: "Check WhatsApp, Telegram, or email messages" },
  { method: "image", icon: "image", label: "Upload Screenshot", desc: "Submit PNG, JPG, or WebP offer screenshots" },
  { method: "pdf", icon: "file", label: "Upload PDF", desc: "Review offer letters and brochures" },
  { method: "url", icon: "link", label: "Check Application URL", desc: "Inspect job links and Google Forms" },
];

const FEATURES = [
  { icon: "spark", title: "Fraud pattern detection", text: "Checks job and internship offers for upfront fee asks, urgency cues, and unverified claims." },
  { icon: "chart", title: "ML classification scope", text: "Built around a trained classifier on real and fraudulent postings rather than static rules alone." },
  { icon: "shield", title: "Clear risk scoring", text: "A 0–100 risk score paired with Low, Moderate, or High risk classification." },
  { icon: "search", title: "Suspicious text highlighting", text: "Highlights the exact lines that raised concern with plain-English explanations." },
  { icon: "building", title: "Verification checks", text: "Structured checks for recruiter email domains, company websites, and payment requests." },
  { icon: "image", title: "Screenshot & PDF support", text: "Upload offer letters or chat screenshots for text review and OCR extraction." },
  { icon: "volume", title: "English & Tamil voice", text: "Browser-supported speech input and read-aloud summaries in your preferred language." },
  { icon: "history", title: "Private account history", text: "Keep your checked opportunities and saved reports scoped strictly to your student account." },
];

const STEPS = [
  { title: "Submit the opportunity", text: "Paste the offer text, enter a link, or upload a screenshot or PDF." },
  { title: "Automated analysis", text: "ScamShield reviews language patterns, domain signals, and payment red flags." },
  { title: "Inspect the evidence", text: "See highlighted warning phrases, verification checks, and a clear risk rating." },
  { title: "Decide safely", text: "Follow practical next steps before sharing personal details or paying any fee." },
];

const REASONS = [
  { title: "Built for college students", text: "Focused on offers circulating on WhatsApp, Telegram, campus groups, and email." },
  { title: "Transparent explanations", text: "Shows why an offer looks risky so you learn to recognize scam tactics yourself." },
  { title: "Accessible in English & Tamil", text: "Switch interface language and voice guidance between English and Tamil anytime." },
  { title: "Private by default", text: "Your checks and saved reports remain private to your authenticated account." },
];

export default function Landing() {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [inputError, setInputError] = useState("");

  const handleQuickCheck = (e) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setInputError("Paste an opportunity URL or message snippet first, or choose an upload option below.");
      return;
    }
    const method = isValidUrl(trimmed) ? "url" : "text";
    navigate(`/analyze?method=${method}&q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <>
      {/* 2. Hero Section + 3. Main Opportunity Analysis Search/Input Area */}
      <section className="grid-backdrop border-b border-edge bg-gradient-to-b from-surface via-base to-base">
        <div className="mx-auto max-w-5xl px-5 py-16 text-center sm:py-20 lg:py-24">
          <div className="inline-flex items-center gap-2 rounded-full border border-edge bg-surface px-3.5 py-1.5 text-xs font-semibold text-primary shadow-2xs">
            <Icon name="shieldCheck" className="h-4 w-4 text-primary" />
            Student Opportunity Verification Platform
          </div>

          <h1 className="mx-auto mt-5 max-w-3xl text-3xl leading-[1.12] font-extrabold text-ink sm:text-5xl">
            Verify Job & Internship Offers{" "}
            <span className="text-primary">Before You Apply</span>
          </h1>

          <p className="mx-auto mt-4 max-w-2xl text-base text-dim sm:text-lg">
            Paste an offer link or message to check for scam patterns, upfront fee requests, and unverified recruiter details — built to help students stay safe.
          </p>

          {/* Main Opportunity Analysis Input Bar */}
          <form onSubmit={handleQuickCheck} noValidate className="mx-auto mt-8 max-w-3xl">
            <div className="arctic-card-lg flex flex-col gap-2 rounded-2xl border border-edge-strong bg-surface p-2 sm:flex-row sm:items-center">
              <div className="relative flex flex-1 items-center">
                <Icon name="search" className="pointer-events-none absolute left-3.5 h-5 w-5 text-dim" />
                <label htmlFor="hero-opportunity-input" className="sr-only">Paste opportunity URL or message</label>
                <input
                  id="hero-opportunity-input"
                  type="text"
                  value={query}
                  onChange={(e) => { setQuery(e.target.value); setInputError(""); }}
                  placeholder="Paste an application link (https://...) or job offer text..."
                  className="h-12 w-full rounded-xl bg-transparent pr-3 pl-11 text-sm text-ink placeholder:text-dim/75 focus:outline-none sm:text-base"
                />
              </div>
              <Button type="submit" size="lg" icon="scan" className="sm:shrink-0">
                Check Opportunity
              </Button>
            </div>
            {inputError && (
              <p role="alert" className="mt-2.5 text-sm font-medium text-high">{inputError}</p>
            )}
          </form>

          {/* 4. Upload Screenshot / PDF and Paste Opportunity Options */}
          <div className="mx-auto mt-8 grid max-w-4xl gap-3 text-left sm:grid-cols-2 lg:grid-cols-4">
            {QUICK_METHODS.map((item) => (
              <Link key={item.method} to={`/analyze?method=${item.method}`}
                className="arctic-card group flex items-start gap-3 rounded-xl border border-edge bg-surface p-3.5 transition-all hover:-translate-y-0.5 hover:border-edge-strong">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-raised text-primary transition-colors group-hover:bg-primary group-hover:text-surface">
                  <Icon name={item.icon} className="h-[18px] w-[18px]" />
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-bold text-ink">{item.label}</p>
                  <p className="mt-0.5 text-xs text-dim">{item.desc}</p>
                </div>
              </Link>
            ))}
          </div>

          <div className="mt-7 flex flex-wrap items-center justify-center gap-2 text-xs text-dim">
            <span className="font-semibold text-ink">Supported:</span>
            {CATEGORIES.map((c) => (
              <span key={c.value} className="inline-flex items-center gap-1.5 rounded-full border border-edge bg-surface px-3 py-1 font-medium text-dim">
                <Icon name={c.icon} className="h-3.5 w-3.5 text-primary" />{c.plural}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* 5. Trust and Platform Statistics */}
      <section className="border-b border-edge bg-surface">
        <div className="mx-auto grid max-w-7xl gap-6 px-5 py-10 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
          {PLATFORM_STATS.map((s) => (
            <div key={s.label} className="rounded-xl border border-edge bg-base/50 p-5">
              <p className="font-display text-2xl font-extrabold text-primary sm:text-3xl">{s.value}</p>
              <p className="mt-1 text-sm font-bold text-ink">{s.label}</p>
              <p className="mt-0.5 text-xs text-dim">{s.detail}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 6. Key Features Section */}
      <section id="features" className="scroll-mt-20 mx-auto max-w-7xl px-5 py-16 sm:px-6 lg:py-20">
        <div className="max-w-2xl">
          <p className="text-xs font-bold tracking-wider text-primary uppercase">Platform Features</p>
          <h2 className="mt-2 text-3xl font-bold text-ink sm:text-4xl">Everything you need to evaluate an offer</h2>
          <p className="mt-3 text-dim">Structured verification tools designed to surface red flags clearly and privately.</p>
        </div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((f) => (
            <div key={f.title} className="arctic-card group rounded-2xl border border-edge bg-surface p-6 transition-all hover:-translate-y-0.5 hover:border-edge-strong">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-raised text-primary ring-1 ring-edge transition-colors group-hover:bg-primary group-hover:text-surface">
                <Icon name={f.icon} className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-body text-base font-bold text-ink">{f.title}</h3>
              <p className="mt-2 text-sm text-dim">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 7. How ScamShield AI Works */}
      <section id="how-it-works" className="scroll-mt-20 border-y border-edge bg-surface">
        <div className="mx-auto max-w-7xl px-5 py-16 sm:px-6 lg:py-20">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-wider text-primary uppercase">How It Works</p>
            <h2 className="mt-2 text-3xl font-bold text-ink sm:text-4xl">From offer check to clear guidance in four steps</h2>
          </div>
          <ol className="mt-10 grid gap-6 md:grid-cols-4">
            {STEPS.map((s, i) => (
              <li key={s.title} className="rounded-2xl border border-edge bg-base/45 p-6">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary font-display text-sm font-bold text-surface">
                  {i + 1}
                </span>
                <h3 className="mt-5 font-body text-lg font-bold text-ink">{s.title}</h3>
                <p className="mt-2 text-sm text-dim">{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* 8. Why Students Should Use ScamShield */}
      <section id="about" className="scroll-mt-20 mx-auto grid max-w-7xl gap-12 px-5 py-16 sm:px-6 lg:grid-cols-[1fr_1.3fr] lg:py-20">
        <div>
          <p className="text-xs font-bold tracking-wider text-primary uppercase">Why ScamShield AI</p>
          <h2 className="mt-2 text-3xl font-bold text-ink sm:text-4xl">A practical second opinion for every student</h2>
          <p className="mt-4 text-dim">
            Fake recruiters and paid “internships” asking for registration deposits target students every placement season.
            ScamShield AI gives you a structured place to review suspicious offers before sharing personal data or sending money.
          </p>
        </div>
        <dl className="grid gap-5 sm:grid-cols-2">
          {REASONS.map((r) => (
            <div key={r.title} className="arctic-card rounded-2xl border border-edge bg-surface p-5">
              <dt className="flex items-center gap-2 font-bold text-ink">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-low/12 text-low">
                  <Icon name="check" className="h-4 w-4" />
                </span>
                {r.title}
              </dt>
              <dd className="mt-2 text-sm text-dim">{r.text}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* 9. Call-to-Action Section */}
      <section className="mx-auto max-w-7xl px-5 pb-16 sm:px-6 lg:pb-20">
        <div className="arctic-card-lg flex flex-col items-start justify-between gap-6 rounded-2xl border border-edge-strong bg-gradient-to-r from-surface via-raised to-surface p-8 sm:p-10 md:flex-row md:items-center">
          <div>
            <h2 className="text-2xl font-bold text-ink sm:text-3xl">Ready to verify an opportunity?</h2>
            <p className="mt-2 text-dim">Check a job or internship offer in under a minute, or create a free student account.</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Button to="/analyze" size="lg" icon="scan">Analyze an Opportunity</Button>
            <Button to="/register" size="lg" variant="secondary">Get Started</Button>
          </div>
        </div>
      </section>
    </>
  );
}
