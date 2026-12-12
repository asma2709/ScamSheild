/**
 * DEMONSTRATION DATA ONLY.
 * Fictional records used to preview the interface before the backend,
 * database and ML model are connected. None of these are real AI results.
 */
export const sampleAnalyses = [
  { id: "a10", title: "Part-time typing job with daily payout", category: "job", date: "2026-12-10", riskLevel: "high", score: 95, report: true },
  { id: "a09", title: "Data Analyst Intern at TechNova Global", category: "internship", date: "2026-12-09", riskLevel: "high", score: 86, report: true },
  { id: "a08", title: "Blockchain hackathon with Telegram-only registration", category: "hackathon", date: "2026-12-08", riskLevel: "medium", score: 55, report: true },
  { id: "a07", title: "Work-from-home data entry, ₹45,000 a month", category: "job", date: "2026-12-07", riskLevel: "high", score: 92, report: false },
  { id: "a06", title: "Campus Code Sprint 2026 (college-hosted)", category: "hackathon", date: "2026-12-05", riskLevel: "low", score: 12, report: true },
  { id: "a05", title: "Social media marketing intern, certificate fee", category: "internship", date: "2026-12-03", riskLevel: "medium", score: 61, report: true },
  { id: "a04", title: "Global AI Hackathon, ₹499 entry for ₹5 lakh prize", category: "hackathon", date: "2026-11-30", riskLevel: "high", score: 78, report: false },
  { id: "a03", title: "Frontend Developer Intern at a Bengaluru startup", category: "internship", date: "2026-11-27", riskLevel: "medium", score: 48, report: true },
  { id: "a02", title: "Graduate Trainee at an IT services company", category: "job", date: "2026-11-24", riskLevel: "low", score: 18, report: false },
  { id: "a01", title: "Customer Support Associate in Chennai", category: "job", date: "2026-11-20", riskLevel: "low", score: 22, report: true },
];

export const sampleSavedReports = [
  { id: "a09", savedOn: "2026-12-09" },
  { id: "a10", savedOn: "2026-12-10" },
  { id: "a08", savedOn: "2026-12-08" },
  { id: "a05", savedOn: "2026-12-04" },
  { id: "a06", savedOn: "2026-12-06" },
].map((s) => ({ ...sampleAnalyses.find((a) => a.id === s.id), savedOn: s.savedOn }));

/** Illustrative report shown on /results. Not produced by any model. */
export const sampleReport = {
  title: "Data Analyst Intern at TechNova Global",
  category: "internship",
  analysedOn: "2026-12-09",
  source: "Pasted text (WhatsApp message)",
  riskScore: 86,
  riskLevel: "high",
  modelLabel: "Likely fraudulent",
  modelConfidence: 91,
  segments: [
    { text: "Congratulations! You have been selected as a Data Analyst Intern at TechNova Global, a top MNC. " },
    { text: "No interview is required", flag: "high" },
    { text: " because your profile was shortlisted by our AI system. To confirm your seat, " },
    { text: "pay a refundable registration fee of ₹1,999", flag: "high" },
    { text: " to the HR account below. " },
    { text: "This offer expires in 2 hours", flag: "medium" },
    { text: ", so reply on WhatsApp immediately. Contact: " },
    { text: "technova.hr.desk@gmail.com", flag: "medium" },
    { text: ". Stipend: ₹25,000 per month." },
  ],
  indicators: [
    { label: "Upfront payment requested", detail: "Genuine employers do not charge students to join an internship.", severity: "high" },
    { label: "Selection without interview", detail: "No assessment or interview was mentioned before the offer.", severity: "high" },
    { label: "Artificial urgency", detail: "A two-hour deadline pressures you to pay before checking.", severity: "medium" },
    { label: "Free email domain", detail: "The recruiter uses a Gmail address instead of a company domain.", severity: "medium" },
  ],
  explanation: [
    "The message asks for money before you have joined, which is the strongest single sign of an internship scam.",
    "The offer skips any selection step and pushes a very short deadline. Together, these patterns are common in fake offers that try to collect a fee before you can verify the company.",
    "The contact email is on a free provider, and no official company website or registration was found in the message.",
  ],
  verification: [
    { check: "Company website", status: "not_found", note: "No official website mentioned." },
    { check: "Recruiter email domain", status: "failed", note: "Uses gmail.com, not a company domain." },
    { check: "Company registration", status: "unverified", note: "Will be checked by the verification engine." },
    { check: "Payment request", status: "failed", note: "Asks for ₹1,999 before joining." },
  ],
};
