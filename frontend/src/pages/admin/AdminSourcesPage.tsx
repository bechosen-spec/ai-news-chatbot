import { ExternalLink } from "lucide-react";
import { formatDate } from "../../components/NewsCard";
import { EmptyState, ErrorState, Loading } from "../../components/States";
import { useAsync } from "../../hooks/useAsync";
import { api } from "../../lib/api";
import type { Source } from "../../types";

export function AdminSourcesPage() {
  const result = useAsync(() => api<Source[]>("/api/v1/admin/sources"), []);
  if (result.loading) return <Loading />;
  if (result.error)
    return <ErrorState message={result.error} retry={result.reload} />;
  if (!result.data?.length) return <EmptyState title="No configured sources" />;
  return (
    <div className="grid gap-4">
      {result.data.map((source) => (
        <article className="card p-6" key={source.slug || source.name}>
          <div className="flex items-start justify-between">
            <div>
              <h2 className="font-editorial text-2xl font-bold">
                {source.name}
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                {source.slug} · {source.ingestion_method.toUpperCase()}
              </p>
            </div>
            <span
              className={`rounded-full px-3 py-1 text-xs font-bold ${source.is_active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"}`}
            >
              {source.is_active ? "Active" : "Inactive"}
            </span>
          </div>
          <p className="mt-4 text-sm">
            Last successful ingestion: {formatDate(source.last_success_at)}
          </p>
          <a
            className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-emerald-700"
            href={source.base_url}
            target="_blank"
            rel="noreferrer"
          >
            Publisher website <ExternalLink size={15} />
          </a>
        </article>
      ))}
    </div>
  );
}
