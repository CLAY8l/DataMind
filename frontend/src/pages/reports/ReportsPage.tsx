import { Download, FileChartColumn, FileSpreadsheet, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CategoryBarChart, CategoryPieChart } from "../../components/charts/CategoryCharts";
import { ReportTrend } from "../../components/charts/RevenueLineChart";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/feedback";
import { useDatasets } from "../../contexts/DatasetContext";
import { getApiError } from "../../services/api/errors";
import { getDatasetReport } from "../../services/datasets/datasetService";
import type { DatasetReport } from "../../types/datasets";
import { formatNumber } from "../../utils/format";

export function ReportsPage() {
  const { datasets } = useDatasets();
  const [searchParams] = useSearchParams();
  const [datasetId, setDatasetId] = useState(searchParams.get("dataset") ?? "");
  const [report, setReport] = useState<DatasetReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (!datasets.length) {
      setDatasetId("");
      return;
    }
    if (!datasets.some((dataset) => dataset.dataset_id === datasetId)) {
      setDatasetId(datasets[0].dataset_id);
    }
  }, [datasets, datasetId]);

  useEffect(() => {
    let active = true;
    if (!datasetId) {
      setReport(null);
      return;
    }
    setLoading(true);
    setError("");
    getDatasetReport(datasetId)
      .then((value) => {
        if (active) setReport(value);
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
  }, [datasetId, reloadKey]);

  function downloadReport() {
    if (!report) return;
    const file = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(file);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `datamind-report-${datasetId}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <PageHeader
        eyebrow="Insights"
        title="Reports"
        description="Review the generated statistical summary, categorical distributions, and trends from the BI Service."
        action={
          datasets.length > 0 ? (
            <div className="flex gap-2">
              <select
                aria-label="Select report dataset"
                value={datasetId}
                onChange={(event) => setDatasetId(event.target.value)}
                className="h-10 max-w-48 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700"
              >
                {datasets.map((dataset) => (
                  <option key={dataset.dataset_id} value={dataset.dataset_id}>
                    {dataset.name}
                  </option>
                ))}
              </select>
              <Button variant="outline" disabled={!report} onClick={downloadReport}>
                <Download className="h-4 w-4" />
                Export JSON
              </Button>
            </div>
          ) : undefined
        }
      />
      {datasets.length === 0 ? (
        <Card>
          <CardContent>
            <EmptyState
              icon={<FileChartColumn className="h-6 w-6" />}
              title="No reports to show"
              description="Upload and register a dataset first. Reports are generated on demand from the BI Service."
            />
          </CardContent>
        </Card>
      ) : loading ? (
        <LoadingState label="Generating report from BI Service..." />
      ) : error ? (
        <ErrorState
          message={error}
          action={
            <Button variant="outline" onClick={() => setReloadKey((value) => value + 1)}>
              <RefreshCw className="h-4 w-4" />
              Retry
            </Button>
          }
        />
      ) : report ? (
        <>
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-blue-100 bg-blue-50/60 px-4 py-3">
            <div className="flex items-center gap-3">
              <span className="rounded-lg bg-white p-2 text-brand-600">
                <FileSpreadsheet className="h-4 w-4" />
              </span>
              <div>
                <p className="text-sm font-semibold text-slate-800">
                  {datasets.find((dataset) => dataset.dataset_id === datasetId)?.name ?? datasetId}
                </p>
                <p className="text-xs text-slate-500">
                  {formatNumber(report.row_count)} rows · {report.column_count} columns
                </p>
              </div>
            </div>
            <span className="rounded-full bg-white px-3 py-1 text-[11px] font-medium text-slate-500">
              Generated from live BI Service response
            </span>
          </div>
          <div className="grid gap-5 xl:grid-cols-2">
            <CategoryBarChart report={report} />
            <CategoryPieChart report={report} />
            <ReportTrend report={report} />
            <Card>
              <CardHeader>
                <CardTitle>Statistical summary</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  Numeric summaries returned by the BI report endpoint.
                </p>
              </CardHeader>
              <CardContent className="max-h-[300px] space-y-3 overflow-y-auto pt-4">
                {report.kpis.length ? (
                  report.kpis.map((kpi, index) => (
                    <div
                      key={`${kpi.name}-${index}`}
                      className="flex items-center justify-between gap-3 border-b border-slate-100 pb-3 last:border-0"
                    >
                      <div>
                        <p className="text-sm font-medium text-slate-700">
                          {kpi.name.replace(/_/g, " ")}
                        </p>
                        <p className="text-xs text-slate-400">{kpi.operation}</p>
                      </div>
                      <p className="text-sm font-semibold tabular-nums text-slate-900">
                        {formatNumber(kpi.value)}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="py-8 text-center text-sm text-slate-400">
                    No numeric summary is available.
                  </p>
                )}
              </CardContent>
            </Card>
          </div>
          {report.trends.length > 0 && (
            <Card className="mt-5">
              <CardHeader>
                <CardTitle>Trend summaries</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  The report includes monthly trends for detected date fields.
                </p>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                {report.trends.map((trend) => (
                  <div key={trend.date_column} className="rounded-xl border border-slate-100 p-4">
                    <h3 className="mb-3 text-sm font-semibold text-slate-800">
                      {trend.date_column} · {trend.interval}
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[400px] text-left text-xs">
                        <thead className="text-slate-400">
                          <tr>
                            {Object.keys(trend.results[0] ?? {}).map((key) => (
                              <th key={key} className="pb-2 font-semibold">{key}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {trend.results.map((row, index) => (
                            <tr key={index} className="border-t border-slate-100">
                              {Object.keys(trend.results[0] ?? {}).map((key) => (
                                <td key={key} className="py-2 text-slate-600">
                                  {String(row[key] ?? "—")}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </>
      ) : null}
    </>
  );
}
