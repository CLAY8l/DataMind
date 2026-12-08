import {
  Bar,
  BarChart,
  Cell,
  CartesianGrid,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DatasetReport } from "../../types/datasets";
import { ChartCard } from "./ChartCard";

const colors = ["#4b7df8", "#8b5cf6", "#14b8a6", "#f59e0b", "#f472b6"];

function unavailable(title: string) {
  return (
    <ChartCard title={title} description="Returned by the BI Service">
      <div className="flex h-full items-center justify-center text-sm text-slate-400">
        No category distributions available.
      </div>
    </ChartCard>
  );
}

export function CategoryBarChart({ report }: { report: DatasetReport | null }) {
  const dimension = report?.aggregations[0];
  if (!dimension?.top_values.length) return unavailable("Top categories");
  const values = dimension.top_values.map((item) => ({
    label: String(item.value ?? "Missing"),
    count: item.count,
  }));
  return (
    <ChartCard
      title={`Top ${dimension.column}`}
      description="Most frequent values from the report"
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={values} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
          <CartesianGrid stroke="#eef1f6" vertical={false} />
          <XAxis
            dataKey="label"
            tickLine={false}
            axisLine={false}
            tick={{ fill: "#94a3b8", fontSize: 10 }}
            interval={0}
            angle={-12}
            textAnchor="end"
            height={54}
          />
          <YAxis
            tickLine={false}
            axisLine={false}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
          />
          <Tooltip
            contentStyle={{ borderRadius: 12, border: "1px solid #e2e8f0", fontSize: 12 }}
          />
          <Bar dataKey="count" name="Records" fill="#4b7df8" radius={[5, 5, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function CategoryPieChart({ report }: { report: DatasetReport | null }) {
  const dimension = report?.aggregations[0];
  if (!dimension?.top_values.length) return unavailable("Category share");
  const data = dimension.top_values.slice(0, 5).map((item) => ({
    name: String(item.value ?? "Missing"),
    value: item.count,
  }));
  return (
    <ChartCard title={`${dimension.column} distribution`} description="Top values in this dataset">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            innerRadius={62}
            outerRadius={100}
            paddingAngle={3}
          >
            {data.map((item, index) => (
              <Cell key={item.name} fill={colors[index % colors.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{ borderRadius: 12, border: "1px solid #e2e8f0", fontSize: 12 }}
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="-mt-2 flex flex-wrap justify-center gap-x-3 gap-y-1">
        {data.map((item, index) => (
          <span key={item.name} className="flex items-center gap-1 text-[10px] text-slate-500">
            <span className="h-2 w-2 rounded-full" style={{ background: colors[index] }} />
            {item.name}
          </span>
        ))}
      </div>
    </ChartCard>
  );
}
