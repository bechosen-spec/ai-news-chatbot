import {
  Bot,
  LogOut,
  Menu,
  Moon,
  Newspaper,
  Shield,
  Sun,
  UserRound,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const nav = [
  { to: "/", label: "Home" },
  { to: "/news", label: "News" },
  { to: "/chat", label: "Ask AI" },
];

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark",
  );
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-paper/95 backdrop-blur dark:border-slate-800 dark:bg-slate-950/95">
        <div className="container-page flex h-16 items-center justify-between">
          <Link
            to="/"
            className="flex items-center gap-2 font-editorial text-xl font-bold"
          >
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-emerald-700 text-white">
              <Newspaper size={20} />
            </span>
            Naija Newsroom{" "}
            <span className="text-emerald-700 dark:text-emerald-400">AI</span>
          </Link>
          <nav
            className="hidden items-center gap-6 md:flex"
            aria-label="Primary"
          >
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive
                    ? "font-semibold text-emerald-700 dark:text-emerald-400"
                    : "hover:text-emerald-700"
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="hidden items-center gap-2 md:flex">
            <button
              className="button-secondary !min-h-10 !px-3"
              aria-label="Toggle colour theme"
              onClick={() => setDark((value) => !value)}
            >
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            {user ? (
              <>
                <Link className="button-secondary !min-h-10" to="/account">
                  <UserRound size={17} />
                  {user.display_name || "Account"}
                </Link>
                {user.roles.includes("admin") && (
                  <Link className="button-secondary !min-h-10" to="/admin">
                    <Shield size={17} />
                    Admin
                  </Link>
                )}
                <button
                  className="button-secondary !min-h-10 !px-3"
                  aria-label="Log out"
                  onClick={() => void logout()}
                >
                  <LogOut size={18} />
                </button>
              </>
            ) : (
              <Link className="button-primary !min-h-10" to="/login">
                Sign in
              </Link>
            )}
          </div>
          <button
            className="md:hidden"
            aria-label="Open navigation"
            onClick={() => setOpen(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
        </div>
        {open && (
          <div className="container-page border-t py-4 md:hidden">
            <nav className="grid gap-3">
              {nav.map((item) => (
                <Link onClick={() => setOpen(false)} key={item.to} to={item.to}>
                  {item.label}
                </Link>
              ))}
              {user?.roles.includes("admin") && <Link to="/admin">Admin</Link>}
              <Link to={user ? "/account" : "/login"}>
                {user ? "Account" : "Sign in"}
              </Link>
            </nav>
          </div>
        )}
      </header>
      <main>{children}</main>
      <footer className="mt-16 border-t border-slate-200 py-10 dark:border-slate-800">
        <div className="container-page grid gap-4 text-sm text-slate-600 dark:text-slate-400 md:grid-cols-2">
          <p className="flex gap-2">
            <Bot size={18} /> Grounded answers cite stored publisher metadata
            and excerpts.
          </p>
          <p className="md:text-right">
            Topic labels are not truth, credibility, or political-bias
            assessments.
          </p>
        </div>
      </footer>
    </div>
  );
}
