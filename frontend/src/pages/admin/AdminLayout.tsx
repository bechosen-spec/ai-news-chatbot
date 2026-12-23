import { Activity, Database, LayoutDashboard, Newspaper } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

const links = [
  { to: "/admin", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/admin/news", label: "News", icon: Newspaper },
  { to: "/admin/sources", label: "Sources", icon: Database },
  { to: "/admin/ingestion", label: "Ingestion", icon: Activity },
];
export function AdminLayout() {
  return (
    <section className="container-page py-8">
      <div className="mb-8">
        <p className="eyebrow">Administrator</p>
        <h1 className="font-editorial text-4xl font-bold">
          Newsroom operations
        </h1>
      </div>
      <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
        <nav
          className="card flex h-fit gap-2 overflow-x-auto p-2 lg:grid"
          aria-label="Administration"
        >
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              end={end}
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex min-w-fit items-center gap-2 rounded-xl px-3 py-3 text-sm font-semibold ${isActive ? "bg-emerald-700 text-white" : "hover:bg-slate-100 dark:hover:bg-slate-800"}`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
        <Outlet />
      </div>
    </section>
  );
}
