import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ToolResult } from "../../types/assistant";

function extractRows(result: unknown): Array<Record<string, unknown>> | null {
  let value = result;
  if (typeof value === "string") {
    try {
      value = JSON.parse(value) as unknown;
    } catch {
      return null;
    }
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    const record = value as Record<string, unknown>;
    if (Array.isArray(record.results)) value = record.results;
    else if (Array.isArray(record.data)) value = record.data;
  }
  if (!Array.isArray(value) || !value.length) return null;
  if (value.some((item) => !item || typeof item !== "object" || Array.isArray(item))) {
    return null;
  }
  return value as Array<Record<string, unknown>>;
}

function Artifact({ result }: { result: ToolResult }) {
  const rows = extractRows(result.result);
  if (!rows) {
    return (
      <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-slate-50 p-3 text-[11px] leading-5 text-slate-600">
        {typeof result.result === "string"
          ? result.result
          : JSON.stringify(result.result, null, 2)}
      </pre>
    );
  }
  const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))].slice(0, 7);
  const numericColumn = columns.find((column) =>
    rows.some((row) => typeof row[column] === "number"),
  );
  const labelColumn = columns.find((column) => column !== numericColumn);
  const chartRows =
    numericColumn && labelColumn
      ? rows
          .filter(
            (row) =>
              typeof row[numericColumn] === "number" &&
              (typeof row[labelColumn] === "string" ||
                typeof row[labelColumn] === "number"),
          )
          .slice(0, 12)
          .map((row) => ({
            label: String(row[labelColumn]),
            value: row[numericColumn] as number,
          }))
      : [];
  return (
    <div className="mt-2 space-y-3">
      {chartRows.length > 1 && (
        <div className="h-48 rounded-lg bg-white p-2">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartRows} margin={{ left: -20, right: 4, bottom: 24 }}>
              <CartesianGrid stroke="#eef1f6" vertical={false} />
              <XAxis dataKey="label" tick={{ fontSize: 10, fill: "#64748b" }} angle={-15} textAnchor="end" />
              <YAxis tick={{ fontSize: 10, fill: "#64748b" }} />
              <Tooltip />
              <Bar dataKey="value" name={numericColumn} fill="#4b7df8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full min-w-[400px] text-left text-xs">
          <thead className="bg-slate-50 text-slate-500">
            <tr>{columns.map((column) => <th key={column} className="px-3 py-2 font-semibold">{column}</th>)}</tr>
          </thead>
          <tbody>
            {rows.slice(0, 12).map((row, index) => (
              <tr key={index} className="border-t border-slate-100">
                {columns.map((column) => (
                  <td key={column} className="px-3 py-2 text-slate-700">
                    {typeof row[column] === "object"
                      ? JSON.stringify(row[column])
                      : String(row[column] ?? "—")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AssistantArtifacts({ results }: { results: ToolResult[] }) {
  if (!results.length) return null;
  return (
    <div className="mt-4 space-y-3">
      {results.map((result, index) => (
        <details key={`${result.tool}-${index}`} className="rounded-xl border border-slate-200 bg-slate-50/80 p-3">
          <summary className="cursor-pointer text-xs font-semibold text-slate-600">
            Analysis result · {result.tool}
          </summary>
          <Artifact result={result} />
        </details>
      ))}
    </div>
  );
}
