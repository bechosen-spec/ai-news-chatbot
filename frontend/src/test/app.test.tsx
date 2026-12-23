import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { test, vi } from "vitest";
import App from "../App";
import { CitationCard } from "../components/CitationCard";
import { SpeechInput } from "../components/VoiceControls";
import { AuthProvider } from "../context/AuthContext";
import { admin, article, articleDetail, json, reader } from "./fixtures";

function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

test("homepage renders real API news and chatbot entry point", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = String(input);
      if (url.includes("/auth/me"))
        return Promise.resolve(
          json({ detail: "Authentication required" }, 401),
        );
      if (url.includes("/news?"))
        return Promise.resolve(
          json({ items: [article], page: 1, page_size: 7, total: 1, pages: 1 }),
        );
      return Promise.resolve(json([]));
    }),
  );
  renderApp("/");
  expect(await screen.findByText(article.title)).toBeInTheDocument();
  expect(screen.getByText("Open the assistant")).toHaveAttribute(
    "href",
    "/chat",
  );
});

test("homepage explains when the backend news database is empty", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = String(input);
      if (url.includes("/auth/me"))
        return Promise.resolve(
          json({ detail: "Authentication required" }, 401),
        );
      if (url.includes("/news?"))
        return Promise.resolve(
          json({ items: [], page: 1, page_size: 7, total: 0, pages: 0 }),
        );
      return Promise.resolve(json([]));
    }),
  );
  renderApp("/");
  expect(
    await screen.findByText(/the news database is empty/i),
  ).toBeInTheDocument();
  expect(screen.getByText(/run a bounded RSS ingestion/i)).toBeInTheDocument();
});

test("news search uses query endpoint and renders filters", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = String(input);
      if (url.includes("/auth/me"))
        return Promise.resolve(
          json({ detail: "Authentication required" }, 401),
        );
      if (url.includes("/categories"))
        return Promise.resolve(
          json([{ slug: "politics", display_name: "Politics" }]),
        );
      if (url.includes("/sources"))
        return Promise.resolve(
          json([
            {
              slug: "fixture",
              name: "Fixture News",
              base_url: "https://publisher.test",
              ingestion_method: "rss",
              is_active: true,
              last_success_at: null,
            },
          ]),
        );
      if (url.includes("/news/search"))
        return Promise.resolve(
          json({
            items: [article],
            page: 1,
            page_size: 12,
            total: 1,
            pages: 1,
          }),
        );
      return Promise.resolve(json([]));
    }),
  );
  renderApp("/news?q=digital&page_size=12");
  expect(await screen.findByText(article.title)).toBeInTheDocument();
  expect(
    screen.getByRole("combobox", { name: "Category" }),
  ).toBeInTheDocument();
  expect(screen.getByText("1 result")).toBeInTheDocument();
});

test("article detail discloses excerpt boundary and article-pinned chat link", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) =>
      String(input).includes("/auth/me")
        ? Promise.resolve(json({ detail: "Authentication required" }, 401))
        : Promise.resolve(json(articleDetail)),
    ),
  );
  renderApp("/news/article-1");
  expect(
    await screen.findByRole("heading", { name: article.title }),
  ).toBeInTheDocument();
  expect(
    screen.getByText(/only publisher-provided RSS metadata/i),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: /ask ai about this article/i }),
  ).toHaveAttribute("href", "/chat?article=article-1");
});

test("registration validates password confirmation before API submission", async () => {
  const fetchMock = vi.fn(() =>
    Promise.resolve(json({ detail: "Authentication required" }, 401)),
  );
  vi.stubGlobal("fetch", fetchMock);
  renderApp("/register");
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: "Create your account" });
  await user.type(screen.getByLabelText("Display name"), "Reader");
  await user.type(screen.getByLabelText("Email"), "reader@example.com");
  await user.type(
    screen.getByLabelText(/Password \(/),
    "correct horse battery",
  );
  await user.type(
    screen.getByLabelText("Confirm password"),
    "different password",
  );
  await user.click(screen.getByRole("button", { name: "Create account" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Passwords do not match",
  );
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

test("chat submits questions and renders verified citations and limitations", async () => {
  document.cookie = "ai_news_csrf=test-csrf; path=/";
  const fetchMock = vi.fn(
    (input: string | URL | Request, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/auth/me")) return Promise.resolve(json(reader));
      if (url.includes("/auth/csrf"))
        return Promise.resolve(json({ csrf_token: "test-csrf" }));
      if (url.endsWith("/chat/conversations")) return Promise.resolve(json([]));
      if (url.includes("/chat/conversations/c1"))
        return Promise.resolve(
          json({
            id: "c1",
            title: "What happened?",
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            messages: [
              {
                id: "m1",
                role: "assistant",
                content: "Lawmakers debated the bill.",
                citations: [
                  {
                    citation_id: "S1",
                    article_id: article.id,
                    title: article.title,
                    publisher: article.publisher,
                    source_slug: article.source_slug,
                    url: article.original_url,
                    published_at: article.published_at,
                    excerpt: article.excerpt,
                    category: article.category,
                  },
                ],
                limitations: ["Only one publisher is available."],
                status: "complete",
                created_at: new Date().toISOString(),
              },
            ],
          }),
        );
      if (url.endsWith("/api/v1/chat") && init?.method === "POST")
        return Promise.resolve(
          json({
            conversation_id: "c1",
            message_id: "m1",
            answer: "Lawmakers debated the bill.",
            citations: [
              {
                citation_id: "S1",
                article_id: article.id,
                title: article.title,
                publisher: article.publisher,
                source_slug: article.source_slug,
                url: article.original_url,
                published_at: article.published_at,
                excerpt: article.excerpt,
                category: article.category,
              },
            ],
            limitations: ["Only one publisher is available."],
            status: "complete",
            diversity: {
              unique_sources: 1,
              source_diversity_ratio: 1,
              candidate_count: 1,
            },
          }),
        );
      return Promise.resolve(json([]));
    },
  );
  vi.stubGlobal("fetch", fetchMock);
  renderApp("/chat");
  const user = userEvent.setup();
  const input = await screen.findByLabelText("Ask a question");
  await user.type(input, "What happened?");
  await user.click(screen.getByRole("button", { name: "Send question" }));
  expect(
    await screen.findByText("Lawmakers debated the bill."),
  ).toBeInTheDocument();
  expect(screen.getByText(article.title)).toBeInTheDocument();
  expect(
    screen.getByText("Only one publisher is available."),
  ).toBeInTheDocument();
  await waitFor(() =>
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/chat"),
      expect.objectContaining({ credentials: "include" }),
    ),
  );
});

test("administrator route renders live operational counts", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = String(input);
      if (url.includes("/auth/me")) return Promise.resolve(json(admin));
      if (url.includes("/auth/csrf"))
        return Promise.resolve(json({ csrf_token: "test-csrf" }));
      if (url.includes("/admin/overview"))
        return Promise.resolve(
          json({
            article_count: 12,
            active_source_count: 1,
            ingestion_run_count: 3,
            failed_ingestion_run_count: 0,
            chat_provider_configured: false,
            model_available: true,
          }),
        );
      return Promise.resolve(json([]));
    }),
  );
  renderApp("/admin");
  expect(await screen.findByText("12")).toBeInTheDocument();
  expect(screen.getByText("Chat provider: not configured")).toBeInTheDocument();
});

test("citation card opens the exact publisher URL", () => {
  render(
    <CitationCard
      citation={{
        citation_id: "S1",
        article_id: article.id,
        title: article.title,
        publisher: article.publisher,
        source_slug: article.source_slug,
        url: article.original_url,
        published_at: article.published_at,
        excerpt: article.excerpt || "",
        category: article.category,
      }}
    />,
  );
  expect(screen.getByRole("link")).toHaveAttribute(
    "href",
    article.original_url,
  );
});

test("voice input presents an honest unsupported-browser fallback", () => {
  delete window.SpeechRecognition;
  delete window.webkitSpeechRecognition;
  render(<SpeechInput onTranscript={() => undefined} />);
  expect(screen.getByText(/voice input is unavailable/i)).toBeInTheDocument();
});
