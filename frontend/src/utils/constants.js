export const APP_NAME = "ScamShield AI";
export const TAGLINE = "Stay Alert. Verify Before You Apply.";
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const CATEGORIES = [
  { value: "job", label: "Job", plural: "Jobs", icon: "briefcase" },
  { value: "internship", label: "Internship", plural: "Internships", icon: "cap" },
];

export const RISK_LEVELS = [
  { value: "critical", label: "Critical risk" },
  { value: "high", label: "High risk" },
  { value: "medium", label: "Medium risk" },
  { value: "low", label: "Low risk" },
];

export const LANGUAGES = [
  { value: "en", label: "English" },
  { value: "ta", label: "தமிழ் (Tamil)" },
];

export const categoryLabel = (v) => CATEGORIES.find((c) => c.value === v)?.label ?? v;
export const categoryIcon = (v) => CATEGORIES.find((c) => c.value === v)?.icon ?? "file";

export const formatDate = (iso) => {
  if (!iso) return "—";
  const d = new Date(iso.includes("T") ? iso : `${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? "—" : d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
};
