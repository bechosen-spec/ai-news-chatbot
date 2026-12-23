import { ArrowRight, Bot, Search, ShieldCheck } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import { NewsCard } from "../components/NewsCard";
import { EmptyState, ErrorState, Loading } from "../components/States";
import { useAsync } from "../hooks/useAsync";
import { api, validateArticles } from "../lib/api";
import type { PaginatedArticles } from "../types";

export function HomePage() {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const news = useAsync(
    () =>
      api<PaginatedArticles>("/api/v1/news?page_size=7", {}, validateArticles),
    [],
  );
  return (
    <>
      <section className="border-b border-slate-200 bg-emerald-950 py-16 text-white dark:border-slate-800">
        <div className="container-page grid items-center gap-10 lg:grid-cols-[1.2fr_.8fr]">
          <div>
            <p className="eyebrow !text-emerald-300">
              Nigerian news, grounded answers
            </p>
            <h1 className="mt-4 max-w-3xl font-editorial text-5xl font-bold leading-tight sm:text-6xl">
              Follow the news. Ask better questions.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-emerald-50/80">
              Browse publisher-attributed RSS excerpts, explore topic
              classifications, and ask an AI assistant that links every
              supported claim to retrieved evidence.
            </p>
            <form
              className="mt-8 flex max-w-xl gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                if (query.trim())
                  navigate(`/news?q=${encodeURIComponent(query.trim())}`);
              }}
            >
              <label className="sr-only" htmlFor="home-search">
                Search news
              </label>
              <input
                id="home-search"
                className="field !border-white/20 !bg-white/10 !text-white placeholder:!text-white/60"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search people, places, or topics"
              />
              <button className="button-primary !bg-emerald-400 !text-emerald-950">
                <Search size={18} />
                Search
              </button>
            </form>
          </div>
          <div className="card !border-white/10 !bg-white/10 p-6 backdrop-blur">
            <Bot className="text-emerald-300" size={36} />
            <h2 className="mt-5 font-editorial text-3xl font-bold">
              Your evidence-aware news assistant
            </h2>
            <p className="mt-3 leading-7 text-emerald-50/80">
              Ask about available stories, inspect citations, and see when
              evidence is limited or single-source.
            </p>
            <Link
              to="/chat"
              className="mt-6 inline-flex items-center gap-2 font-bold text-emerald-300"
            >
              Open the assistant <ArrowRight size={18} />
            </Link>
            <div className="mt-8 flex gap-3 border-t border-white/15 pt-5 text-sm text-emerald-50/75">
              <ShieldCheck className="shrink-0" />
              Answers with invalid or missing citations are suppressed.
            </div>
          </div>
        </div>
      </section>
      <section className="container-page py-12">
        <div className="mb-7 flex items-end justify-between">
          <div>
            <p className="eyebrow">Latest reporting</p>
            <h2 className="mt-2 font-editorial text-4xl font-bold">
              From the newsroom
            </h2>
          </div>
          <Link
            to="/news"
            className="font-semibold text-emerald-700 dark:text-emerald-400"
          >
            View all news
          </Link>
        </div>
        {news.loading ? (
          <Loading label="Loading latest news" />
        ) : news.error ? (
          <ErrorState message={news.error} retry={news.reload} />
        ) : !news.data?.items.length ? (
          <EmptyState message="The news database is empty. An administrator can run a bounded RSS ingestion from the admin area." />
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            <div className="md:col-span-2 lg:col-span-2">
              <NewsCard article={news.data.items[0]} featured />
            </div>
            {news.data.items.slice(1).map((article) => (
              <NewsCard key={article.id} article={article} />
            ))}
          </div>
        )}
      </section>
    </>
  );
}
