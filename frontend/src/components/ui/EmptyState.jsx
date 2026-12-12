import Icon from "./Icon.jsx";

export default function EmptyState({ icon = "search", title, message, action }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-edge-strong bg-surface px-6 py-14 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-raised text-primary"><Icon name={icon} className="h-6 w-6" /></span>
      <h3 className="mt-4 text-lg font-bold text-ink">{title}</h3>
      {message && <p className="mt-1 max-w-sm text-sm text-dim">{message}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
