import { FormEvent, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <section className="container-page py-12">
      <div className="card mx-auto max-w-md p-7">
        <p className="eyebrow">Secure account</p>
        <h1 className="mt-2 font-editorial text-4xl font-bold">{title}</h1>
        <p className="mt-2 text-slate-600 dark:text-slate-300">{subtitle}</p>
        {children}
      </div>
    </section>
  );
}

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/account" replace />;
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      const destination =
        (location.state as { from?: string } | null)?.from || "/account";
      navigate(destination, { replace: true });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Login failed");
    } finally {
      setBusy(false);
    }
  };
  return (
    <AuthShell
      title="Welcome back"
      subtitle="Sign in to access conversations and account tools."
    >
      <form className="mt-6 grid gap-4" onSubmit={submit}>
        <label>
          Email
          <input
            className="field mt-1"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
        <label>
          Password
          <input
            className="field mt-1"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
        <button disabled={busy} className="button-primary">
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
      <p className="mt-5 text-sm">
        New here?{" "}
        <Link className="font-semibold text-emerald-700" to="/register">
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    email: "",
    name: "",
    password: "",
    confirmation: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/account" replace />;
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (form.password !== form.confirmation) {
      setError("Passwords do not match");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await register(form.email, form.name, form.password);
      navigate("/account", { replace: true });
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Registration failed",
      );
    } finally {
      setBusy(false);
    }
  };
  const field = (key: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));
  return (
    <AuthShell
      title="Create your account"
      subtitle="Save conversations and use the grounded news assistant."
    >
      <form className="mt-6 grid gap-4" onSubmit={submit}>
        <label>
          Display name
          <input
            className="field mt-1"
            required
            minLength={2}
            value={form.name}
            onChange={(e) => field("name", e.target.value)}
          />
        </label>
        <label>
          Email
          <input
            className="field mt-1"
            type="email"
            required
            autoComplete="email"
            value={form.email}
            onChange={(e) => field("email", e.target.value)}
          />
        </label>
        <label>
          Password{" "}
          <span className="text-xs text-slate-500">(12+ characters)</span>
          <input
            className="field mt-1"
            type="password"
            required
            minLength={12}
            autoComplete="new-password"
            value={form.password}
            onChange={(e) => field("password", e.target.value)}
          />
        </label>
        <label>
          Confirm password
          <input
            className="field mt-1"
            type="password"
            required
            minLength={12}
            autoComplete="new-password"
            value={form.confirmation}
            onChange={(e) => field("confirmation", e.target.value)}
          />
        </label>
        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
        <button disabled={busy} className="button-primary">
          {busy ? "Creating account…" : "Create account"}
        </button>
      </form>
    </AuthShell>
  );
}
