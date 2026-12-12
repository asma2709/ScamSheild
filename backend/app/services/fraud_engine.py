"""Explainable fraud-signal verification engine for student opportunities.

Combines deterministic, evidence-backed checks (fee asks, urgency cues,
WhatsApp/Telegram recruitment, free recruiter email domains, suspicious URLs,
unrealistic pay, and sensitive personal-data requests) with structured
verification results for the UI.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


@dataclass(frozen=True)
class SignalRule:
    id: str
    label: str
    category: str
    severity: str  # "low" | "medium" | "high" | "critical"
    weight: int
    pattern: re.Pattern[str]
    reason: str


_RULES: tuple[SignalRule, ...] = (
    SignalRule(
        id="fee_request",
        label="Registration or upfront fee requested",
        category="payment",
        severity="critical",
        weight=40,
        pattern=re.compile(
            r"\b(registration\s+fee|application\s+fee|processing\s+fee|training\s+fee|security\s+deposit|"
            r"refundable\s+deposit|certificate\s+fee|kit\s+fee|joining\s+fee|pay\s+(?:rs\.?|inr|₹|\$)\s*\d+|"
            r"send\s+(?:rs\.?|inr|₹|\$)\s*\d+|upi\s*(?:id|payment)|gpay|phonepe|paytm)\b",
            re.IGNORECASE,
        ),
        reason="Legitimate employers and campus internships do not ask students to pay registration, training, or deposit fees.",
    ),
    SignalRule(
        id="sensitive_info",
        label="Sensitive personal or banking details requested",
        category="privacy",
        severity="critical",
        weight=38,
        pattern=re.compile(
            r"\b(aadhaar|aadhar|pan\s+card|bank\s+account\s+(?:number|details)|ifsc\s+code|"
            r"share\s+otp|send\s+otp|upi\s+pin|cvv|debit\s+card|credit\s+card|atm\s+pin)\b",
            re.IGNORECASE,
        ),
        reason="Requesting Aadhaar, PAN, bank credentials, or OTPs before formal verified onboarding is a strong identity-theft/fraud indicator.",
    ),
    SignalRule(
        id="whatsapp_telegram",
        label="Informal WhatsApp or Telegram recruitment channel",
        category="channel",
        severity="high",
        weight=24,
        pattern=re.compile(
            r"(?:https?://)?(?:wa\.me|chat\.whatsapp\.com|t\.me|telegram\.me)/[^\s]+|"
            r"\b(?:message|dm|contact|apply|join|ping|whatsapp|telegram)\b[^\n.]{0,40}\b(?:whatsapp|telegram)\b|"
            r"\b(?:whatsapp|telegram)\s+(?:us|now|on|at|group|channel|number)\b",
            re.IGNORECASE,
        ),
        reason="Scammers frequently move students off official career portals onto WhatsApp or Telegram where messages are harder to verify.",
    ),
    SignalRule(
        id="urgency_pressure",
        label="High-pressure urgency or artificial scarcity",
        category="urgency",
        severity="medium",
        weight=16,
        pattern=re.compile(
            r"\b(urgent\s+(?:hiring|opening|requirement)|apply\s+(?:immediately|within\s+\d+\s*(?:hours?|hrs?|minutes?))|"
            r"limited\s+(?:slots|seats|spots)|only\s+\d+\s+(?:slots|seats|spots)\s+left|"
            r"last\s+date\s+today|today\s+only|act\s+fast|hurry\s+up|offer\s+expires\s+today)\b",
            re.IGNORECASE,
        ),
        reason="Artificial deadlines pressure students into paying or sharing personal data before verifying the company.",
    ),
    SignalRule(
        id="free_email",
        label="Free webmail address used for recruitment",
        category="contact",
        severity="medium",
        weight=18,
        pattern=re.compile(
            r"\b[A-Za-z0-9._%+-]+@(?:gmail\.com|yahoo\.com|yahoo\.in|outlook\.com|hotmail\.com|rediffmail\.com|proton\.me|protonmail\.com)\b",
            re.IGNORECASE,
        ),
        reason="Established organizations normally use an official corporate or university domain rather than a free personal webmail address.",
    ),
    SignalRule(
        id="unrealistic_pay",
        label="Unusually high pay for minimal effort",
        category="compensation",
        severity="high",
        weight=25,
        pattern=re.compile(
            r"\b(earn\s+(?:rs\.?|inr|₹|\$)\s*\d[\d,]*\s*(?:per\s+day|daily|per\s+week|weekly)|"
            r"(?:rs\.?|inr|₹)\s*(?:3[0-9]|4[0-9]|[5-9]\d),?000\s*(?:/|\s*per\s*)(?:week|day)|"
            r"work\s+(?:1|2)\s+hours?\s+(?:daily|a\s+day)|guaranteed\s+(?:income|stipend|placement)|"
            r"100%\s+(?:job|placement)\s+guarantee|no\s+interview\s+required|direct\s+joining\s+without\s+interview)\b",
            re.IGNORECASE,
        ),
        reason="Promises of guaranteed income, no-interview hiring, or extreme daily payouts are common lures in task and internship scams.",
    ),
)

_SHORTENER_DOMAINS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "ow.ly", "cutt.ly", "shorturl.at", "tiny.cc",
})
_FORM_DOMAINS = frozenset({"forms.gle", "docs.google.com"})
_FREE_EMAIL_DOMAINS = frozenset({
    "gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com",
    "rediffmail.com", "proton.me", "protonmail.com", "icloud.com",
})
_SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".tk", ".ml", ".ga", ".cf", ".gq", ".buzz", ".loan")
_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")


def _inspect_urls(urls: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, str]], int]:
    indicators: list[dict[str, Any]] = []
    highlights: list[dict[str, str]] = []
    score = 0
    seen_ids: set[str] = set()

    for raw_url in urls:
        parsed = urlparse(raw_url.strip())
        host = (parsed.hostname or "").lower()
        if not host:
            continue

        if host in _SHORTENER_DOMAINS and "shortened_url" not in seen_ids:
            seen_ids.add("shortened_url")
            score += 20
            msg = f"Shortened URL ({host}) hides the real destination domain."
            indicators.append({
                "id": "shortened_url",
                "label": "Shortened application link",
                "category": "url",
                "severity": "high",
                "weight": 20,
                "matched_text": raw_url,
                "reason": msg,
            })
            highlights.append({"text": raw_url, "reason": msg, "severity": "high"})

        if host in _FORM_DOMAINS and ("forms.gle" in host or "/forms/" in parsed.path.lower()) and "google_form" not in seen_ids:
            seen_ids.add("google_form")
            score += 12
            msg = "Application uses a public Google Form instead of an official company career portal."
            indicators.append({
                "id": "google_form",
                "label": "Unverified Google Form application link",
                "category": "url",
                "severity": "medium",
                "weight": 12,
                "matched_text": raw_url,
                "reason": msg,
            })
            highlights.append({"text": raw_url, "reason": msg, "severity": "medium"})

        if parsed.scheme == "http" and "insecure_http" not in seen_ids:
            seen_ids.add("insecure_http")
            score += 12
            msg = "Link uses unencrypted HTTP rather than HTTPS."
            indicators.append({
                "id": "insecure_http",
                "label": "Unencrypted HTTP application link",
                "category": "url",
                "severity": "medium",
                "weight": 12,
                "matched_text": raw_url,
                "reason": msg,
            })

        if any(host.endswith(tld) for tld in _SUSPICIOUS_TLDS) and "suspicious_tld" not in seen_ids:
            seen_ids.add("suspicious_tld")
            score += 20
            msg = f"Domain '{host}' uses a high-risk disposable TLD often associated with phishing."
            indicators.append({
                "id": "suspicious_tld",
                "label": "Suspicious domain extension",
                "category": "url",
                "severity": "high",
                "weight": 20,
                "matched_text": raw_url,
                "reason": msg,
            })
            highlights.append({"text": raw_url, "reason": msg, "severity": "high"})

    return indicators, highlights, score


def _root_domain(host: str) -> str:
    parts = [p for p in host.lower().strip().split(".") if p]
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower().strip()


def analyze_signals(
    *,
    title: str = "",
    description: str = "",
    company_name: str = "",
    recruiter_name: str = "",
    recruiter_email: str = "",
    application_url: str = "",
    extra_urls: list[str] | None = None,
) -> dict[str, Any]:
    """Run deterministic verification checks and extract explainable evidence."""
    combined = "\n".join(
        p for p in [title.strip(), company_name.strip(), recruiter_name.strip(), recruiter_email.strip(), description.strip(), application_url.strip()] if p
    )
    indicators: list[dict[str, Any]] = []
    highlights: list[dict[str, str]] = []
    seen_highlights: set[str] = set()
    rule_score = 0

    for rule in _RULES:
        matches = list(rule.pattern.finditer(combined))
        if not matches:
            continue
        first_match = matches[0].group(0).strip()
        rule_score += rule.weight
        indicators.append({
            "id": rule.id,
            "label": rule.label,
            "category": rule.category,
            "severity": rule.severity,
            "weight": rule.weight,
            "matched_text": first_match,
            "reason": rule.reason,
        })
        for m in matches[:3]:
            seg = m.group(0).strip()
            key = seg.lower()
            if seg and key not in seen_highlights:
                seen_highlights.add(key)
                highlights.append({"text": seg, "reason": rule.reason, "severity": rule.severity})

    urls = list(dict.fromkeys(([application_url] if application_url else []) + (extra_urls or []) + _URL_RE.findall(combined)))
    url_indicators, url_highlights, url_score = _inspect_urls(urls)
    indicators.extend(url_indicators)
    for h in url_highlights:
        if h["text"].lower() not in seen_highlights:
            seen_highlights.add(h["text"].lower())
            highlights.append(h)
    rule_score += url_score

    if not company_name.strip() and not urls:
        rule_score += 8
        indicators.append({
            "id": "unverified_company",
            "label": "No company name or official website provided",
            "category": "company",
            "severity": "low",
            "weight": 8,
            "matched_text": "",
            "reason": "Missing company identity and official domain makes independent verification harder.",
        })

    rule_score = min(100, rule_score)
    ids = {i["id"] for i in indicators}

    verification_checks = [
        {
            "name": "Payment & Fee Check",
            "status": "fail" if "fee_request" in ids else "pass",
            "detail": (
                "Detected upfront fee, deposit, or UPI payment wording."
                if "fee_request" in ids
                else "No registration, training, or deposit fee requests detected."
            ),
        },
        {
            "name": "Recruiter Contact & Email Check",
            "status": "fail" if "whatsapp_telegram" in ids else ("warn" if "free_email" in ids else "pass"),
            "detail": (
                "Recruiter directs applicants to WhatsApp/Telegram or uses a free webmail address."
                if ("whatsapp_telegram" in ids or "free_email" in ids)
                else "No informal chat-only recruitment or free webmail red flags found."
            ),
        },
        {
            "name": "Application Link & Domain Check",
            "status": (
                "fail" if ("shortened_url" in ids or "suspicious_tld" in ids)
                else ("warn" if ("google_form" in ids or "insecure_http" in ids or not urls) else "pass")
            ),
            "detail": (
                "Link uses a URL shortener, suspicious TLD, or unverified form."
                if ids & {"shortened_url", "suspicious_tld", "google_form", "insecure_http"}
                else ("No application URL provided to inspect." if not urls else "Application URL uses standard HTTPS without known shorteners.")
            ),
        },
        {
            "name": "Urgency & Pressure Check",
            "status": "warn" if "urgency_pressure" in ids else "pass",
            "detail": (
                "Urgency or limited-seat pressure language detected."
                if "urgency_pressure" in ids
                else "No artificial deadline or high-pressure tactics detected."
            ),
        },
        {
            "name": "Sensitive Data & Pay Claims Check",
            "status": "fail" if ("sensitive_info" in ids or "unrealistic_pay" in ids) else "pass",
            "detail": (
                "Detected requests for sensitive IDs/OTP/banking info or unrealistic guaranteed pay."
                if ("sensitive_info" in ids or "unrealistic_pay" in ids)
                else "No sensitive ID/banking asks or unrealistic payout guarantees found."
            ),
        },
    ]

    evidence = [
        f"{ind['label']}" + (f" (matched: \"{ind['matched_text']}\")" if ind["matched_text"] else "")
        for ind in indicators
    ]

    # Structured Company, Recruiter, Email & URL Verification (never marks unverified as fraudulent)
    emails_found = _EMAIL_RE.findall(f"{recruiter_email} {description}")
    email_domains = [d.lower() for d in emails_found]
    corp_email_domains = [d for d in email_domains if d not in _FREE_EMAIL_DOMAINS]
    url_hosts = [(urlparse(u).hostname or "").lower() for u in urls if urlparse(u).hostname]
    url_roots = {_root_domain(h) for h in url_hosts}
    domain_match = any(_root_domain(d) in url_roots for d in corp_email_domains)

    if ids & {"shortened_url", "suspicious_tld", "insecure_http", "google_form"}:
        url_ver = {"status": "suspicious", "detail": "Application URL uses a shortener, form link, HTTP, or disposable domain."}
    elif urls:
        url_ver = {"status": "verified", "detail": f"Public HTTPS domain ({url_hosts[0]}) without shortener red flags."}
    else:
        url_ver = {"status": "unavailable", "detail": "No application URL was provided to inspect."}

    if "free_email" in ids:
        email_ver = {"status": "suspicious", "detail": "Recruiter email uses a free webmail provider instead of a corporate domain."}
    elif corp_email_domains:
        email_ver = {"status": "verified", "detail": f"Corporate email domain detected (@{corp_email_domains[0]})."}
    else:
        email_ver = {"status": "unavailable", "detail": "No recruiter email address was provided or found in the text."}

    if domain_match and corp_email_domains:
        company_ver = {"status": "verified", "detail": f"Company URL domain matches corporate email domain (@{corp_email_domains[0]})."}
    elif url_ver["status"] == "suspicious":
        company_ver = {"status": "suspicious", "detail": "Associated application link triggered domain/shortener warnings."}
    elif company_name.strip() or urls:
        company_ver = {"status": "unverified", "detail": "Company details provided, but official domain consistency is not independently verified."}
    else:
        company_ver = {"status": "unavailable", "detail": "No company name or official website was provided."}

    if "whatsapp_telegram" in ids or "free_email" in ids:
        recruiter_ver = {"status": "suspicious", "detail": "Recruiter relies on WhatsApp/Telegram or a free webmail address."}
    elif domain_match and (recruiter_name.strip() or corp_email_domains):
        recruiter_ver = {"status": "verified", "detail": "Recruiter uses a corporate email matching the application domain."}
    elif recruiter_name.strip() or corp_email_domains:
        recruiter_ver = {"status": "unverified", "detail": "Recruiter details provided, but identity could not be independently verified."}
    else:
        recruiter_ver = {"status": "unavailable", "detail": "No recruiter name or contact email was provided."}

    positive_indicators: list[str] = []
    if "fee_request" not in ids:
        positive_indicators.append("No registration, training, or deposit fee requests detected.")
    if corp_email_domains:
        positive_indicators.append(f"Corporate recruiter email domain detected (@{corp_email_domains[0]}).")
    if domain_match and corp_email_domains:
        positive_indicators.append("Application URL domain matches the recruiter's corporate email domain.")
    elif urls and url_ver["status"] == "verified":
        positive_indicators.append(f"Application link uses HTTPS ({url_hosts[0]}) without known URL shorteners.")
    if re.search(r"\b(technical\s+interview|coding\s+assessment|hr\s+round|screening\s+interview|onboarding)\b", combined, re.IGNORECASE):
        positive_indicators.append("Mentions a structured interview or technical assessment process.")

    return {
        "rule_score": rule_score,
        "indicators": indicators,
        "highlighted_segments": highlights,
        "verification_checks": verification_checks,
        "verification_summary": {
            "company": company_ver,
            "recruiter": recruiter_ver,
            "email": email_ver,
            "url": url_ver,
        },
        "positive_indicators": positive_indicators,
        "evidence": evidence,
        "urls_found": urls,
    }
