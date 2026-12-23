export interface ArticleSummary {
  id: string;
  title: string;
  excerpt: string | null;
  original_url: string;
  publisher: string;
  source_slug: string | null;
  source_category: string | null;
  category: string | null;
  published_at: string | null;
  collected_at: string;
  image_url: string | null;
}

export interface ArticleDetail extends ArticleSummary {
  author: string | null;
  language: string;
  classification: null | {
    predicted_category: string;
    model_id: string;
    model_version: string | null;
    score_type: string;
    top_score: number | null;
    administrator_corrected: boolean;
  };
  content_republication_notice: string;
}

export interface PaginatedArticles {
  items: ArticleSummary[];
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface Category {
  slug: string;
  display_name: string;
}
export interface Source {
  slug: string | null;
  name: string;
  base_url: string;
  ingestion_method: string;
  is_active: boolean;
  last_success_at: string | null;
}

export interface User {
  id: string;
  email: string;
  display_name: string | null;
  roles: string[];
  is_active: boolean;
}

export interface AuthResponse {
  user: User;
  csrf_token: string;
}
export interface Citation {
  citation_id: string;
  article_id: string;
  title: string;
  publisher: string;
  source_slug: string | null;
  url: string;
  published_at: string | null;
  excerpt: string;
  category: string | null;
}
export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  answer: string;
  citations: Citation[];
  limitations: string[];
  status: string;
  diversity: {
    unique_sources: number;
    source_diversity_ratio: number;
    candidate_count: number;
  };
}
export interface ConversationSummary {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}
export interface ChatMessage {
  id: string;
  role: string;
  content: string;
  citations: Citation[] | null;
  status: string;
  created_at: string;
  limitations?: string[];
}
export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[];
}
export interface IngestionFailure {
  stage: string;
  reference: string | null;
  error_type: string;
  message: string;
}
export interface IngestionRun {
  id: string;
  source_id: string;
  status: string;
  requested_limit: number | null;
  fetched_count: number;
  inserted_count: number;
  duplicate_count: number;
  failed_count: number;
  started_at: string;
  completed_at: string | null;
  failures: IngestionFailure[];
}
export interface AdminOverview {
  article_count: number;
  active_source_count: number;
  ingestion_run_count: number;
  failed_ingestion_run_count: number;
  chat_provider_configured: boolean;
  model_available: boolean;
}
export interface AdminArticle extends ArticleSummary {
  predicted_category: string | null;
  corrected_category: string | null;
  is_deleted: boolean;
  source_metadata: Record<string, unknown> | null;
}
export interface AdminArticlePage extends Omit<PaginatedArticles, "items"> {
  items: AdminArticle[];
}
