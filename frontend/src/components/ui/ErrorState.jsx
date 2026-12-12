import Button from "./Button.jsx";
import Icon from "./Icon.jsx";

export default function ErrorState({ title = "Couldn’t load data", message = "Something went wrong while fetching this information.", onRetry }) {
  return (
    <div role="alert" className="flex flex-col items-center rounded-2xl border border-high/30 bg-surface px-6 py-12 text-center arctic-card">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-high/10 text-high">
        <Icon name="alert" className="h-6 w-6" />
      </span>
      <h3 className="mt-4 text-lg font-bold text-ink">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-dim">{message}</p>
      {onRetry && <div className="mt-5"><Button variant="secondary" onClick={onRetry}>Try again</Button></div>}
    </div>
  );
}
