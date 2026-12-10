import { ArrowUpRight, Database, FileSpreadsheet } from "lucide-react";
import { Link } from "react-router-dom";
import { useDatasets } from "../../contexts/DatasetContext";
import type { DatasetSummary } from "../../types/datasets";
import { formatDate, formatNumber } from "../../utils/format";
import { Badge } from "../ui/badge";
import { ProcessingStatusBadge } from "./DatasetProcessing";

export function DatasetTable({
  datasets,
}: {
  datasets: DatasetSummary[];
}) {
  const { pipelineRecords } = useDatasets();
  return (
    <>
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full min-w-[780px]">
          <thead>
            <tr className="border-b border-slate-100 text-left text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              <th className="px-5 py-3.5">Dataset</th>
              <th className="px-4 py-3.5">Format</th>
              <th className="px-4 py-3.5 text-right">Rows</th>
              <th className="px-4 py-3.5 text-right">Columns</th>
              <th className="px-4 py-3.5">Uploaded</th>
              <th className="px-4 py-3.5">Processing</th>
              <th className="px-4 py-3.5" />
            </tr>
          </thead>
          <tbody>
            {datasets.map((dataset) => (
              <tr
                key={dataset.dataset_id}
                className="border-b border-slate-50 last:border-0 hover:bg-slate-50/70"
              >
                <td className="px-5 py-4">
                  <Link
                    to={`/datasets/${encodeURIComponent(dataset.dataset_id)}`}
                    className="flex items-center gap-3"
                  >
                    <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                      <FileSpreadsheet className="h-[18px] w-[18px]" />
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-semibold text-slate-800">
                        {dataset.name}
                      </span>
                      <span className="block max-w-[220px] truncate text-xs text-slate-400">
                        {dataset.description || dataset.dataset_id}
                      </span>
                    </span>
                  </Link>
                </td>
                <td className="px-4 py-4">
                  <Badge className="bg-slate-100 text-slate-600">
                    {dataset.format}
                  </Badge>
                </td>
                <td className="px-4 py-4 text-right text-sm tabular-nums text-slate-600">
                  {formatNumber(dataset.rows)}
                </td>
                <td className="px-4 py-4 text-right text-sm tabular-nums text-slate-600">
                  {formatNumber(dataset.columns)}
                </td>
                <td className="px-4 py-4 text-sm text-slate-500">
                  {formatDate(dataset.uploaded_at)}
                </td>
                <td className="px-4 py-4">
                  <ProcessingStatusBadge record={pipelineRecords[dataset.dataset_id]} />
                </td>
                <td className="px-4 py-4 text-right">
                  <Link
                    to={`/datasets/${encodeURIComponent(dataset.dataset_id)}`}
                    aria-label={`Open ${dataset.name}`}
                    className="inline-flex rounded-lg p-2 text-slate-400 hover:bg-brand-50 hover:text-brand-600"
                  >
                    <ArrowUpRight className="h-4 w-4" />
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="space-y-3 p-4 md:hidden">
        {datasets.map((dataset) => (
          <Link
            key={dataset.dataset_id}
            to={`/datasets/${encodeURIComponent(dataset.dataset_id)}`}
            className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 p-3.5"
          >
            <span className="flex min-w-0 items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                <FileSpreadsheet className="h-[18px] w-[18px]" />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-semibold text-slate-800">
                  {dataset.name}
                </span>
                <span className="mt-1 block text-xs text-slate-500">
                  {formatNumber(dataset.rows)} rows · {dataset.format}
                </span>
                <span className="mt-2 block">
                  <ProcessingStatusBadge record={pipelineRecords[dataset.dataset_id]} />
                </span>
              </span>
            </span>
            <ArrowUpRight className="h-4 w-4 shrink-0 text-slate-400" />
          </Link>
        ))}
      </div>
      {datasets.length === 0 && (
        <div className="px-5 py-4 text-sm text-slate-500">
          <Database className="mr-2 inline h-4 w-4" />
          No datasets match your search.
        </div>
      )}
    </>
  );
}
