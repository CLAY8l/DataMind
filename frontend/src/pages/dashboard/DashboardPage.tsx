import { BarChart3, CalendarDays, Database, Download, RefreshCw, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CategoryBarChart, CategoryPieChart } from "../../components/charts/CategoryCharts";
import { RevenueLineChart } from "../../components/charts/RevenueLineChart";
import { PageHeader } from "../../components/layout/PageHeader";
import { KpiCard } from "../../components/dashboard/KpiCard";
import { Button } from "../../components/ui/button";
import { Card, CardContent } from "../../components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/feedback";
import { useDatasets } from "../../contexts/DatasetContext";
import { getApiError } from "../../services/api/errors";
import {
  getDatasetOverview,
  getDatasetReport,
  getDatasetTrends,
} from "../../services/datasets/datasetService";
import type { DatasetOverview, DatasetReport } from "../../types/datasets";
import { exportExcelReport, exportPdfReport } from "../../utils/reports";

type Interval = "daily" | "weekly" | "monthly" | "yearly";

export function DashboardPage() {
  const { datasets } = useDatasets();
  const [searchParams] = useSearchParams();
  const [datasetId, setDatasetId] = useState(searchParams.get("dataset") ?? "");
  const [report, setReport] = useState<DatasetReport | null>(null);
  const [overview, setOverview] = useState<DatasetOverview | null>(null);
  const [trendRows, setTrendRows] = useState<
    Array<Record<string, string | number | null>>
  >([]);
  const [interval, setInterval] = useState<Interval>("monthly");
  const [dateColumn, setDateColumn] = useState("");
  const [metricColumn, setMetricColumn] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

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
      setOverview(null);
      setTrendRows([]);
      return;
    }
    setLoading(true);
    setError("");
    Promise.all([getDatasetReport(datasetId), getDatasetOverview(datasetId)])
      .then(([nextReport, nextOverview]) => {
        if (!active) return;
        setReport(nextReport);
        setOverview(nextOverview);
        const dateCandidate = nextOverview.columns.find((column) =>
          /date|time|timestamp/i.test(`${column.name} ${column.dtype}`),
        )?.name;
        const numericCandidate = Object.keys(nextOverview.numeric_statistics)[0];
        setDateColumn(dateCandidate ?? "");
        setMetricColumn(numericCandidate ?? "");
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

  useEffect(() => {
    let active = true;
    if (!datasetId || !dateColumn || !metricColumn) {
      setTrendRows([]);
      return;
    }
    getDatasetTrends(datasetId, dateColumn, interval, [metricColumn])
      .then((response) => {
        if (active) setTrendRows(response.results);
      })
      .catch((reason: unknown) => {
        if (active) setError(getApiError(reason));
      });
    return () => {
      active = false;
    };
  }, [datasetId, dateColumn, interval, metricColumn]);

  async function exportDashboard(format: "xlsx" | "pdf") {
    if (!overview || !report) return;
    setExporting(true);
    setExportError("");
    try {
      const name =
        datasets.find((dataset) => dataset.dataset_id === datasetId)?.name ??
        datasetId;
      if (format === "xlsx") {
        await exportExcelReport(name, overview, report);
      } else {
        await exportPdfReport(name, overview, report);
      }
    } catch (reason) {
      setExportError(reason instanceof Error ? reason.message : "Report export failed.");
    } finally {
      setExporting(false);
    }
  }

  const dateColumns = useMemo(
    () =>
      overview?.columns
        .filter((column) => /date|time|timestamp/i.test(`${column.name} ${column.dtype}`))
        .map((column) => column.name) ?? [],
    [overview],
  );
  const numericColumns = Object.keys(overview?.numeric_statistics ?? {});
  const filteredTrendRows = trendRows.filter((row) => {
    const period = String(row.period ?? "");
    return (!fromDate || period >= fromDate) && (!toDate || period <= toDate);
  });

  return (
    <>
      <PageHeader
        eyebrow="Business intelligence"
        title="BI Dashboard"
        description="Explore KPIs, category breakdowns, and time trends calculated from your registered datasets."
        action={
          datasets.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              <div className="relative min-w-48">
                <Database className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <select
                  aria-label="Select dashboard dataset"
                  value={datasetId}
                  onChange={(event) => setDatasetId(event.target.value)}
                  className="h-10 w-full appearance-none rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  {datasets.map((dataset) => (
                    <option key={dataset.dataset_id} value={dataset.dataset_id}>
                      {dataset.name}
                    </option>
                  ))}
                </select>
              </div>
              <Button
                variant="outline"
                disabled={!report || exporting}
                onClick={() => void exportDashboard("xlsx")}
              >
                <Download className="h-4 w-4" />
                Excel
              </Button>
              <Button
                variant="outline"
                disabled={!report || exporting}
                onClick={() => void exportDashboard("pdf")}
              >
                <Download className="h-4 w-4" />
                PDF
              </Button>
            </div>
          ) : undefined
        }
      />
      {datasets.length === 0 ? (
        <Card>
          <CardContent>
            <EmptyState
              icon={<BarChart3 className="h-6 w-6" />}
              title="Your dashboard is waiting for data"
              description="Upload a dataset and register it with the BI Service to display real KPIs and charts."
            />
          </CardContent>
        </Card>
      ) : loading ? (
        <LoadingState label="Loading BI report..." />
      ) : error && !report ? (
        <ErrorState
          message={error}
          action={
            <Button
              variant="outline"
              onClick={() => setReloadKey((value) => value + 1)}
            >
              <RefreshCw className="h-4 w-4" />
              Retry
            </Button>
          }
        />
      ) : report ? (
        <>
          {exportError && (
            <div role="alert" className="mb-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {exportError}
            </div>
          )}
          {error && (
            <div role="alert" className="mb-4 rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800">
              Trend request failed: {error}
            </div>
          )}
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              Live values from BI Service
            </div>
            <p className="text-xs text-slate-400">
              {report.row_count.toLocaleString()} rows · {report.column_count} columns
            </p>
          </div>
          {report.kpis.length > 0 ? (
            <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {report.kpis.slice(0, 4).map((kpi, index) => {
                const icons = [TrendingUp, BarChart3, Database, CalendarDays];
                const accents = ["blue", "violet", "green", "amber"] as const;
                return (
                  <KpiCard
                    key={`${kpi.name}-${index}`}
                    label={kpi.name.replace(/_/g, " ")}
                    value={kpi.value}
                    detail={`${kpi.operation} · calculated by BI Service`}
                    icon={icons[index % icons.length]}
                    accent={accents[index % accents.length]}
                  />
                );
              })}
            </div>
          ) : (
            <Card className="mb-5">
              <CardContent className="py-2">
                <EmptyState
                  icon={<TrendingUp className="h-6 w-6" />}
                  title="No numeric KPIs found"
                  description="The report contains no numeric columns to summarize."
                />
              </CardContent>
            </Card>
          )}
          <div className="mb-5 grid gap-5 xl:grid-cols-2">
            <CategoryBarChart report={report} />
            <CategoryPieChart report={report} />
          </div>
          <Card className="mb-5">
            <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <div className="mb-1 flex items-center gap-2 text-sm font-semibold text-slate-800">
                  <CalendarDays className="h-4 w-4 text-brand-600" />
                  Trend filters
                </div>
                <p className="text-xs text-slate-500">
                  Change granularity, date field, metric, or visible date range.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <select
                  aria-label="Trend interval"
                  value={interval}
                  onChange={(event) => setInterval(event.target.value as Interval)}
                  className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-xs text-slate-700"
                >
                  {(["daily", "weekly", "monthly", "yearly"] as const).map((option) => (
                    <option key={option} value={option}>
                      {option[0].toUpperCase() + option.slice(1)}
                    </option>
                  ))}
                </select>
                {dateColumns.length > 0 && (
                  <select
                    aria-label="Trend date column"
                    value={dateColumn}
                    onChange={(event) => setDateColumn(event.target.value)}
                    className="h-9 max-w-40 rounded-lg border border-slate-200 bg-white px-3 text-xs text-slate-700"
                  >
                    {dateColumns.map((column) => (
                      <option key={column} value={column}>
                        {column}
                      </option>
                    ))}
                  </select>
                )}
                {numericColumns.length > 0 && (
                  <select
                    aria-label="Trend metric"
                    value={metricColumn}
                    onChange={(event) => setMetricColumn(event.target.value)}
                    className="h-9 max-w-40 rounded-lg border border-slate-200 bg-white px-3 text-xs text-slate-700"
                  >
                    {numericColumns.map((column) => (
                      <option key={column} value={column}>
                        {column}
                      </option>
                    ))}
                  </select>
                )}
                <input
                  aria-label="Start date"
                  type="date"
                  value={fromDate}
                  onChange={(event) => setFromDate(event.target.value)}
                  className="h-9 w-[132px] rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-600"
                />
                <input
                  aria-label="End date"
                  type="date"
                  value={toDate}
                  onChange={(event) => setToDate(event.target.value)}
                  className="h-9 w-[132px] rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-600"
                />
              </div>
            </CardContent>
          </Card>
          <RevenueLineChart
            title={`${metricColumn || "Dataset"} over time`}
            rows={filteredTrendRows}
            metricNames={metricColumn ? [`metric_1`] : []}
          />
          <p className="mt-4 text-[11px] leading-5 text-slate-400">
            Date-range controls filter the returned trend periods in this view.
            The BI API currently supports interval aggregation, but not server-side
            date filtering.
          </p>
        </>
      ) : null}
    </>
  );
}
