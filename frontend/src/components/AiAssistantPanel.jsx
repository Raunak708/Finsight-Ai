import React, { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, Trash2, User } from "lucide-react";
import { clearChatHistory, getChatHistory, sendChatMessage } from "../services/api";
import { extractApiError } from "../utils/format";
import MarkdownText from "./MarkdownText";

const STARTER_PROMPTS = [
  "Where did I overspend this month?",
  "How can I save 15% more?",
  "Explain my unusual transactions",
  "Compare my monthly income vs. expenses",
];

export default function AiAssistantPanel() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    let active = true;
    getChatHistory()
      .then((data) => {
        if (active) setMessages(data || []);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadingHistory(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSend = async (promptText) => {
    const text = (promptText ?? input).trim();
    if (!text || loading) return;

    setErrorMsg("");
    if (!promptText) setInput("");

    const optimisticUserMsg = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: text,
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setLoading(true);

    try {
      const response = await sendChatMessage(text);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUserMsg.id),
        response.user_message,
        response.assistant_message,
      ]);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      setErrorMsg(extractApiError(err, "Unable to reach FinSight AI assistant."));
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    try {
      await clearChatHistory();
      setMessages([]);
    } catch (err) {
      setErrorMsg(extractApiError(err, "Failed to clear chat history."));
    }
  };

  return (
    <div className="flex h-[calc(100vh-11rem)] min-h-[540px] flex-col rounded-2xl border border-slate-800/90 bg-surface-900 shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/90 px-5 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/15 ring-1 ring-indigo-500/30">
            <Sparkles className="h-4 w-4 text-indigo-400" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-white">FinSight AI Financial Assistant</h3>
            <p className="text-xs text-slate-400">
              Grounded in your live PostgreSQL transactions, categories, and anomalies
            </p>
          </div>
        </div>

        {messages.length > 0 && (
          <button
            onClick={handleClear}
            className="flex items-center gap-1.5 rounded-lg border border-slate-700/80 px-3 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800 hover:text-white"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear Chat
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 space-y-4 overflow-y-auto p-5">
        {loadingHistory ? (
          <p className="text-center text-xs text-slate-500">Loading conversation history...</p>
        ) : messages.length === 0 ? (
          <div className="mx-auto flex max-w-xl flex-col items-center justify-center py-8 text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-500/10 ring-1 ring-indigo-500/20">
              <Bot className="h-6 w-6 text-indigo-400" />
            </div>
            <h4 className="mt-4 text-base font-semibold text-white">
              Ask anything about your finances
            </h4>
            <p className="mt-1.5 text-xs text-slate-400">
              FinSight AI analyzes your uploaded income, category breakdowns, and flagged anomalies to give personalized insights.
            </p>
            <div className="mt-6 grid w-full grid-cols-1 gap-2.5 sm:grid-cols-2">
              {STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => handleSend(prompt)}
                  className="rounded-xl border border-slate-800 bg-surface-950/70 px-4 py-3 text-left text-xs font-medium text-slate-200 transition hover:border-indigo-500/40 hover:bg-surface-800"
                >
                  “{prompt}”
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {msg.role === "assistant" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-500/15 ring-1 ring-indigo-500/30">
                  <Bot className="h-4 w-4 text-indigo-400" />
                </div>
              )}

              <div
                className={`max-w-2xl rounded-2xl px-4 py-3 ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-sm text-white"
                    : "border border-slate-800 bg-surface-950/80 text-slate-100"
                }`}
              >
                {msg.role === "user" ? (
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                ) : (
                  <MarkdownText content={msg.content} />
                )}
              </div>

              {msg.role === "user" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-800 ring-1 ring-slate-700">
                  <User className="h-4 w-4 text-slate-300" />
                </div>
              )}
            </div>
          ))
        )}

        {loading && (
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-500/15 ring-1 ring-indigo-500/30">
              <Bot className="h-4 w-4 text-indigo-400" />
            </div>
            <div className="rounded-2xl border border-slate-800 bg-surface-950/80 px-4 py-3 text-xs text-slate-400">
              Analyzing your transactions...
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Starter prompt chips when chat already has messages */}
      {messages.length > 0 && (
        <div className="flex flex-wrap gap-2 border-t border-slate-800/70 px-5 py-2.5">
          {STARTER_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              onClick={() => handleSend(prompt)}
              disabled={loading}
              className="rounded-full border border-slate-800 bg-surface-950 px-3 py-1 text-[11px] text-slate-300 transition hover:border-indigo-500/40 hover:text-white disabled:opacity-50"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      {errorMsg && (
        <div className="mx-5 mb-2 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2 text-xs text-rose-200">
          {errorMsg}
        </div>
      )}

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="border-t border-slate-800/90 p-4"
      >
        <div className="flex items-center gap-2.5">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask FinSight AI about your spending, anomalies, or savings plan..."
            className="flex-1 rounded-xl border border-slate-700/80 bg-surface-950 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </div>
        <p className="mt-2 text-center text-[11px] text-slate-500">
          AI suggestions are informational guidance based on your uploaded transaction data.
        </p>
      </form>
    </div>
  );
}
