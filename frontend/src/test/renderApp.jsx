import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../App.jsx";
import { AuthProvider } from "../context/AuthContext.jsx";
import { PreferencesProvider } from "../context/PreferencesContext.jsx";
import { ToastProvider } from "../context/ToastContext.jsx";

export const student = { id: "1", full_name: "Priya Raman", email: "priya@college.edu", preferred_language: "en",
  created_at: "2026-12-01T10:00:00Z", updated_at: "2026-12-01T10:00:00Z" };

export function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <PreferencesProvider><ToastProvider><AuthProvider><App /></AuthProvider></ToastProvider></PreferencesProvider>
    </MemoryRouter>
  );
}

export const apiError = (status, detail) => Object.assign(new Error("req"), { response: { status, data: { detail } } });
