import { RefreshCw } from "lucide-react";
import { useState } from "react";
import { ErrorState, Loading } from "../../components/States";
import { useAsync } from "../../hooks/useAsync";
import { api } from "../../lib/api";
import type { IngestionRun } from "../../types";

export function AdminIngestionPage() {
  const [busy, setBusy] = useState(false);
  const [limit, setLimit] = useState(25);
  const [notice, setNotice] = useState("");
  const runs = useAsync(
    () => api<IngestionRun[]>("/api/v1/admin/ingestion-runs?limit=30"),
    [],
  );
  const trigger = async () => {
    if (!window.confirm(`Run a bounded ingestion for up to ${limit} items?`))
      return;
    setBusy(true);
    setNotice("");
    try {
      const run = await api<IngestionRun>("/api/v1/admin/news/ingest", {
        method: "POST",
        body: JSON.stringify({ source: "punch", limit }),
      });
      setNotice(
        `Ingestion ${run.status}: ${run.inserted_count} inserted, ${run.duplicate_count} duplicates, ${run.failed_count} failures.`,
      );
      await runs.reload();
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : "Ingestion failed");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div>
      <div className="card mb-6 p-6">
        <h2 className="font-editorial text-2xl font-bold">
          Run bounded ingestion
        </h2>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          Fetches permitted official RSS metadata, classifies and indexes new
          records. Confirmation prevents accidental repeated triggers.
        </p>
        <div className="mt-5 flex flex-wrap items-end gap-3">
          <label>
            Maximum items
            <input
              className="field mt-1 w-32"
              type="number"
              min={1}
              max={200}
              value={limit}
              onChange={(event) => setLimit(Number(event.target.value))}
            />
          </label>
          <button
            disabled={busy}
            className="button-primary"
            onClick={() => void trigger()}
          >
            <RefreshCw className={busy ? "animate-spin" : ""} size={18} />
            {busy ? "Running…" : "Start ingestion"}
          </button>
        </div>
        {notice && (
          <p role="status" className="mt-4 text-sm">
            {notice}
          </p>
        )}
      </div>
      <h2 className="mb-4 font-editorial text-2xl font-bold">Recent runs</h2>
      {runs.loading ? (
        <Loading />
      ) : runs.error ? (
        <ErrorState message={runs.error} retry={runs.reload} />
      ) : (
        <div className="grid gap-3">
          {runs.data?.map((run) => (
            <details className="card p-4" key={run.id}>
              <summary className="cursor-pointer font-semibold">
                {new Date(run.started_at).toLocaleString()} · {run.status} ·{" "}
                {run.inserted_count} inserted
              </summary>
              <div className="mt-3 grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
                <span>Fetched: {run.fetched_count}</span>
                <span>Duplicates: {run.duplicate_count}</span>
                <span>Failed: {run.failed_count}</span>
                <span>Limit: {run.requested_limit ?? "none"}</span>
              </div>
              {run.failures.length > 0 && (
                <ul className="mt-3 list-disc pl-5 text-sm text-red-700">
                  {run.failures.map((failure, index) => (
                    <li key={`${failure.stage}-${index}`}>
                      {failure.stage}: {failure.error_type} — {failure.message}
                    </li>
                  ))}
                </ul>
              )}
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
