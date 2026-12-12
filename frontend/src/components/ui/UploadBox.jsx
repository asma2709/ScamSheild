import { useEffect, useId, useRef, useState } from "react";
import Icon from "./Icon.jsx";
import { cn } from "../../utils/cn.js";

const formatSize = (b) => (b < 1024 * 1024 ? `${(b / 1024).toFixed(0)} KB` : `${(b / 1024 / 1024).toFixed(1)} MB`);

/**
 * Drag-and-drop or click-to-browse file picker with image thumbnail / PDF badge and Replace/Remove controls.
 */
export default function UploadBox({ accept, types, maxSizeMB = 10, icon = "upload", title, hint, file, onFileChange }) {
  const inputRef = useRef(null);
  const id = useId();
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const [previewUrl, setPreviewUrl] = useState(null);

  useEffect(() => {
    if (file && file.type?.startsWith("image/") && typeof URL.createObjectURL === "function") {
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      return () => URL.revokeObjectURL(url);
    }
    setPreviewUrl(null);
  }, [file]);

  const pick = (f) => {
    if (!f) return;
    if (types && !types.includes(f.type)) { setError(`“${f.name}” isn’t a supported file type.`); return; }
    if (f.size > maxSizeMB * 1024 * 1024) { setError(`“${f.name}” is larger than ${maxSizeMB} MB.`); return; }
    setError("");
    onFileChange(f);
  };

  const fileInput = (
    <input ref={inputRef} id={id} type="file" accept={accept} className="sr-only" tabIndex={-1}
      onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} aria-label={title} />
  );

  if (file) {
    const isPdf = file.type === "application/pdf";
    return (
      <div className="space-y-3 rounded-xl border border-edge-strong bg-raised/60 p-4">
        {fileInput}
        <div className="flex flex-wrap items-center gap-3 sm:gap-4">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-surface text-primary shadow-2xs ring-1 ring-edge">
            <Icon name={icon} />
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold text-ink" title={file.name}>{file.name}</p>
            <p className="text-sm text-dim">
              {isPdf ? "PDF document" : "Image file"} · {formatSize(file.size)}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button type="button" onClick={() => inputRef.current?.click()}
              className="rounded-lg border border-edge bg-surface px-3 py-2 text-sm font-semibold text-primary transition-colors hover:border-primary/50 hover:bg-raised">
              Replace
            </button>
            <button type="button" onClick={() => { onFileChange(null); setError(""); }}
              className="rounded-lg border border-edge bg-surface px-3 py-2 text-sm font-semibold text-dim transition-colors hover:border-edge-strong hover:text-ink">
              Remove
            </button>
          </div>
        </div>
        {previewUrl && (
          <div className="overflow-hidden rounded-lg border border-edge bg-surface p-2">
            <img src={previewUrl} alt={`Preview of ${file.name}`} className="mx-auto max-h-56 rounded object-contain" />
          </div>
        )}
        {isPdf && (
          <div className="flex items-center gap-3 rounded-lg border border-edge bg-surface px-4 py-3 text-sm text-dim">
            <span className="rounded bg-raised px-2 py-0.5 text-xs font-bold text-primary">PDF</span>
            <span className="truncate">Selected for text review and future OCR extraction.</span>
          </div>
        )}
        {error && <p className="flex items-center gap-1.5 text-sm text-high" role="alert"><Icon name="alert" className="h-4 w-4 shrink-0" />{error}</p>}
      </div>
    );
  }

  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files?.[0]); }}
        className={cn("flex flex-col items-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-all",
          dragging ? "border-primary bg-raised/80 scale-[0.995]" : error ? "border-high/60 bg-red-50/40" : "border-edge-strong bg-base/60 hover:border-primary/60 hover:bg-raised/40")}
      >
        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-surface text-primary shadow-xs ring-1 ring-edge">
          <Icon name={icon} className="h-6 w-6" />
        </span>
        <p className="mt-4 font-semibold text-ink">{title}</p>
        <p className="mt-1 text-sm text-dim">Drag and drop your file here, or</p>
        <button type="button" onClick={() => inputRef.current?.click()}
          className="mt-3 rounded-lg border border-edge bg-surface px-4 py-2 text-sm font-semibold text-primary shadow-xs transition-colors hover:border-primary/50 hover:bg-raised">
          Choose file
        </button>
        <p className="mt-3 text-xs text-dim">{hint}</p>
        {fileInput}
      </div>
      {error && <p className="mt-2 flex items-center gap-1.5 text-sm text-high" role="alert"><Icon name="alert" className="h-4 w-4 shrink-0" />{error}</p>}
    </div>
  );
}
