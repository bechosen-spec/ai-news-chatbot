import { Search } from "lucide-react";
import { FormEvent, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { NewsCard } from "../components/NewsCard";
import { Pagination } from "../components/Pagination";
import { EmptyState, ErrorState, Loading } from "../components/States";
import { useAsync } from "../hooks/useAsync";
import { api, validateArticles } from "../lib/api";
import type { Category, PaginatedArticles, Source } from "../types";

export function NewsPage() {
  const [params, setParams] = useSearchParams();
  const [draft, setDraft] = useState(params.get("q") || "");
  const query = params.toString();
  const news = useAsync(() => {
    const path = params.get("q") ? "/api/v1/news/search" : "/api/v1/news";
    return api<PaginatedArticles>(`${path}?${query}`, {}, validateArticles);
  }, [query]);
  const categories = useAsync(
    () => api<Category[]>("/api/v1/news/categories"),
    [],
  );
  const sources = useAsync(() => api<Source[]>("/api/v1/news/sources"), []);
  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.set("page", "1");
    next.set("page_size", "12");
    setParams(next);
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    update("q", draft.trim());
  };
  return (
    <section className="container-page py-10">
      <div className="max-w-3xl">
        <p className="eyebrow">News index</p>
        <h1 className="mt-2 font-editorial text-5xl font-bold">
          Browse the latest stories
        </h1>
        <p className="mt-4 text-slate-600 dark:text-slate-300">
          Results contain permitted publisher metadata and excerpts. Follow the
          source link for the full article.
        </p>
      </div>
      <form
        onSubmit={submit}
        className="card mt-8 grid gap-3 p-4 lg:grid-cols-[1fr_180px_180px_150px_auto]"
      >
        <label className="relative">
          <span className="sr-only">Search news</span>
          <Search className="absolute left-3 top-3 text-slate-400" size={19} />
          <input
            className="field pl-10"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Search titles and excerpts"
          />
        </label>
        <select
          aria-label="Category"
          className="field"
          value={params.get("category") || ""}
          onChange={(event) => update("category", event.target.value)}
        >
          <option value="">All categories</option>
          {categories.data?.map((item) => (
            <option value={item.slug} key={item.slug}>
              {item.display_name}
            </option>
          ))}
        </select>
        <select
          aria-label="Publisher"
          className="field"
          value={params.get("source") || ""}
          onChange={(event) => update("source", event.target.value)}
        >
          <option value="">All publishers</option>
          {sources.data?.map(
            (item) =>
              item.slug && (
                <option value={item.slug} key={item.slug}>
                  {item.name}
                </option>
              ),
          )}
        </select>
        <select
          aria-label="Sort"
          className="field"
          value={params.get("sort") || "newest"}
          onChange={(event) => update("sort", event.target.value)}
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
        </select>
        <button className="button-primary">Apply</button>
      </form>
      {news.loading ? (
        <Loading label="Loading news" />
      ) : news.error ? (
        <ErrorState message={news.error} retry={news.reload} />
      ) : !news.data?.items.length ? (
        <EmptyState
          title="No matching stories"
          message="Try a broader search or clear one of the filters."
        />
      ) : (
        <>
          <p className="my-6 text-sm text-slate-500">
            {news.data.total} result{news.data.total === 1 ? "" : "s"}
          </p>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {news.data.items.map((article) => (
              <NewsCard key={article.id} article={article} />
            ))}
          </div>
          <Pagination
            page={news.data.page}
            pages={news.data.pages}
            onPage={(page) => update("page", String(page))}
          />
        </>
      )}
    </section>
  );
}
