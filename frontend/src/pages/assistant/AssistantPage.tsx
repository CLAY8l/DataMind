import { Bot, Database, LoaderCircle, MessageSquareText, Send, Sparkles, UserRound } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { AssistantArtifacts } from "../../components/assistant/AssistantArtifacts";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button, ButtonLink } from "../../components/ui/button";
import { Card, CardContent } from "../../components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/feedback";
import { useAuth } from "../../contexts/AuthContext";
import { useDatasets } from "../../contexts/DatasetContext";
import { getApiError } from "../../services/api/errors";
import { createConversation, getConversation, sendMessage } from "../../services/assistant/assistantService";
import type { ConversationMessage, ToolResult } from "../../types/assistant";

const suggestedQuestions = [
  "What are the most important patterns in this dataset?",
  "Which categories have the highest values?",
  "Are there any unusual or missing values?",
];

export function AssistantPage() {
  const { datasets } = useDatasets();
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const initialDatasetId = searchParams.get("dataset") ?? "";
  const [datasetId, setDatasetId] = useState(initialDatasetId);
  const [conversationId, setConversationId] = useState("");
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [latestResults, setLatestResults] = useState<ToolResult[]>([]);
  const [draft, setDraft] = useState("");
  const [loadingConversation, setLoadingConversation] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!datasets.length) {
      setDatasetId("");
      return;
    }
    if (!datasets.some((dataset) => dataset.dataset_id === datasetId)) {
      setDatasetId(datasets[0].dataset_id);
    }
  }, [datasets, datasetId]);

  useEffect(() => {
    let active = true;
    setError("");
    setMessages([]);
    setLatestResults([]);
    setConversationId("");
    if (!datasetId || !user) return;
    setLoadingConversation(true);
    const userId = user.id;

    async function loadOrCreate() {
      const key = `datamind.conversation.${userId}.${datasetId}`;
      const storedId = localStorage.getItem(key);
      if (storedId) {
        try {
          const conversation = await getConversation(storedId);
          if (active) {
            setConversationId(conversation.conversation_id);
            setMessages(conversation.messages);
          }
          return;
        } catch {
          localStorage.removeItem(key);
        }
      }
      const conversation = await createConversation(datasetId);
      localStorage.setItem(key, conversation.conversation_id);
      if (active) setConversationId(conversation.conversation_id);
    }

    loadOrCreate()
      .catch((reason: unknown) => {
        if (active) setError(getApiError(reason));
      })
      .finally(() => {
        if (active) setLoadingConversation(false);
      });
    return () => {
      active = false;
    };
  }, [datasetId, user]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, sending]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || !conversationId || !datasetId || sending) return;
    setError("");
    setDraft("");
    setSending(true);
    try {
      const response = await sendMessage(conversationId, datasetId, message);
      const conversation = await getConversation(response.conversation_id);
      setMessages(conversation.messages);
      setLatestResults(response.tool_results);
    } catch (reason) {
      setDraft(message);
      setError(getApiError(reason));
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="DataMind AI"
        title="AI Assistant"
        description="Ask natural-language questions about your dataset and get answers grounded in its analysis."
        action={
          datasets.length > 0 ? (
            <div className="relative min-w-48">
              <Database className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <select
                aria-label="Select dataset"
                value={datasetId}
                onChange={(event) => setDatasetId(event.target.value)}
                className="h-10 w-full appearance-none rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm text-slate-700 focus:border-brand-500 focus:outline-none"
              >
                {datasets.map((dataset) => (
                  <option key={dataset.dataset_id} value={dataset.dataset_id}>
                    {dataset.name}
                  </option>
                ))}
              </select>
            </div>
          ) : undefined
        }
      />
      {datasets.length === 0 ? (
        <Card>
          <CardContent>
            <EmptyState
              icon={<Bot className="h-6 w-6" />}
              title="Start with a dataset"
              description="Upload and register a dataset before asking the assistant to analyze it."
              action={
                <ButtonLink to="/datasets">Go to datasets</ButtonLink>
              }
            />
          </CardContent>
        </Card>
      ) : (
        <Card className="flex h-[min(720px,calc(100vh-235px))] min-h-[480px] flex-col overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-500 text-white">
                <Bot className="h-[18px] w-[18px]" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-800">DataMind Assistant</p>
                <p className="text-[11px] text-slate-500">Answers grounded in your selected dataset</p>
              </div>
            </div>
            <span className="hidden items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-[10px] font-medium text-emerald-700 sm:flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Connected
            </span>
          </div>
          <div ref={scrollRef} className="flex-1 space-y-5 overflow-y-auto bg-slate-50/50 px-4 py-5 sm:px-7">
            {loadingConversation ? (
              <LoadingState label="Loading conversation..." />
            ) : error && !conversationId ? (
              <ErrorState message={error} />
            ) : messages.length === 0 ? (
              <div className="mx-auto max-w-xl py-12 text-center">
                <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="mt-4 text-lg font-semibold text-slate-900">
                  What would you like to discover?
                </h2>
                <p className="mt-2 text-sm text-slate-500">
                  Ask a question about the columns, patterns, or KPIs in your data.
                </p>
                <div className="mt-6 grid gap-2 sm:grid-cols-3">
                  {suggestedQuestions.map((question) => (
                    <button
                      key={question}
                      onClick={() => setDraft(question)}
                      className="rounded-xl border border-slate-200 bg-white p-3 text-left text-xs leading-5 text-slate-600 transition hover:border-brand-200 hover:bg-brand-50/50"
                    >
                      <MessageSquareText className="mb-2 h-4 w-4 text-brand-500" />
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <div
                  key={message.message_id}
                  className={`flex gap-3 ${message.role === "user" ? "flex-row-reverse" : ""}`}
                >
                  <div
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl ${
                      message.role === "assistant"
                        ? "bg-gradient-to-br from-blue-500 to-violet-500 text-white"
                        : "bg-slate-200 text-slate-600"
                    }`}
                  >
                    {message.role === "assistant" ? (
                      <Bot className="h-4 w-4" />
                    ) : (
                      <UserRound className="h-4 w-4" />
                    )}
                  </div>
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-6 ${
                      message.role === "assistant"
                        ? "rounded-tl-sm bg-white text-slate-700 shadow-sm"
                        : "rounded-tr-sm bg-brand-600 text-white"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{message.content}</p>
                    {message.status === "failed" && (
                      <p className="mt-1 text-xs text-rose-600">This response did not complete.</p>
                    )}
                    {message.role === "assistant" &&
                      message === messages[messages.length - 1] && (
                        <AssistantArtifacts results={latestResults} />
                      )}
                  </div>
                </div>
              ))
            )}
            {sending && (
              <div className="flex gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-500 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="flex items-center gap-2 rounded-2xl rounded-tl-sm bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">
                  <LoaderCircle className="h-4 w-4 animate-spin text-brand-600" />
                  Analyzing your question...
                </div>
              </div>
            )}
          </div>
          {error && conversationId && (
            <div role="alert" className="border-t border-rose-100 bg-rose-50 px-5 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}
          <form onSubmit={submit} className="border-t border-slate-100 bg-white p-4 sm:px-6">
            <div className="flex items-end gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 focus-within:border-brand-400 focus-within:ring-2 focus-within:ring-brand-500/10">
              <textarea
                aria-label="Ask the assistant"
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder="Ask a question about your data..."
                rows={1}
                className="max-h-28 min-h-9 flex-1 resize-y bg-transparent py-2 text-sm text-slate-800 outline-none placeholder:text-slate-400"
                disabled={!conversationId || loadingConversation || sending}
              />
              <Button
                type="submit"
                size="icon"
                aria-label="Send message"
                disabled={!draft.trim() || !conversationId || sending}
                className="h-9 w-9 shrink-0"
              >
                {sending ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </Button>
            </div>
            <p className="mt-2 text-center text-[10px] text-slate-400">
              AI responses are generated from the connected dataset. Verify critical decisions against source data.
            </p>
          </form>
        </Card>
      )}
    </>
  );
}
