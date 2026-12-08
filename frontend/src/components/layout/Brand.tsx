import { Activity } from "lucide-react";
import { Link } from "react-router-dom";

export function Brand({ inverse = false }: { inverse?: boolean }) {
  return (
    <Link to="/" className="inline-flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-400 to-violet-500 text-white shadow-lg shadow-blue-900/20">
        <Activity className="h-5 w-5" strokeWidth={2.5} />
      </span>
      <span
        className={`text-lg font-bold tracking-tight ${
          inverse ? "text-white" : "text-slate-900"
        }`}
      >
        Data<span className="text-brand-500">Mind</span>
      </span>
    </Link>
  );
}
