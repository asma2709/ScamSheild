import { createContext, useCallback, useContext, useRef, useState } from "react";
import Icon from "../components/ui/Icon.jsx";
import { cn } from "../utils/cn.js";

const ToastContext = createContext(null);

const STYLES = {
  info: { icon: "info", ring: "border-edge-strong", tint: "text-primary" },
  warning: { icon: "alert", ring: "border-medium/40", tint: "text-medium" },
  error: { icon: "alert", ring: "border-high/40", tint: "text-high" },
};

/** Shows short notices, e.g. for features that are not connected yet. */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const seq = useRef(0);

  const dismiss = useCallback((id) => setToasts((t) => t.filter((x) => x.id !== id)), []);
  const notify = useCallback(({ type = "info", title, message }) => {
    const id = ++seq.current;
    setToasts((t) => [...t.slice(-2), { id, type, title, message }]);
    setTimeout(() => dismiss(id), 6000);
  }, [dismiss]);

  return (
    <ToastContext.Provider value={notify}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-[60] flex flex-col items-end gap-3 sm:left-auto sm:w-96">
        {toasts.map((t) => {
          const s = STYLES[t.type] ?? STYLES.info;
          return (
            <div key={t.id} role="status" className={cn("toast-in pointer-events-auto flex w-full gap-3 rounded-xl border bg-surface p-4 shadow-lg shadow-ink/10", s.ring)}>
              <Icon name={s.icon} className={cn("mt-0.5 h-5 w-5 shrink-0", s.tint)} />
              <div className="flex-1 text-sm">
                <p className="font-bold text-ink">{t.title}</p>
                {t.message && <p className="mt-1 text-dim">{t.message}</p>}
              </div>
              <button onClick={() => dismiss(t.id)} className="h-6 w-6 shrink-0 text-faint hover:text-ink" aria-label="Dismiss notice">
                <Icon name="x" className="h-4 w-4" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside ToastProvider");
  return ctx;
}

/** Standard notice for features that arrive in a later phase. */
export const notConnected = (feature, when = "a later release") => ({
  type: "info",
  title: `${feature} isn’t connected yet`,
  message: `This will work once it’s built in ${when}. Nothing was saved or processed.`,
});
