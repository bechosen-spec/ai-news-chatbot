import {
  Activity,
  Bot,
  Database,
  Newspaper,
  TriangleAlert,
} from "lucide-react";
import { ErrorState, Loading } from "../../components/States";
import { useAsync } from "../../hooks/useAsync";
import { api } from "../../lib/api";
import type { AdminOverview } from "../../types";

export function AdminOverviewPage() {
  const result = useAsync(
    () => api<AdminOverview>("/api/v1/admin/overview"),
    [],
  );
  if (result.loading) return <Loading label="Loading operations" />;
  if (result.error || !result.data)
    return (
      <ErrorState
        message={result.error || "Unavailable"}
        retry={result.reload}
      />
    );
  const cards = [
    ["Articles", result.data.article_count, Newspaper],
    ["Active sources", result.data.active_source_count, Database],
    ["Ingestion runs", result.data.ingestion_run_count, Activity],
    [
      "Runs needing review",
      result.data.failed_ingestion_run_count,
      TriangleAlert,
    ],
  ] as const;
  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value, Icon]) => (
          <div className="card p-5" key={label}>
            <Icon className="text-emerald-700" />
            <p className="mt-4 text-3xl font-bold">{value}</p>
            <p className="text-sm text-slate-500">{label}</p>
          </div>
        ))}
      </div>
      <div className="card mt-6 p-6">
        <h2 className="font-editorial text-2xl font-bold">
          Operational status
        </h2>
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <p className="flex items-center gap-3">
            <Bot
              className={
                result.data.chat_provider_configured
                  ? "text-emerald-600"
                  : "text-amber-600"
              }
            />
            Chat provider:{" "}
            {result.data.chat_provider_configured
              ? "configured"
              : "not configured"}
          </p>
          <p className="flex items-center gap-3">
            <Activity
              className={
                result.data.model_available
                  ? "text-emerald-600"
                  : "text-red-600"
              }
            />
            Topic model:{" "}
            {result.data.model_available ? "available" : "unavailable"}
          </p>
        </div>
      </div>
    </div>
  );
}
