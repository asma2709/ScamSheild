export const APP_NAME = "ScamShield AI";
export const TAGLINE = "Stay Alert. Verify Before You Apply.";
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const CATEGORIES = [
  { value: "job", label: "Job", plural: "Jobs", icon: "briefcase" },
  { value: "internship", label: "Internship", plural: "Internships", icon: "cap" },
  { value: "hackathon", label: "Hackathon", plural: "Hackathons", icon: "trophy" },
];

export const RISK_LEVELS = [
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

export const formatDate = (iso) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
