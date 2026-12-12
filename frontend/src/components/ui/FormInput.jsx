import { useState } from "react";
import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

/** Labelled input with error text, optional leading icon and a show/hide toggle for passwords. */
export default function FormInput({ id, label, type = "text", icon, error, hint, className, inputClassName, ...props }) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  return (
    <div className={className}>
      {label && <label htmlFor={id} className="mb-1.5 block text-sm font-semibold text-ink">{label}</label>}
      <div className="relative">
        {icon && <Icon name={icon} className="pointer-events-none absolute top-1/2 left-3.5 h-[18px] w-[18px] -translate-y-1/2 text-faint" />}
        <input
          id={id}
          type={isPassword && visible ? "text" : type}
          aria-invalid={Boolean(error)}
          aria-describedby={describedBy}
          className={cn(
            "h-11 w-full rounded-lg border bg-surface px-3.5 text-ink placeholder:text-faint/75 transition-colors",
            "focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20",
            error ? "border-high/70" : "border-edge hover:border-edge-strong",
            icon && "pl-10", isPassword && "pr-11", inputClassName
          )}
          {...props}
        />
        {isPassword && (
          <button type="button" onClick={() => setVisible((v) => !v)}
            className="absolute top-1/2 right-1.5 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-md text-faint hover:text-ink"
            aria-label={visible ? "Hide password" : "Show password"} aria-pressed={visible}>
            <Icon name={visible ? "eyeOff" : "eye"} className="h-[18px] w-[18px]" />
          </button>
        )}
      </div>
      {error ? (
        <p id={`${id}-error`} className="mt-1.5 text-sm text-high">{error}</p>
      ) : hint ? (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-faint">{hint}</p>
      ) : null}
    </div>
  );
}
