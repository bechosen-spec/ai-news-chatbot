import type { ArticleDetail, ArticleSummary, User } from "../types";

export const article: ArticleSummary = {
  id: "article-1",
  title: "Assembly debates digital economy bill",
  excerpt: "Lawmakers debated technology policy in Abuja.",
  original_url: "https://publisher.test/article",
  publisher: "Fixture News",
  source_slug: "fixture",
  source_category: "politics",
  category: "politics",
  published_at: "2026-11-30T08:00:00Z",
  collected_at: "2026-11-30T08:01:00Z",
  image_url: null,
};
export const articleDetail: ArticleDetail = {
  ...article,
  author: "Reporter",
  language: "en",
  classification: {
    predicted_category: "politics",
    model_id: "fixture",
    model_version: "1",
    score_type: "decision_function",
    top_score: 0.5,
    administrator_corrected: false,
  },
  content_republication_notice:
    "Only publisher-provided RSS metadata and excerpt are stored. Read the full article at the source.",
};
export const reader: User = {
  id: "user-1",
  email: "reader@example.com",
  display_name: "Reader",
  roles: ["reader"],
  is_active: true,
};
export const admin: User = {
  ...reader,
  id: "admin-1",
  email: "admin@example.com",
  display_name: "Admin",
  roles: ["admin"],
};

export function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
