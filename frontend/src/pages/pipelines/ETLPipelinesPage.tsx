import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock3,
  Database,
  GitBranch,
  LoaderCircle,
  RefreshCw,
  Search,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ProcessingStatusBadge } from "../../components/datasets/DatasetProcessing";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { EmptyState } from "../../components/ui/feedback";
import { Input } from "../../components/ui/input";
import { useDatasets } from "../../contexts/DatasetContext";
import type { DatasetSummary, PipelineExecution } from "../../types/datasets";
import { formatDate, formatNumber } from "../../utils/format";

const stages = [
  { id: "bronze", label: "Bronze", description: "Raw ingestion and metadata" },
  { id: "silver", label: "Silver", description: "Validation and quality checks" },
  { id: "gold", label: "Gold", description: "Curated analytics dataset" },
  { id: "bi", label: "BI", description: "Analytics registration" },
] as const;

type StageStatus = "waiting" | "running" | "completed" | "failed" | "unavailable";
type StatusFilter = "all" | "processing" | "completed" | "failed" | "unavailable";

function getStageStatuses(
  execution?: PipelineExecution,
): Record<(typeof stages)[number]["id"], StageStatus> {
  const unavailable = Object.fromEntries(
    stages.map(({ id }) => [id, "unavailable"]),
  ) as Record<(typeof stages)[number]["id"], StageStatus>;
  if (!execution) return unavailable;
  if (execution.status === "completed") {
    return Object.fromEntries(
      stages.map(({ id }) => [id, "completed"]),
    ) as Record<(typeof stages)[number]["id"], StageStatus>;
  }

  const checkpoints: Record<string, number> = {
    download: -1,
    bronze: 0,
    silver: 1,
    gold: 2,
    bi_registered: 3,
  };
  const checkpoint = execution.stage ? checkpoints[execution.stage] : undefined;
  if (checkpoint === undefined) return unavailable;
  return Object.fromEntries(
    stages.map(({ id }, index) => {
      if (index <= checkpoint) return [id, "completed"];
      if (execution.status === "failed") return [id, "unavailable"];
      if (index === checkpoint + 1) return [id, "running"];
      return [id, "waiting"];
    }),
  ) as Record<(typeof stages)[number]["id"], StageStatus>;
}

function stageStatusLabel(status: StageStatus): string {
  return status === "unavailable"
    ? "Status unavailable"
    : status[0].toUpperCase() + status.slice(1);
}

function StageIcon({ status }: { status: StageStatus }) {
  if (status === "completed") return <CheckCircle2 className="h-4 w-4" aria-hidden="true" />;
  if (status === "running") return <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />;
  if (status === "failed") return <AlertCircle className="h-4 w-4" aria-hidden="true" />;
  return <Clock3 className="h-4 w-4" aria-hidden="true" />;
}

function stageStyle(status: StageStatus): string {
  if (status === "completed") return "border-emerald-200 bg-emerald-50 text-emerald-700";
  if (status === "running") return "border-blue-200 bg-blue-50 text-blue-700";
  if (status === "failed") return "border-rose-200 bg-rose-50 text-rose-700";
  if (status === "waiting") return "border-slate-200 bg-white text-slate-500";
  return "border-slate-200 bg-slate-50 text-slate-500";
}

function getStatusFilter(status?: string): StatusFilter {
  if (status === "processing" || status === "completed" || status === "failed") {
    return status;
  }
  return "unavailable";
}

function DatasetExecutionDetails({ dataset }: { dataset: DatasetSummary }) {
  const { pipelineRecords } = useDatasets();
  const record = pipelineRecords[dataset.dataset_id];
  const execution = record?.execution;
  const quality = execution?.quality;
  const goldProfile = execution?.gold_profile;
  const stageStatuses = getStageStatuses(execution);
  const inputRows = typeof quality?.input_rows === "number" ? quality.input_rows : undefined;
  const cleanRows = typeof quality?.clean_rows === "number" ? quality.clean_rows : undefined;
  const rejectedRows = typeof quality?.quarantined_rows === "number" ? quality.quarantined_rows : undefined;
  const outputRows = typeof goldProfile?.rows === "number" ? goldProfile.rows : undefined;
  const duplicateRows = typeof quality?.exact_duplicates === "number"
    ? quality.exact_duplicates
    : undefined;
  const missingValues = quality?.missing_values;
  const missingValueCount =
    typeof missingValues === "object" && missingValues !== null
      ? Object.values(missingValues).reduce(
          (total, count) =>
            total + (typeof count === "number" ? count : 0),
          0,
        )
      : undefined;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="truncate text-base font-semibold text-slate-900">{dataset.name}</h2>
          <p className="mt-1 break-all font-mono text-[11px] text-slate-400" title={dataset.dataset_id}>
            {dataset.dataset_id}
          </p>
        </div>
        <ProcessingStatusBadge record={record} />
      </div>
      <div className="grid gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-2 lg:grid-cols-4">
        <Detail label="Added" value={formatDate(dataset.uploaded_at)} />
        <Detail
          label="Current checkpoint"
          value={
            execution?.stage ??
            (execution?.status === "completed" ? "All stages complete" : "Not reported")
          }
        />
        <Detail label="Started" value={execution?.started_at ? formatDate(execution.started_at) : "Not reported"} />
        <Detail
          label={execution?.status === "failed" ? "Failed" : "Completed"}
          value={
            execution?.status === "failed" && execution.failed_at
              ? formatDate(execution.failed_at)
              : execution?.completed_at
                ? formatDate(execution.completed_at)
                : "Not reported"
          }
        />
        <Detail label="Total duration" value={elapsedTime(execution)} />
      </div>
      <div>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Pipeline stages</h3>
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
          {stages.map((stage, index) => {
            const status = stageStatuses[stage.id];
            return (
              <div key={stage.id} className="relative">
                {index > 0 && (
                  <span className="absolute -left-2 top-7 hidden h-px w-2 bg-slate-200 xl:block" />
                )}
                <div className={`h-full rounded-xl border p-3 ${stageStyle(status)}`}>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold">{stage.label}</span>
                    <StageIcon status={status} />
                  </div>
                  <p className="mt-1 text-[11px] leading-4 opacity-80">{stage.description}</p>
                  <p className="mt-3 text-[11px] font-medium">{stageStatusLabel(status)}</p>
                </div>
              </div>
            );
          })}
        </div>
        {execution?.status === "failed" && (
          <p className="mt-2 text-xs text-slate-500">
            The manifest does not identify which stage failed.
          </p>
        )}
        {execution && (
          <p className="mt-2 text-[11px] text-slate-400">
            Stage-level start and completion times are not present in the current manifest.
          </p>
        )}
      </div>
      {execution ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card className="shadow-none">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Record counts</CardTitle>
            </CardHeader>
            <CardContent className="grid grid-cols-2 gap-3 pt-2">
              <Metric
                label="Prepared rows"
                value={execution.prepared_rows ?? dataset.rows}
              />
              <Metric label="Input rows" value={inputRows} />
              <Metric label="Clean rows" value={cleanRows} />
              <Metric label="Gold rows" value={outputRows} />
              <Metric label="Rejected rows" value={rejectedRows} />
              <Metric label="Duplicate rows" value={duplicateRows} />
              <Metric label="Missing values" value={missingValueCount} />
            </CardContent>
          </Card>
          <Card className="shadow-none">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Execution result</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 pt-2 text-xs">
              <Detail label="Event ID" value={execution.event_id ?? "Not reported"} />
              {execution.error && (
                <div role="alert" className="rounded-lg bg-rose-50 px-3 py-2.5 text-rose-800">
                  {execution.error}
                </div>
              )}
              {record?.issue && (
                <div role="alert" className="rounded-lg bg-amber-50 px-3 py-2.5 text-amber-800">
                  {record.issue.message}
                </div>
              )}
              {execution.status === "completed" && (
                <Link
                  to={`/dashboard?dataset=${encodeURIComponent(dataset.dataset_id)}`}
                  className="inline-flex items-center gap-1.5 pt-1 font-semibold text-brand-600 hover:text-brand-700"
                >
                  Open BI analytics <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              )}
            </CardContent>
          </Card>
        </div>
      ) : (
        <div role={record?.issue ? "alert" : undefined} className="rounded-xl border border-dashed border-slate-200 px-4 py-5 text-sm text-slate-500">
          {record?.issue?.message ??
            "The ETL service has not returned an execution manifest for this dataset."}
        </div>
      )}
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0">
      <p className="text-[10px] uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-1 truncate text-xs font-medium capitalize text-slate-700" title={value}>{value}</p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value?: number }) {
  return (
    <div>
      <p className="text-[10px] text-slate-400">{label}</p>
      <p className="mt-1 text-sm font-semibold tabular-nums text-slate-700">
        {value === undefined ? "—" : formatNumber(value)}
      </p>
    </div>
  );
}

function elapsedTime(execution?: PipelineExecution): string {
  if (!execution?.started_at) return "Not reported";
  const endTime = execution.completed_at ?? execution.failed_at;
  if (!endTime) return "Not reported";
  const elapsedMs = Date.parse(endTime) - Date.parse(execution.started_at);
  if (!Number.isFinite(elapsedMs) || elapsedMs < 0) return "Not reported";
  const seconds = Math.floor(elapsedMs / 1000);
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  return `${minutes}m ${seconds % 60}s`;
}

export function ETLPipelinesPage() {
  const { datasets, pipelineRecords, refreshPipelineStatuses } = useDatasets();
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedId, setSelectedId] = useState(searchParams.get("dataset") ?? "");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [sortOrder, setSortOrder] = useState<"newest" | "oldest">("newest");
  const [refreshing, setRefreshing] = useState(false);

  const sortedDatasets = useMemo(
    () =>
      [...datasets].sort((left, right) => {
        const difference =
          Date.parse(right.uploaded_at) - Date.parse(left.uploaded_at);
        return sortOrder === "newest" ? difference : -difference;
      }),
    [datasets, sortOrder],
  );
  const filteredDatasets = useMemo(() => {
    const query = search.trim().toLowerCase();
    return sortedDatasets.filter((dataset) => {
      const execution = pipelineRecords[dataset.dataset_id]?.execution;
      const matchesSearch =
        !query ||
        dataset.name.toLowerCase().includes(query) ||
        dataset.dataset_id.toLowerCase().includes(query);
      const matchesStatus =
        statusFilter === "all" ||
        getStatusFilter(execution?.status) === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [pipelineRecords, search, sortedDatasets, statusFilter]);
  const selectedDataset =
    datasets.find((dataset) => dataset.dataset_id === selectedId) ??
    filteredDatasets[0];
  const records = Object.values(pipelineRecords);
  const processingCount = records.filter(
    (record) => record.execution?.status === "processing",
  ).length;
  const completedCount = records.filter(
    (record) => record.execution?.status === "completed",
  ).length;
  const failedCount = records.filter(
    (record) => record.execution?.status === "failed",
  ).length;
  const issueCount = datasets.filter(
    (dataset) => pipelineRecords[dataset.dataset_id]?.issue,
  ).length;

  useEffect(() => {
    if (selectedDataset && selectedDataset.dataset_id !== selectedId) {
      setSelectedId(selectedDataset.dataset_id);
    }
  }, [selectedDataset, selectedId]);

  useEffect(() => {
    const queryId = searchParams.get("dataset");
    if (queryId && datasets.some((dataset) => dataset.dataset_id === queryId)) {
      setSelectedId(queryId);
    }
  }, [datasets, searchParams]);

  useEffect(() => {
    void refreshPipelineStatuses();
  }, [refreshPipelineStatuses]);

  async function refresh() {
    setRefreshing(true);
    try {
      await refreshPipelineStatuses();
    } finally {
      setRefreshing(false);
    }
  }

  function selectDataset(datasetId: string) {
    setSelectedId(datasetId);
    setSearchParams({ dataset: datasetId }, { replace: true });
  }

  return (
    <>
      <PageHeader
        eyebrow="Data operations"
        title="ETL Pipelines"
        description="Monitor dataset executions across Bronze, Silver, Gold, and BI registration."
        action={
          <Button variant="outline" onClick={() => void refresh()} disabled={refreshing}>
            <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
            Refresh status
          </Button>
        }
      />
      <div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <OverviewCard label="Tracked datasets" value={datasets.length} detail="Saved in this browser" />
        <OverviewCard label="Processing" value={processingCount} detail="Backend reports active execution" />
        <OverviewCard label="Completed" value={completedCount} detail="Backend reports successful completion" />
        <OverviewCard label="Failed" value={failedCount} detail="Backend reports failed execution" />
      </div>
      {issueCount > 0 && (
        <div className="mb-5 flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <p>
            Status lookup failed for {issueCount}{" "}
            {issueCount === 1 ? "dataset" : "datasets"}. Select a dataset to see
            whether its manifest is missing, access was denied, or the ETL API
            could not be reached. Saved dataset IDs are retained.
          </p>
        </div>
      )}
      <Card className="mb-5">
        <CardHeader className="pb-3">
          <CardTitle>Pipeline path</CardTitle>
          <p className="mt-1 text-xs text-slate-500">
            Stage states below reflect the selected dataset's execution manifest.
          </p>
        </CardHeader>
        <CardContent className="grid gap-2 pt-2 sm:grid-cols-4">
          {stages.map((stage, index) => (
            <div key={stage.id} className="relative">
              {index > 0 && (
                <span className="absolute -left-2 top-8 hidden h-px w-2 bg-slate-200 sm:block" />
              )}
              <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-3.5">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
                  {index === 0 ? <Database className="h-4 w-4" /> : <GitBranch className="h-4 w-4" />}
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-800">{stage.label}</p>
                  <p className="mt-1 text-[11px] leading-4 text-slate-500">{stage.description}</p>
                </div>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.35fr)]">
        <Card className="overflow-hidden">
          <CardHeader className="gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <CardTitle>Dataset executions</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  {filteredDatasets.length} of {datasets.length} tracked
                </p>
              </div>
              <select
                aria-label="Filter by pipeline status"
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
                className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700"
              >
                <option value="all">All statuses</option>
                <option value="processing">Processing</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
                <option value="unavailable">Unavailable</option>
              </select>
            </div>
            <label className="flex items-center justify-between gap-3 text-xs text-slate-500">
              <span>Sort by upload date</span>
              <select
                aria-label="Sort executions by date"
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value as "newest" | "oldest")}
                className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700"
              >
                <option value="newest">Newest first</option>
                <option value="oldest">Oldest first</option>
              </select>
            </label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                aria-label="Search executions"
                placeholder="Search datasets..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                className="h-9 pl-9 text-xs"
              />
            </div>
          </CardHeader>
          {datasets.length === 0 ? (
            <CardContent>
              <EmptyState
                icon={<GitBranch className="h-6 w-6" />}
                title="No tracked datasets"
                description="Datasets appear here after analysis has published a prepared dataset event."
              />
            </CardContent>
          ) : filteredDatasets.length === 0 ? (
            <CardContent className="py-8 text-center text-sm text-slate-500">
              No datasets match these filters.
            </CardContent>
          ) : (
            <div className="divide-y divide-slate-100">
              {filteredDatasets.map((dataset) => {
                const record = pipelineRecords[dataset.dataset_id];
                const execution = record?.execution;
                const isSelected = selectedDataset?.dataset_id === dataset.dataset_id;
                return (
                  <button
                    key={dataset.dataset_id}
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() => selectDataset(dataset.dataset_id)}
                    className={`w-full px-4 py-4 text-left transition hover:bg-slate-50 ${
                      isSelected ? "bg-brand-50/60" : "bg-white"
                    }`}
                  >
                    <span className="flex items-start justify-between gap-3">
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-semibold text-slate-800">{dataset.name}</span>
                        <span className="mt-1 block truncate font-mono text-[10px] text-slate-400" title={dataset.dataset_id}>
                          {dataset.dataset_id}
                        </span>
                      </span>
                      <ProcessingStatusBadge record={record} />
                    </span>
                    <span className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
                      <span>{formatDate(dataset.uploaded_at)}</span>
                      <span>{formatNumber(dataset.rows)} prepared rows</span>
                      <span>{execution?.stage ?? "Stage unavailable"}</span>
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </Card>
        <Card>
          <CardContent className="p-4 sm:p-5">
            {selectedDataset ? (
              <DatasetExecutionDetails dataset={selectedDataset} />
            ) : (
              <EmptyState
                icon={<Database className="h-6 w-6" />}
                title="Select a dataset"
                description="Choose a dataset execution to inspect its latest available status and results."
              />
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}

function OverviewCard({
  label,
  value,
  detail,
}: {
  label: string;
  value: number;
  detail: string;
}) {
  return (
    <Card>
      <CardContent className="p-4">
        <p className="text-xs font-medium text-slate-500">{label}</p>
        <p className="mt-2 text-2xl font-semibold tabular-nums text-slate-900">{formatNumber(value)}</p>
        <p className="mt-1 text-[10px] text-slate-400">{detail}</p>
      </CardContent>
    </Card>
  );
}
