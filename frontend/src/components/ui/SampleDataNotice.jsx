import Icon from "./Icon.jsx";

/** Visible label for demonstration/illustrative content. */
export default function SampleDataNotice({ children }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-edge-strong bg-raised px-4 py-3 text-sm">
      <Icon name="info" className="mt-0.5 h-[18px] w-[18px] shrink-0 text-primary" />
      <p className="text-ink">{children}</p>
    </div>
  );
}
