import type { LucideIcon } from "lucide-react";
import { Card, CardContent } from "../ui/card";
import { formatNumber } from "../../utils/format";

export function KpiCard({
  label,
  value,
  detail,
  icon: Icon,
  accent = "blue",
}: {
  label: string;
  value: number | null;
  detail: string;
  icon: LucideIcon;
  accent?: "blue" | "violet" | "green" | "amber";
}) {
  const palettes = {
    blue: "bg-blue-50 text-blue-600",
    violet: "bg-violet-50 text-violet-600",
    green: "bg-emerald-50 text-emerald-600",
    amber: "bg-amber-50 text-amber-600",
  };
  return (
    <Card>
      <CardContent className="flex items-start justify-between">
        <div className="min-w-0">
          <p className="text-xs font-medium text-slate-500">{label}</p>
          <p className="mt-2 truncate text-2xl font-bold tracking-tight text-slate-900">
            {formatNumber(value)}
          </p>
          <p className="mt-1 text-xs text-slate-400">{detail}</p>
        </div>
        <span className={`rounded-xl p-2.5 ${palettes[accent]}`}>
          <Icon className="h-[18px] w-[18px]" />
        </span>
      </CardContent>
    </Card>
  );
}
