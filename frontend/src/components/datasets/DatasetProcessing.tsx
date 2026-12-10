import { AlertCircle, ArrowRight, CheckCircle2, Clock3, LoaderCircle } from "lucide-react";
import { Link } from "react-router-dom";
import type {
  DatasetSummary,
  PipelineExecution,
  PipelineStatusIssue,
} from "../../types/datasets";
import type { DatasetPipelineRecord } from "../../contexts/DatasetContext";
import { formatDate, formatNumber } from "../../utils/format";
import { Badge } from "../ui/badge";

const statusStyles: Record<
  PipelineExecution["status"] | PipelineStatusIssue["kind"],
  string
> = {
  processing: "bg-blue-50 text-blue-700",
  completed: "bg-emerald-50 text-emerald-700",
  failed: "bg-rose-50 text-rose-700",
  not_found: "bg-amber-50 text-amber-800",
  unauthorized: "bg-amber-50 text-amber-800",
  forbidden: "bg-rose-50 text-rose-700",
  server_error: "bg-rose-50 text-rose-700",
  invalid_response: "bg-amber-50 text-amber-800",
  unavailable: "bg-slate-100 text-slate-600",
} as const;

const issueLabels: Record<PipelineStatusIssue["kind"], string> = {
  not_found: "Execution not found",
  unauthorized: "Authentication required",
  forbidden: "Access denied",
  server_error: "Backend error",
  invalid_response: "Invalid response",
  unavailable: "Status unavailable",
};

function stageLabel(stage?: string): string {
  if (!stage) return "Stage not reported";
  const labels: Record<string, string> = {
    download: "Downloading input",
    bronze: "Bronze checkpoint",
    silver: "Silver checkpoint",
    gold: "Gold checkpoint",
    bi_registered: "BI registration",
  };
  return labels[stage] ?? stage.replaceAll("_", " ");
}

function numberField(source: Record<string, unknown> | undefined, field: string) {
  const value = source?.[field];
  return typeof value === "number" ? value : undefined;
}

function StatusIcon({ status }: { status?: PipelineExecution["status"] }) {
  if (status === "processing") return <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />;
  if (status === "completed") return <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />;
  if (status === "failed") return <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />;
  return <Clock3 className="h-3.5 w-3.5" aria-hidden="true" />;
}

export function ProcessingStatusBadge({
  record,
}: {
  record?: DatasetPipelineRecord;
}) {
  const execution = record?.execution;
  const status = execution?.status ?? record?.issue?.kind ?? "unavailable";
  const label =
    execution?.status ??
    (record?.issue
      ? issueLabels[record.issue.kind]
      : "Awaiting status");
  return (
    <Badge
      className={`inline-flex items-center gap-1.5 capitalize ${statusStyles[status]}`}
      title={record?.issue?.message}
    >
      <StatusIcon status={execution?.status} />
      {label}
    </Badge>
  );
}

export function DatasetProcessingCard({
  dataset,
  record,
}: {
  dataset: DatasetSummary;
  record?: DatasetPipelineRecord;
}) {
  const execution = record?.execution;
  const quality = execution?.quality;
  const inputRows = numberField(quality, "input_rows");
  const cleanRows = numberField(quality, "clean_rows");
  const rejectedRows = numberField(quality, "quarantined_rows");

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-800">Processing lifecycle</h2>
          <p className="mt-1 text-xs text-slate-500">
            ETL status is reconciled from the execution service.
          </p>
        </div>
        <ProcessingStatusBadge record={record} />
      </div>
      {execution ? (
        <div className="mt-4 grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="text-slate-400">Recorded checkpoint</p>
            <p className="mt-1 font-medium capitalize text-slate-700">
              {stageLabel(execution.stage)}
            </p>
          </div>
          <div>
            <p className="text-slate-400">Started</p>
            <p className="mt-1 font-medium text-slate-700">
              {execution.started_at ? formatDate(execution.started_at) : "Not reported"}
            </p>
          </div>
          {inputRows !== undefined && (
            <div>
              <p className="text-slate-400">Input rows</p>
              <p className="mt-1 font-medium text-slate-700">{formatNumber(inputRows)}</p>
            </div>
          )}
          {cleanRows !== undefined && (
            <div>
              <p className="text-slate-400">Clean rows</p>
              <p className="mt-1 font-medium text-slate-700">{formatNumber(cleanRows)}</p>
            </div>
          )}
          {rejectedRows !== undefined && (
            <div>
              <p className="text-slate-400">Rejected rows</p>
              <p className="mt-1 font-medium text-slate-700">{formatNumber(rejectedRows)}</p>
            </div>
          )}
        </div>
      ) : (
        <p className="mt-4 text-xs leading-5 text-slate-500">
          {record?.issue?.message ??
            "Execution details have not been returned by the ETL service yet."}
        </p>
      )}
      {execution?.status === "failed" && execution.error && (
        <div role="alert" className="mt-4 rounded-lg bg-rose-50 px-3 py-2.5 text-xs text-rose-800">
          {execution.error}
        </div>
      )}
      {execution && record?.issue && (
        <div role="alert" className="mt-4 rounded-lg bg-amber-50 px-3 py-2.5 text-xs text-amber-900">
          The last known execution status may be out of date. {record.issue.message}
        </div>
      )}
      {execution?.status === "completed" ? (
        <Link
          to={`/dashboard?dataset=${encodeURIComponent(dataset.dataset_id)}`}
          className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 hover:text-brand-700"
        >
          Open analytics <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      ) : (
        <Link
          to={`/pipelines?dataset=${encodeURIComponent(dataset.dataset_id)}`}
          className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 hover:text-brand-700"
        >
          View execution details <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      )}
    </section>
  );
}
