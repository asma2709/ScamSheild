import useBackendHealth from "../hooks/useBackendHealth.js";

const LABELS = {
  checking: { text: "Checking server", dot: "bg-faint" },
  online: { text: "Server online", dot: "bg-low" },
  offline: { text: "Server offline", dot: "bg-high" },
};

export default function BackendStatus({ className = "" }) {
  const status = useBackendHealth();
  const { text, dot } = LABELS[status];
  return (
    <span role="status" title="Status of the ScamShield API" className={`inline-flex items-center gap-2 text-sm text-dim ${className}`}>
      <span className={`h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
      {text}
    </span>
  );
}
