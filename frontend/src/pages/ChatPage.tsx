import { Bot, Menu, MessageSquarePlus, Send, Trash2, X } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CitationCard } from "../components/CitationCard";
import { ErrorState, Loading } from "../components/States";
import { SpeechInput, SpeechOutput } from "../components/VoiceControls";
import { api, validateChat } from "../lib/api";
import type {
  ChatMessage,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
} from "../types";

export function ChatPage() {
  const [params] = useSearchParams();
  const articleId = params.get("article");
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState(
    articleId
      ? "What are the key points in this available article excerpt?"
      : "",
  );
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [sidebar, setSidebar] = useState(false);
  const loadConversations = async () => {
    try {
      const rows = await api<ConversationSummary[]>(
        "/api/v1/chat/conversations",
      );
      setConversations(rows);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Could not load conversations",
      );
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    void loadConversations();
  }, []);
  useEffect(() => {
    if (!selected) {
      setMessages([]);
      return;
    }
    void api<ConversationDetail>(`/api/v1/chat/conversations/${selected}`)
      .then((detail) => setMessages(detail.messages))
      .catch((reason) =>
        setError(
          reason instanceof Error
            ? reason.message
            : "Could not load conversation",
        ),
      );
  }, [selected]);
  const send = async (event: FormEvent) => {
    event.preventDefault();
    const content = question.trim();
    if (!content || sending) return;
    setSending(true);
    setError("");
    const userMessage: ChatMessage = {
      id: `pending-${Date.now()}`,
      role: "user",
      content,
      citations: null,
      status: "complete",
      created_at: new Date().toISOString(),
    };
    setMessages((current) => [...current, userMessage]);
    setQuestion("");
    try {
      const result = await api<ChatResponse>(
        "/api/v1/chat",
        {
          method: "POST",
          body: JSON.stringify({
            question: content,
            conversation_id: selected,
            article_id: articleId || undefined,
          }),
        },
        validateChat,
      );
      setSelected(result.conversation_id);
      setMessages((current) => [
        ...current,
        {
          id: result.message_id,
          role: "assistant",
          content: result.answer,
          citations: result.citations,
          status: result.status,
          created_at: new Date().toISOString(),
          limitations: result.limitations,
        } as ChatMessage,
      ]);
      await loadConversations();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "The assistant request failed",
      );
    } finally {
      setSending(false);
    }
  };
  const remove = async (id: string) => {
    if (!window.confirm("Delete this conversation?")) return;
    await api(`/api/v1/chat/conversations/${id}`, { method: "DELETE" });
    if (selected === id) {
      setSelected(null);
      setMessages([]);
    }
    await loadConversations();
  };
  if (loading) return <Loading label="Loading conversations" />;
  return (
    <section className="container-page py-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="eyebrow">Grounded assistant</p>
          <h1 className="font-editorial text-3xl font-bold">
            Ask the newsroom
          </h1>
        </div>
        <button
          className="button-secondary lg:hidden"
          onClick={() => setSidebar(!sidebar)}
        >
          {sidebar ? <X /> : <Menu />} Conversations
        </button>
      </div>
      <div className="grid min-h-[70vh] gap-4 lg:grid-cols-[280px_1fr]">
        <aside className={`card p-3 ${sidebar ? "block" : "hidden lg:block"}`}>
          <button
            className="button-primary w-full"
            onClick={() => {
              setSelected(null);
              setMessages([]);
              setSidebar(false);
            }}
          >
            <MessageSquarePlus size={18} />
            New conversation
          </button>
          <div className="mt-3 grid gap-2">
            {conversations.map((item) => (
              <div
                key={item.id}
                className={`flex items-center rounded-xl ${selected === item.id ? "bg-emerald-50 dark:bg-emerald-950" : "hover:bg-slate-50 dark:hover:bg-slate-800"}`}
              >
                <button
                  className="flex-1 truncate p-3 text-left text-sm"
                  onClick={() => {
                    setSelected(item.id);
                    setSidebar(false);
                  }}
                >
                  {item.title || "Untitled conversation"}
                </button>
                <button
                  aria-label="Delete conversation"
                  className="p-2 text-slate-500 hover:text-red-600"
                  onClick={() => void remove(item.id)}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </div>
        </aside>
        <div className="card flex min-h-[70vh] flex-col overflow-hidden">
          <div className="flex-1 space-y-5 overflow-y-auto p-4 sm:p-6">
            {articleId && messages.length === 0 && (
              <div className="rounded-xl bg-emerald-50 p-4 text-sm text-emerald-900 dark:bg-emerald-950 dark:text-emerald-100">
                The selected stored article will be pinned as intended context.
                The assistant only has its title and permitted excerpt, not the
                full publisher article.
              </div>
            )}
            {messages.length === 0 && (
              <div className="grid min-h-72 place-items-center text-center">
                <div>
                  <Bot className="mx-auto text-emerald-700" size={42} />
                  <h2 className="mt-4 font-editorial text-2xl font-bold">
                    Start with a news question
                  </h2>
                  <p className="mt-2 max-w-md text-slate-500">
                    Answers are limited to indexed evidence and include direct
                    publisher links.
                  </p>
                </div>
              </div>
            )}
            {messages.map((message) => (
              <div
                key={message.id}
                className={
                  message.role === "user"
                    ? "ml-auto max-w-2xl rounded-2xl bg-emerald-700 p-4 text-white"
                    : "max-w-3xl"
                }
              >
                {message.role === "assistant" ? (
                  <div className="rounded-2xl bg-slate-50 p-5 dark:bg-slate-800">
                    <div className="flex items-start justify-between gap-3">
                      <p className="whitespace-pre-wrap leading-7">
                        {message.content}
                      </p>
                      <SpeechOutput text={message.content} />
                    </div>
                    {message.status !== "complete" && (
                      <p className="mt-3 text-sm font-semibold text-amber-700">
                        Status: {message.status.replaceAll("_", " ")}
                      </p>
                    )}
                    {message.citations && message.citations.length > 0 && (
                      <div className="mt-5 grid gap-3 sm:grid-cols-2">
                        {message.citations.map((citation) => (
                          <CitationCard
                            key={`${message.id}-${citation.citation_id}`}
                            citation={citation}
                          />
                        ))}
                      </div>
                    )}
                    {message.limitations && message.limitations.length > 0 && (
                      <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-100">
                        <strong>Evidence limitations</strong>
                        <ul className="mt-1 list-disc pl-5">
                          {message.limitations.map((item) => (
                            <li key={item}>{item}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ) : (
                  message.content
                )}
              </div>
            ))}
            {sending && (
              <p role="status" className="text-sm text-slate-500">
                Retrieving evidence and preparing a cited answer…
              </p>
            )}
            {error && <ErrorState message={error} />}
          </div>
          <form
            onSubmit={send}
            className="border-t border-slate-200 p-4 dark:border-slate-800"
          >
            <label className="sr-only" htmlFor="chat-question">
              Ask a question
            </label>
            <textarea
              id="chat-question"
              className="field min-h-24 resize-none"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask about available news evidence…"
              maxLength={2000}
            />
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <SpeechInput onTranscript={setQuestion} />
              <button
                className="button-primary"
                disabled={sending || question.trim().length < 2}
              >
                <Send size={18} />
                {sending ? "Sending…" : "Send question"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}
