import React, { useState } from "react";
import { Bot, Send, Sparkles, X, Loader2 } from "lucide-react";
import { api } from "../api/client";
import type { ChatTurn } from "../types/api";

interface MessageItem extends ChatTurn {
  meta?: string;
  setupHint?: string | null;
}

const STARTER_PROMPTS = [
  "Show active flood danger alerts in Nepal right now",
  "Summarize Kaski landslides and flood history",
  "Which 5 districts have the highest disasters?",
  "How does the Random Forest model avoid data leakage?",
];

export function AiAssistantDrawer() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<MessageItem[]>([
    {
      role: "assistant",
      content:
        "Namaste! I am the NDI-CRP Open-Source AI Disaster Assistant. Ask me about Nepal districts, floods, landslides, live NDRRMA/DHM river danger alerts, or our Random Forest model (English or Romanized Nepali).",
      meta: "Grounded DB + OpenAI-Compatible LLM Ready",
    },
  ]);

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    const historyPayload: ChatTurn[] = messages.slice(-6).map((m) => ({
      role: m.role,
      content: m.content,
    }));
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setSending(true);

    try {
      const res = await api.chatAssistant({
        message: trimmed,
        history: historyPayload,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          meta: `${res.model_name} • ${res.provider_used}`,
          setupHint: res.setup_hint,
        },
      ]);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to reach AI assistant";
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${msg}`,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void sendMessage(input);
  };

  return (
    <>
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open AI Disaster Assistant"
          className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 rounded-full bg-slate-900 px-4 py-3 text-sm font-semibold text-white shadow-lg transition hover:bg-blue-600"
        >
          <Bot className="h-5 w-5 text-sky-400" />
          AI Assistant
        </button>
      )}

      {open && (
        <div
          role="dialog"
          aria-label="AI Disaster Assistant"
          className="fixed bottom-4 right-4 z-50 flex h-[540px] w-[92vw] max-w-md flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        >
          {/* Header */}
          <div className="flex items-center justify-between bg-slate-900 px-4 py-3 text-white">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-sky-400" />
              <div>
                <h2 className="text-sm font-bold">NDI-CRP Open-Source AI Assistant</h2>
                <p className="text-[11px] text-slate-300">OpenAI-Compatible (Ollama / Llama 3.2) + Live DB Context</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close AI Assistant"
              className="rounded-lg p-1 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-3.5 text-xs">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                <div
                  className={`max-w-[88%] whitespace-pre-line rounded-xl px-3.5 py-2.5 leading-relaxed shadow-sm ${
                    m.role === "user"
                      ? "bg-blue-600 text-white"
                      : "border border-slate-200 bg-white text-slate-800"
                  }`}
                >
                  {m.content}
                </div>
                {m.meta && <span className="mt-1 px-1 text-[10px] text-slate-400">{m.meta}</span>}
                {m.setupHint && (
                  <div className="mt-1.5 max-w-[88%] rounded-lg border border-sky-200 bg-sky-50 p-2 text-[10px] text-sky-900">
                    <strong>Open-Source LLM Tip:</strong> {m.setupHint}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="flex items-center gap-2 text-slate-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Querying database & assistant...
              </div>
            )}
          </div>

          {/* Quick Starter Chips */}
          <div className="flex gap-1.5 overflow-x-auto border-t border-slate-100 bg-white px-3 py-2">
            {STARTER_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => void sendMessage(q)}
                className="shrink-0 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Input */}
          <form onSubmit={handleSubmit} className="flex items-center gap-2 border-t border-slate-200 bg-white p-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about Nepal districts, live alerts, ML..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              aria-label="Send message"
              className="inline-flex items-center justify-center rounded-lg bg-blue-600 p-2 text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
