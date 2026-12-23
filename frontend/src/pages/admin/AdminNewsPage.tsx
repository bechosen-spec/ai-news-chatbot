import { ExternalLink, Save, Trash2 } from "lucide-react";
import { useState } from "react";
import { Pagination } from "../../components/Pagination";
import { EmptyState, ErrorState, Loading } from "../../components/States";
import { useAsync } from "../../hooks/useAsync";
import { api } from "../../lib/api";
import type { AdminArticlePage, Category } from "../../types";

export function AdminNewsPage() {
  const [page, setPage] = useState(1);
  const [query, setQuery] = useState("");
  const [activeQuery, setActiveQuery] = useState("");
  const [edits, setEdits] = useState<Record<string, string>>({});
  const path = `/api/v1/admin/news?page=${page}&page_size=15${activeQuery ? `&q=${encodeURIComponent(activeQuery)}` : ""}`;
  const result = useAsync(() => api<AdminArticlePage>(path), [path]);
  const categories = useAsync(
    () => api<Category[]>("/api/v1/news/categories"),
    [],
  );
  const update = async (id: string) => {
    await api(`/api/v1/admin/news/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ category_slug: edits[id] || null }),
    });
    await result.reload();
  };
  const remove = async (id: string) => {
    if (!window.confirm("Soft-delete this article?")) return;
    await api(`/api/v1/admin/news/${id}`, { method: "DELETE" });
    await result.reload();
  };
  return (
    <div>
      <form
        className="mb-5 flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          setPage(1);
          setActiveQuery(query.trim());
        }}
      >
        <input
          className="field"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search managed news"
        />
        <button className="button-primary">Search</button>
      </form>
      {result.loading ? (
        <Loading />
      ) : result.error ? (
        <ErrorState message={result.error} retry={result.reload} />
      ) : !result.data?.items.length ? (
        <EmptyState title="No articles" />
      ) : (
        <>
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-sm">
              <thead className="border-b bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="p-4">Article</th>
                  <th className="p-4">Publisher</th>
                  <th className="p-4">Model topic</th>
                  <th className="p-4">Displayed topic</th>
                  <th className="p-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {result.data.items.map((item) => (
                  <tr
                    className="border-b border-slate-100 dark:border-slate-800"
                    key={item.id}
                  >
                    <td className="max-w-sm p-4">
                      <p className="font-semibold">{item.title}</p>
                      <details className="mt-2 text-xs text-slate-600 dark:text-slate-300">
                        <summary className="cursor-pointer">
                          Source metadata
                        </summary>
                        <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                          {JSON.stringify(item.source_metadata ?? {}, null, 2)}
                        </pre>
                      </details>
                      <a
                        className="mt-1 inline-flex gap-1 text-emerald-700"
                        href={item.original_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Source <ExternalLink size={14} />
                      </a>
                    </td>
                    <td className="p-4">{item.publisher}</td>
                    <td className="p-4">
                      {item.predicted_category || "Unavailable"}
                    </td>
                    <td className="p-4">
                      <select
                        className="field !min-h-9"
                        value={
                          edits[item.id] ??
                          item.corrected_category ??
                          item.category ??
                          ""
                        }
                        onChange={(event) =>
                          setEdits((current) => ({
                            ...current,
                            [item.id]: event.target.value,
                          }))
                        }
                      >
                        <option value="">Use model category</option>
                        {categories.data?.map((category) => (
                          <option key={category.slug} value={category.slug}>
                            {category.display_name}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="p-4">
                      <div className="flex gap-2">
                        <button
                          aria-label="Save category"
                          className="rounded-lg p-2 text-emerald-700 hover:bg-emerald-50"
                          onClick={() => void update(item.id)}
                        >
                          <Save size={18} />
                        </button>
                        <button
                          aria-label="Delete article"
                          className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                          onClick={() => void remove(item.id)}
                        >
                          <Trash2 size={18} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            page={result.data.page}
            pages={result.data.pages}
            onPage={setPage}
          />
        </>
      )}
    </div>
  );
}
