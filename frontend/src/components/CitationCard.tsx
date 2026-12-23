import { ArrowUpRight, CalendarDays } from "lucide-react";
import { formatDate } from "./NewsCard";
import type { Citation } from "../types";

export function CitationCard({ citation }: { citation: Citation }) {
  return (
    <a
      href={citation.url}
      target="_blank"
      rel="noreferrer"
      className="block rounded-xl border border-slate-200 p-4 hover:border-emerald-600 dark:border-slate-700"
    >
      <div className="flex items-start justify-between gap-3">
        <span className="rounded bg-emerald-100 px-2 py-1 text-xs font-bold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
          {citation.citation_id}
        </span>
        <ArrowUpRight size={17} />
      </div>
      <h4 className="mt-3 font-editorial font-bold">{citation.title}</h4>
      <p className="mt-2 flex gap-2 text-xs text-slate-500">
        <span>{citation.publisher}</span>
        <span className="flex gap-1">
          <CalendarDays size={13} />
          {formatDate(citation.published_at)}
        </span>
      </p>
    </a>
  );
}
