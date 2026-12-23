import { ArrowUpRight, CalendarDays } from "lucide-react";
import { Link } from "react-router-dom";
import type { ArticleSummary } from "../types";

export const formatDate = (value: string | null) =>
  value
    ? new Intl.DateTimeFormat("en-NG", { dateStyle: "medium" }).format(
        new Date(value),
      )
    : "Date unavailable";

export function NewsCard({
  article,
  featured = false,
}: {
  article: ArticleSummary;
  featured?: boolean;
}) {
  return (
    <article
      className={`card group overflow-hidden ${featured ? "md:grid md:grid-cols-2" : ""}`}
    >
      <div
        className={`relative bg-slate-200 dark:bg-slate-800 ${featured ? "min-h-64" : "h-44"}`}
      >
        {article.image_url ? (
          <img
            src={article.image_url}
            alt=""
            className="h-full w-full object-cover"
            loading="lazy"
          />
        ) : (
          <div className="grid h-full place-items-center text-sm text-slate-500">
            Image unavailable
          </div>
        )}
        <span className="absolute left-3 top-3 rounded-full bg-emerald-950/90 px-3 py-1 text-xs font-bold uppercase text-white">
          {article.category || "News"}
        </span>
      </div>
      <div className="p-5">
        <div className="mb-3 flex flex-wrap items-center gap-3 text-xs font-semibold text-slate-500">
          <span>{article.publisher}</span>
          <span className="flex items-center gap-1">
            <CalendarDays size={14} />
            {formatDate(article.published_at)}
          </span>
        </div>
        <h2
          className={`font-editorial font-bold leading-tight group-hover:text-emerald-700 dark:group-hover:text-emerald-400 ${featured ? "text-3xl" : "text-xl"}`}
        >
          <Link to={`/news/${article.id}`}>{article.title}</Link>
        </h2>
        <p className="mt-3 line-clamp-3 text-sm leading-6 text-slate-600 dark:text-slate-300">
          {article.excerpt ||
            "Open this story to view the available publisher metadata."}
        </p>
        <Link
          to={`/news/${article.id}`}
          className="mt-5 inline-flex items-center gap-1 font-semibold text-emerald-700 dark:text-emerald-400"
        >
          Read excerpt <ArrowUpRight size={16} />
        </Link>
      </div>
    </article>
  );
}
