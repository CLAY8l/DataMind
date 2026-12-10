import {
  ArrowLeft,
  BarChart3,
  Bot,
  CircleHelp,
  Database,
  Download,
  FileSpreadsheet,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { Badge } from "../../components/ui/badge";
import { ButtonLink } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../components/ui/feedback";
import { useDatasets } from "../../contexts/DatasetContext";
import { DatasetProcessingCard } from "../../components/datasets/DatasetProcessing";
import {
  getDatasetAnalysis,
  getDatasetOverview,
} from "../../services/datasets/datasetService";
import { getApiError } from "../../services/api/errors";
import type {
  DatasetAnalysisRecord,
  DatasetOverview,
} from "../../types/datasets";
import { formatDate, formatNumber } from "../../utils/format";
import { exportExcelReport, exportPdfReport } from "../../utils/reports";

export function DatasetDetailsPage() {
  const { datasetId = "" } = useParams();
  const { findDataset, pipelineRecords } = useDatasets();
  const dataset = findDataset(datasetId);
  const [overview, setOverview] = useState<DatasetOverview | null>(null);
  const [analysis, setAnalysis] = useState<DatasetAnalysisRecord | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([getDatasetOverview(datasetId), getDatasetAnalysis(datasetId)])
      .then(([biOverview, aiAnalysis]) => {
        if (!active) return;
        setOverview(biOverview);
        setAnalysis(aiAnalysis);
      })
      .catch((reason: unknown) => {
        if (active) setError(getApiError(reason));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [datasetId]);

  async function exportDataset(format: "xlsx" | "pdf") {
    if (!overview) return;
    setExporting(true);
    setExportError("");
    try {
      const name = dataset?.name ?? datasetId;
      if (format === "xlsx") {
        await exportExcelReport(name, overview);
      } else {
        await exportPdfReport(name, overview);
      }
    } catch (reason) {
      setExportError(reason instanceof Error ? reason.message : "Report export failed.");
    } finally {
      setExporting(false);
    }
  }

  if (loading) return <LoadingState label="Loading dataset profile..." />;

  return (
    <>
      <div className="mb-6">
        <Link
          to="/datasets"
          className="inline-flex items-center gap-2 text-xs font-medium text-slate-500 hover:text-brand-600"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          All datasets
        </Link>
      </div>
      <PageHeader
        eyebrow="Dataset profile"
        title={dataset?.name ?? datasetId}
        description={dataset?.description || `Review the structure and quality of ${dataset?.name ?? datasetId}.`}
        action={
          <div className="flex flex-wrap gap-2">
            <ButtonLink
              to={`/assistant?dataset=${encodeURIComponent(datasetId)}`}
              variant="outline"
            >
              <Bot className="h-4 w-4" />
              Ask AI
            </ButtonLink>
            <ButtonLink to={`/dashboard?dataset=${encodeURIComponent(datasetId)}`}>
              <BarChart3 className="h-4 w-4" />
              Open dashboard
            </ButtonLink>
            <button
              type="button"
              disabled={exporting || !overview}
              onClick={() => void exportDataset("xlsx")}
              className="inline-flex h-10 items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <Download className="h-4 w-4" />
              Excel
            </button>
            <button
              type="button"
              disabled={exporting || !overview}
              onClick={() => void exportDataset("pdf")}
              className="inline-flex h-10 items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <Download className="h-4 w-4" />
              PDF
            </button>
          </div>
        }
      />
      {dataset && (
        <div className="mb-5">
          <DatasetProcessingCard
            dataset={dataset}
            record={pipelineRecords[dataset.dataset_id]}
          />
        </div>
      )}
      {error ? (
        <ErrorState message={error} />
      ) : overview ? (
        <>
          {exportError && (
            <div role="alert" className="mb-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {exportError}
            </div>
          )}
          <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              {
                label: "Total records",
                value: formatNumber(overview.row_count),
                icon: Database,
                detail: "Prepared rows",
              },
              {
                label: "Columns",
                value: formatNumber(overview.column_count),
                icon: FileSpreadsheet,
                detail: "Available fields",
              },
              {
                label: "Missing values",
                value: formatNumber(
                  Object.values(overview.missing_values).reduce(
                    (total, count) => total + count,
                    0,
                  ),
                ),
                icon: CircleHelp,
                detail: "Across all columns",
              },
              {
                label: "Uploaded",
                value: dataset ? formatDate(dataset.uploaded_at) : "Registered",
                icon: BarChart3,
                detail: dataset?.format ?? "CSV",
              },
            ].map((item) => (
              <Card key={item.label}>
                <CardContent className="flex items-start justify-between">
                  <div>
                    <p className="text-xs font-medium text-slate-500">{item.label}</p>
                    <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                      {item.value}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">{item.detail}</p>
                  </div>
                  <span className="rounded-xl bg-brand-50 p-2.5 text-brand-600">
                    <item.icon className="h-[18px] w-[18px]" />
                  </span>
                </CardContent>
              </Card>
            ))}
          </div>
          <div className="grid gap-5 xl:grid-cols-[1.2fr_0.8fr]">
            <Card>
              <CardHeader>
                <CardTitle>Columns and data types</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  Inferred from the registered CSV in Silo.
                </p>
              </CardHeader>
              <CardContent className="pt-4">
                {overview.columns.length === 0 ? (
                  <EmptyState
                    icon={<FileSpreadsheet className="h-5 w-5" />}
                    title="No columns available"
                    description="The BI Service did not return a column profile."
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[460px]">
                      <thead>
                        <tr className="border-b border-slate-100 text-left text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                          <th className="pb-3">Column</th>
                          <th className="pb-3">Type</th>
                          <th className="pb-3 text-right">Missing</th>
                          <th className="pb-3 text-right">Completeness</th>
                        </tr>
                      </thead>
                      <tbody>
                        {overview.columns.map((column) => {
                          const missingPercent = overview.row_count
                            ? (column.missing_values / overview.row_count) * 100
                            : 0;
                          return (
                            <tr
                              key={column.name}
                              className="border-b border-slate-50 last:border-0"
                            >
                              <td className="py-3 text-sm font-medium text-slate-800">
                                {column.name}
                              </td>
                              <td className="py-3">
                                <Badge className="bg-violet-50 text-violet-700">
                                  {column.dtype}
                                </Badge>
                              </td>
                              <td className="py-3 text-right text-sm tabular-nums text-slate-600">
                                {formatNumber(column.missing_values)}
                              </td>
                              <td className="py-3 text-right text-sm tabular-nums text-slate-600">
                                {formatNumber(100 - missingPercent)}%
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Numeric statistics</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  Summary statistics returned by the BI Service.
                </p>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                {Object.entries(overview.numeric_statistics).length === 0 ? (
                  <EmptyState
                    icon={<BarChart3 className="h-5 w-5" />}
                    title="No numeric columns"
                    description="This dataset has no fields with numeric values."
                  />
                ) : (
                  Object.entries(overview.numeric_statistics).map(
                    ([column, stats]) => (
                      <div
                        key={column}
                        className="rounded-xl border border-slate-100 p-4"
                      >
                        <div className="mb-3 flex items-center justify-between">
                          <h3 className="text-sm font-semibold text-slate-800">
                            {column}
                          </h3>
                          <Badge>{formatNumber(stats.count)} values</Badge>
                        </div>
                        <div className="grid grid-cols-2 gap-y-3 text-xs">
                          {[
                            ["Sum", stats.sum],
                            ["Average", stats.mean],
                            ["Minimum", stats.minimum],
                            ["Maximum", stats.maximum],
                            ["Std. deviation", stats.standard_deviation],
                          ].map(([label, value]) => (
                            <div key={String(label)}>
                              <p className="text-slate-400">{label}</p>
                              <p className="mt-1 font-semibold tabular-nums text-slate-700">
                                {formatNumber(value as number | null)}
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    ),
                  )
                )}
              </CardContent>
            </Card>
          </div>
          <Card className="mt-5">
            <CardHeader>
              <CardTitle>Dataset metadata</CardTitle>
              <p className="mt-1 text-xs text-slate-500">
                Registration details provided by the BI Service.
              </p>
            </CardHeader>
            <CardContent className="grid gap-4 pt-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["Dataset ID", overview.dataset_id],
                [
                  "Storage provider",
                  String(
                    (overview.metadata.storage as Record<string, unknown> | undefined)
                      ?.provider ?? "MinIO-compatible Silo",
                  ),
                ],
                [
                  "Registered at",
                  String(overview.metadata.registered_at ?? "Not provided"),
                ],
                [
                  "Source",
                  String(
                    (overview.metadata.metadata as Record<string, unknown> | undefined)
                      ?.source ?? "Not provided",
                  ),
                ],
              ].map(([label, value]) => (
                <div key={label} className="min-w-0">
                  <p className="text-xs text-slate-400">{label}</p>
                  <p className="mt-1 truncate text-sm font-medium text-slate-700">
                    {value}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>
          {analysis?.analysis_result?.recommended_kpis?.length ? (
            <Card className="mt-5">
              <CardHeader>
                <CardTitle>AI-recommended KPIs</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  Recommendations from the AI Assistant analysis.
                </p>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {analysis.analysis_result.recommended_kpis.map((kpi, index) => (
                  <Badge key={index} className="bg-violet-50 px-3 py-1.5 text-violet-700">
                    {typeof kpi === "string"
                      ? kpi
                      : JSON.stringify(kpi)}
                  </Badge>
                ))}
              </CardContent>
            </Card>
          ) : null}
        </>
      ) : null}
    </>
  );
}
