import { useEffect, useRef } from "react";
import Icon from "./Icon.jsx";

/** Accessible modal dialog with Escape, backdrop click, and focus restoration. */
export default function Modal({ open, title, description, onClose, children }) {
  const closeRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const prevFocus = document.activeElement;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeRef.current?.focus();

    const onKey = (e) => {
      if (e.key === "Escape") onClose?.();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener("keydown", onKey);
      if (prevFocus && typeof prevFocus.focus === "function") prevFocus.focus();
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/35 p-4 backdrop-blur-xs" onMouseDown={onClose}>
      <div role="dialog" aria-modal="true" aria-labelledby="modal-title" onMouseDown={(e) => e.stopPropagation()}
        className="toast-in w-full max-w-md rounded-2xl border border-edge bg-surface p-6 shadow-xl shadow-ink/15">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="modal-title" className="text-xl font-bold text-ink">{title}</h2>
            {description && <p className="mt-1 text-sm text-dim">{description}</p>}
          </div>
          <button ref={closeRef} type="button" onClick={onClose} aria-label="Close dialog"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-dim hover:bg-raised hover:text-ink">
            <Icon name="x" className="h-4 w-4" />
          </button>
        </div>
        <div className="mt-5">{children}</div>
      </div>
    </div>
  );
}
