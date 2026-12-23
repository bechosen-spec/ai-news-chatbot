import { ArrowUpRight, Bot, CalendarDays } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { formatDate } from "../components/NewsCard";
import { ErrorState, Loading } from "../components/States";
import { useAsync } from "../hooks/useAsync";
import { api } from "../lib/api";
import type { ArticleDetail } from "../types";

export function ArticlePage() {
  const { id } = useParams();
  const article = useAsync(
    () => api<ArticleDetail>(`/api/v1/news/${encodeURIComponent(id || "")}`),
    [id],
  );
  if (article.loading) return <Loading label="Loading article" />;
  if (article.error || !article.data)
    return (
      <div className="container-page">
        <ErrorState
          message={article.error || "Article not found"}
          retry={article.reload}
        />
      </div>
    );
  const item = article.data;
  return (
    <article className="container-page py-12">
      <div className="mx-auto max-w-4xl">
        <p className="eyebrow">
          {item.category || "News"} · {item.publisher}
        </p>
        <h1 className="mt-4 font-editorial text-4xl font-bold leading-tight sm:text-6xl">
          {item.title}
        </h1>
        <div className="mt-6 flex flex-wrap gap-4 text-sm text-slate-500">
          <span className="flex gap-2">
            <CalendarDays size={18} />
            {formatDate(item.published_at)}
          </span>
          {item.author && <span>By {item.author}</span>}
          <span>Language: {item.language.toUpperCase()}</span>
        </div>
        {item.image_url && (
          <img
            src={item.image_url}
            alt=""
            className="mt-8 max-h-[520px] w-full rounded-2xl object-cover"
          />
        )}
        <div className="card mt-8 p-6 sm:p-8">
          <p className="text-lg leading-8">
            {item.excerpt ||
              "No publisher excerpt is available for this record."}
          </p>
          <p className="mt-5 border-l-4 border-amber-500 pl-4 text-sm text-slate-600 dark:text-slate-300">
            {item.content_republication_notice}
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <a
              className="button-primary"
              href={item.original_url}
              target="_blank"
              rel="noreferrer"
            >
              Read at {item.publisher} <ArrowUpRight size={18} />
            </a>
            <Link
              className="button-secondary"
              to={`/chat?article=${encodeURIComponent(item.id)}`}
            >
              <Bot size={18} />
              Ask AI about this article
            </Link>
          </div>
        </div>
        {item.classification && (
          <aside className="mt-6 rounded-2xl bg-slate-100 p-5 text-sm dark:bg-slate-900">
            <strong>Topic classification:</strong> {item.category}. This
            machine-learning label organizes content; it is not a truth or
            credibility assessment.
            {item.classification.administrator_corrected &&
              " An administrator corrected the displayed category."}
          </aside>
        )}
      </div>
    </article>
  );
}
