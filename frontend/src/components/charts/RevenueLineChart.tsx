import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DatasetReport } from "../../types/datasets";
import { formatNumber } from "../../utils/format";
import { ChartCard } from "./ChartCard";

export function RevenueLineChart({
  title = "Monthly trends",
  rows,
  metricNames,
}: {
  title?: string;
  rows: Array<Record<string, string | number | null>>;
  metricNames: string[];
}) {
  if (!rows.length || !metricNames.length) {
    return (
      <ChartCard title={title} description="Returned by the BI Service">
        <div className="flex h-full items-center justify-center text-sm text-slate-400">
          No trend values available.
        </div>
      </ChartCard>
    );
  }
  return (
    <ChartCard title={title} description="Values calculated from your dataset">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="#eef1f6" vertical={false} />
          <XAxis
            dataKey="period"
            tickLine={false}
            axisLine={false}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            minTickGap={20}
          />
          <YAxis
            tickLine={false}
            axisLine={false}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickFormatter={(value: number) => formatNumber(value)}
          />
          <Tooltip
            contentStyle={{
              borderRadius: 12,
              border: "1px solid #e2e8f0",
              boxShadow: "0 8px 24px rgba(15, 23, 42, .08)",
              fontSize: 12,
            }}
            formatter={(value) => formatNumber(Number(value))}
          />
          {metricNames.slice(0, 3).map((metric, index) => (
            <Line
              key={metric}
              type="monotone"
              dataKey={metric}
              name={metric}
              stroke={["#4b7df8", "#8b5cf6", "#14b8a6"][index]}
              strokeWidth={2.5}
              dot={{ r: 3, strokeWidth: 2, fill: "#fff" }}
              activeDot={{ r: 5 }}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function ReportTrend({
  report,
}: {
  report: DatasetReport | null;
}) {
  const trend = report?.trends[0];
  if (!trend) {
    return (
      <RevenueLineChart title="Dataset trends" rows={[]} metricNames={[]} />
    );
  }
  return (
    <RevenueLineChart
      title={`${trend.interval[0]?.toUpperCase()}${trend.interval.slice(1)} trends`}
      rows={trend.results}
      metricNames={Object.keys(trend.metric_columns)}
    />
  );
}
