import { useEffect, useRef } from "react";
import Button from "./Button.jsx";

/** Modal confirm dialog. Closes on Escape or backdrop click. */
export default function ConfirmationDialog({ open, title, message, confirmLabel = "Confirm", danger, onConfirm, onCancel }) {
  const cancelRef = useRef(null);
  useEffect(() => {
    if (!open) return;
    cancelRef.current?.focus();
    const onKey = (e) => e.key === "Escape" && onCancel();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/35 p-4 backdrop-blur-xs" onMouseDown={onCancel}>
      <div role="dialog" aria-modal="true" aria-labelledby="confirm-title" onMouseDown={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-2xl border border-edge bg-surface p-6 shadow-xl shadow-ink/15">
        <h2 id="confirm-title" className="text-xl font-bold text-ink">{title}</h2>
        <p className="mt-2 text-dim">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button ref={cancelRef} type="button" onClick={onCancel}
            className="h-11 rounded-lg px-5 font-semibold text-dim hover:bg-raised hover:text-ink">Cancel</button>
          <Button variant={danger ? "danger" : "primary"} onClick={onConfirm}>{confirmLabel}</Button>
        </div>
      </div>
    </div>
  );
}
