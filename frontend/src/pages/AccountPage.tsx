import { FormEvent, useState } from "react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";

export function AccountPage() {
  const { user, refresh, logout } = useAuth();
  const [name, setName] = useState(user?.display_name || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    try {
      await api("/api/v1/auth/me", {
        method: "PATCH",
        body: JSON.stringify({ display_name: name }),
      });
      await refresh();
      setMessage("Account updated.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Update failed");
    }
  };
  const changePassword = async (event: FormEvent) => {
    event.preventDefault();
    setPasswordError("");
    setPasswordMessage("");
    try {
      await api("/api/v1/auth/me", {
        method: "PATCH",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setPasswordMessage("Password updated. Other sessions were signed out.");
    } catch (reason) {
      setPasswordError(
        reason instanceof Error ? reason.message : "Password update failed",
      );
    }
  };
  return (
    <section className="container-page py-12">
      <div className="grid gap-6 lg:grid-cols-[1fr_.45fr]">
        <div className="card p-7">
          <p className="eyebrow">Account</p>
          <h1 className="mt-2 font-editorial text-4xl font-bold">
            Your profile
          </h1>
          <form className="mt-7 grid max-w-lg gap-4" onSubmit={submit}>
            <label>
              Email
              <input
                className="field mt-1"
                value={user?.email || ""}
                disabled
              />
            </label>
            <label>
              Display name
              <input
                className="field mt-1"
                value={name}
                minLength={2}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            {message && <p className="text-emerald-700">{message}</p>}
            {error && (
              <p role="alert" className="text-red-600">
                {error}
              </p>
            )}
            <button className="button-primary justify-self-start">
              Save changes
            </button>
          </form>
          <form
            className="mt-8 grid max-w-lg gap-4 border-t border-slate-200 pt-6 dark:border-slate-800"
            onSubmit={changePassword}
          >
            <h2 className="font-editorial text-2xl font-bold">
              Change password
            </h2>
            <label>
              Current password
              <input
                className="field mt-1"
                type="password"
                autoComplete="current-password"
                minLength={1}
                required
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
              />
            </label>
            <label>
              New password (12 characters minimum)
              <input
                className="field mt-1"
                type="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={128}
                required
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
              />
            </label>
            {passwordMessage && (
              <p role="status" className="text-emerald-700">
                {passwordMessage}
              </p>
            )}
            {passwordError && (
              <p role="alert" className="text-red-600">
                {passwordError}
              </p>
            )}
            <button className="button-secondary justify-self-start">
              Update password
            </button>
          </form>
        </div>
        <aside className="card p-6">
          <h2 className="font-editorial text-2xl font-bold">Session</h2>
          <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
            Signed in with roles: {user?.roles.join(", ") || "reader"}.
          </p>
          <button
            className="button-secondary mt-6 w-full"
            onClick={() => void logout()}
          >
            Log out
          </button>
        </aside>
      </div>
    </section>
  );
}
