import { ArrowRight, KeyRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { Button, ButtonLink } from "../../components/ui/button";
import { Field } from "../../components/ui/field";
import { Input } from "../../components/ui/input";
import { getApiError } from "../../services/api/errors";
import { authService } from "../../services/auth/authService";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [complete, setComplete] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!token) {
      setError("This reset link is incomplete. Request a new one.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (password.length < 12 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 12 characters with at least one letter and one number.");
      return;
    }
    setBusy(true);
    try {
      await authService.resetPassword(token, password);
      setComplete(true);
    } catch (reason) {
      setError(getApiError(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="mb-7 flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-50 text-violet-600">
        <KeyRound className="h-5 w-5" />
      </div>
      <h1 className="text-[28px] font-bold tracking-tight text-slate-950">
        {complete ? "Password updated" : "Choose a new password"}
      </h1>
      <p className="mt-2 text-sm leading-6 text-slate-500">
        {complete
          ? "Your password has been changed. Sign in with your new password."
          : "Create a strong password for your DataMind account."}
      </p>
      {!complete && (
        <form className="mt-7 space-y-5" onSubmit={submit}>
          <Field
            label="New password"
            htmlFor="password"
            hint="At least 12 characters, including a letter and a number."
          >
            <Input
              id="password"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </Field>
          <Field label="Confirm new password" htmlFor="confirm-password">
            <Input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
            />
          </Field>
          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3.5 py-3 text-sm text-rose-700">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? "Updating..." : "Update password"}
            {!busy && <ArrowRight className="h-4 w-4" />}
          </Button>
        </form>
      )}
      {complete && (
        <ButtonLink to="/login" className="mt-7 w-full">
          Continue to sign in
        </ButtonLink>
      )}
    </>
  );
}
