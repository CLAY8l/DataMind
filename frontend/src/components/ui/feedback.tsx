import { AlertCircle, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
      <LoaderCircle className="h-4 w-4 animate-spin text-brand-600" />
      {label}
    </div>
  );
}

export function ErrorState({
  message,
  action,
}: {
  message: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-rose-100 bg-rose-50/60 px-5 py-8 text-center">
      <AlertCircle className="h-5 w-5 text-rose-600" />
      <p className="max-w-xl text-sm text-rose-800">{message}</p>
      {action}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      <div className="mb-4 rounded-2xl bg-brand-50 p-3 text-brand-600">
        {icon}
      </div>
      <h3 className="font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 max-w-md text-sm leading-6 text-slate-500">
        {description}
      </p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function Toast({
  children,
  tone = "success",
}: {
  children: ReactNode;
  tone?: "success" | "error";
}) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={`fixed bottom-5 right-5 z-50 max-w-md rounded-xl px-4 py-3 text-sm font-medium text-white shadow-lg ${
        tone === "error" ? "bg-rose-700" : "bg-slate-900"
      }`}
    >
      {children}
    </div>
  );
}
