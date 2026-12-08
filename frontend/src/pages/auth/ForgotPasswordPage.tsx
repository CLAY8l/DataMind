import { ArrowLeft, Mail } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Button } from "../../components/ui/button";
import { Field } from "../../components/ui/field";
import { Input } from "../../components/ui/input";
import { getApiError } from "../../services/api/errors";
import { authService } from "../../services/auth/authService";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await authService.requestPasswordReset(email);
      setSent(true);
    } catch (reason) {
      setError(getApiError(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="mb-7 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <Mail className="h-5 w-5" />
      </div>
      <h1 className="text-[28px] font-bold tracking-tight text-slate-950">
        {sent ? "Check your inbox" : "Reset your password"}
      </h1>
      <p className="mt-2 text-sm leading-6 text-slate-500">
        {sent
          ? "If an account exists for that email, reset instructions are on the way."
          : "Enter your account email and we’ll send you a password reset link."}
      </p>
      {!sent && (
        <form className="mt-7 space-y-5" onSubmit={submit}>
          <Field label="Email address" htmlFor="email">
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="you@company.com"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </Field>
          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3.5 py-3 text-sm text-rose-700">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? "Sending..." : "Send reset link"}
          </Button>
        </form>
      )}
      <Link
        to="/login"
        className="mt-7 inline-flex items-center gap-2 text-sm font-semibold text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to sign in
      </Link>
    </>
  );
}
