import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { translate } from "../utils/i18n.js";

const PreferencesContext = createContext(null);
const KEY = "scamshield.language";

function readLanguage() {
  try { return localStorage.getItem(KEY) || "en"; } catch { return "en"; }
}

/** Device-level preferences (preferred language + translation helper). */
export function PreferencesProvider({ children }) {
  const [language, setLanguage] = useState(readLanguage);

  useEffect(() => {
    try { localStorage.setItem(KEY, language); } catch { /* storage unavailable */ }
    if (typeof document !== "undefined") {
      document.documentElement.lang = language === "ta" ? "ta" : "en";
    }
  }, [language]);

  const t = useCallback((key) => translate(language, key), [language]);

  return (
    <PreferencesContext.Provider value={{ language, setLanguage, t }}>
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences() {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error("usePreferences must be used inside PreferencesProvider");
  return ctx;
}
