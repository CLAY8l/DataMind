import { FileUp, LoaderCircle, UploadCloud, X } from "lucide-react";
import { useRef, useState, type ChangeEvent, type DragEvent } from "react";
import { uploadDataset } from "../../services/datasets/datasetService";
import { getApiError } from "../../services/api/errors";
import { formatBytes } from "../../utils/format";
import type { DatasetSummary } from "../../types/datasets";
import { Button } from "../ui/button";

const ACCEPTED_TYPES = [".csv", ".xlsx", ".xls", ".json"];
const MAX_FILE_BYTES = 50 * 1024 * 1024;

export function UploadDataset({
  onUploaded,
  onPrepared,
}: {
  onUploaded: (dataset: DatasetSummary) => void;
  onPrepared?: (dataset: DatasetSummary) => void;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [description, setDescription] = useState("");
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  function chooseFile(candidate?: File) {
    setError("");
    setSuccess("");
    if (!candidate) return;
    const extension = `.${candidate.name.split(".").pop()?.toLowerCase() ?? ""}`;
    if (!ACCEPTED_TYPES.includes(extension)) {
      setError("Choose a CSV, XLSX, XLS, or JSON file.");
      return;
    }
    if (candidate.size > MAX_FILE_BYTES) {
      setError("Files must be 50 MB or smaller.");
      return;
    }
    setFile(candidate);
  }

  function onInputChange(event: ChangeEvent<HTMLInputElement>) {
    chooseFile(event.target.files?.[0]);
  }

  function onDrop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault();
    setDragging(false);
    chooseFile(event.dataTransfer.files[0]);
  }

  async function submit() {
    if (!file) return;
    setError("");
    setSuccess("");
    setProgress(0);
    setBusy(true);
    try {
      const { dataset } = await uploadDataset(
        file,
        description,
        "Analyze this dataset and recommend relevant KPIs.",
        setProgress,
        onPrepared,
      );
      onUploaded(dataset);
      setSuccess(`“${dataset.name}” is ready for analysis.`);
      setFile(null);
      setDescription("");
      setProgress(0);
      if (fileRef.current) fileRef.current.value = "";
    } catch (reason) {
      setError(getApiError(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <input
        ref={fileRef}
        className="hidden"
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        onChange={onInputChange}
      />
      <button
        type="button"
        onClick={() => fileRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`flex w-full flex-col items-center rounded-2xl border border-dashed px-5 py-8 text-center transition ${
          dragging
            ? "border-brand-500 bg-brand-50"
            : "border-slate-300 bg-slate-50/70 hover:border-brand-400 hover:bg-brand-50/50"
        }`}
      >
        {file ? (
          <>
            <span className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <FileUp className="h-5 w-5" />
            </span>
            <span className="max-w-full truncate text-sm font-semibold text-slate-800">
              {file.name}
            </span>
            <span className="mt-1 text-xs text-slate-500">
              {formatBytes(file.size)} · Click to change
            </span>
          </>
        ) : (
          <>
            <span className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-white text-brand-600 shadow-sm">
              <UploadCloud className="h-5 w-5" />
            </span>
            <span className="text-sm font-semibold text-slate-800">
              Drop your file here, or{" "}
              <span className="text-brand-600">browse</span>
            </span>
            <span className="mt-1.5 text-xs text-slate-500">
              CSV, XLSX, XLS, or JSON · up to 50 MB
            </span>
          </>
        )}
      </button>
      <label className="block space-y-1.5">
        <span className="text-sm font-medium text-slate-700">
          What is this data about? <span className="font-normal text-slate-400">Optional</span>
        </span>
        <textarea
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          rows={2}
          placeholder="For example: quarterly online store orders"
          className="w-full resize-y rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/15"
        />
      </label>
      {busy && (
        <div>
          <div className="mb-1.5 flex items-center justify-between text-xs text-slate-500">
            <span>Uploading and preparing dataset</span>
            <span>{progress}%</span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-brand-600 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}
      {error && (
        <div role="alert" className="flex items-start justify-between gap-3 rounded-lg bg-rose-50 px-3.5 py-3 text-sm text-rose-700">
          {error}
          <button onClick={() => setError("")} aria-label="Dismiss error">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
      {success && (
        <p role="status" className="rounded-lg bg-emerald-50 px-3.5 py-3 text-sm text-emerald-700">
          {success}
        </p>
      )}
      <Button onClick={submit} disabled={!file || busy} className="w-full">
        {busy && <LoaderCircle className="h-4 w-4 animate-spin" />}
        {busy ? "Preparing dataset..." : "Upload and analyze"}
      </Button>
      <p className="text-[11px] leading-5 text-slate-400">
        Your file is analyzed by the AI Assistant and its prepared CSV is
        registered with the BI Service.
      </p>
    </div>
  );
}
