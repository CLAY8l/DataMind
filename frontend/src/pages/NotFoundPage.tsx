import { ArrowLeft } from "lucide-react";
import { ButtonLink } from "../components/ui/button";

export function NotFoundPage() {
  return (
    <div className="flex min-h-[65vh] flex-col items-center justify-center text-center">
      <p className="text-sm font-semibold text-brand-600">404</p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
        Page not found
      </h1>
      <p className="mt-2 text-sm text-slate-500">
        That page isn’t part of this workspace.
      </p>
      <ButtonLink to="/" className="mt-6">
        <ArrowLeft className="h-4 w-4" />
        Back to overview
      </ButtonLink>
    </div>
  );
}
