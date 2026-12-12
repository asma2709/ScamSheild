export default function LoadingState({ label = "Loading…", className = "py-20" }) {
  return (
    <div role="status" className={`flex flex-col items-center justify-center gap-3 ${className}`}>
      <span className="h-8 w-8 animate-spin rounded-full border-2 border-edge-strong border-t-primary" aria-hidden="true" />
      <span className="text-sm text-dim">{label}</span>
    </div>
  );
}
