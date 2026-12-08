import { ArrowRight, LockKeyhole } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Button } from "../../components/ui/button";
import { Field } from "../../components/ui/field";
import { Input } from "../../components/ui/input";
import { getApiError } from "../../services/api/errors";
import { useAuth } from "../../contexts/AuthContext";

export function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await signIn(email, password);
      navigate(location.state?.from?.pathname ?? "/", { replace: true });
    } catch (reason) {
      setError(getApiError(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="mb-7 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <LockKeyhole className="h-5 w-5" />
      </div>
      <h1 className="text-[28px] font-bold tracking-tight text-slate-950">
        Welcome back
      </h1>
      <p className="mt-2 text-sm leading-6 text-slate-500">
        Sign in to your DataMind workspace.
      </p>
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
        <Field label="Password" htmlFor="password">
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </Field>
        <div className="-mt-2 flex justify-end">
          <Link
            to="/forgot-password"
            className="text-xs font-semibold text-brand-600 hover:text-brand-700"
          >
            Forgot password?
          </Link>
        </div>
        {error && (
          <p role="alert" className="rounded-lg bg-rose-50 px-3.5 py-3 text-sm text-rose-700">
            {error}
          </p>
        )}
        <Button type="submit" className="w-full" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
          {!busy && <ArrowRight className="h-4 w-4" />}
        </Button>
      </form>
      <p className="mt-7 text-center text-sm text-slate-500">
        New to DataMind?{" "}
        <Link to="/signup" className="font-semibold text-brand-600 hover:text-brand-700">
          Create an account
        </Link>
      </p>
    </>
  );
}
