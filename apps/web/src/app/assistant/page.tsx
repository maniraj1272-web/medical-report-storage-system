"use client";

import React, { useState } from "react";
import { Bot, Send, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  citations?: any[];
}

const SAMPLES = [
  "Compare my previous and recent blood test results",
  "What medications are recorded in my latest prescription?",
  "Summarize my previous hospital visits",
  "What allergies are documented?",
  "Which documents should I take to my next consultation?",
];

export default function AssistantPage() {
  const { t, locale, setLocale, showToast } = useApp();
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [loading, setLoading] = useState(false);

  const send = async (q: string) => {
    if (!q.trim()) return;
    setMessages((m) => [...m, { role: "user", content: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch<any>("/ai/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ question: q, language: locale, conversation_id: conversationId }),
      });
      setConversationId(res.conversation_id);
      setMessages((m) => [...m, { role: "assistant", content: res.answer, citations: res.citations }]);
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell title={t("assistant")}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-200 bg-teal-50/70 px-4 py-2.5 text-xs text-teal-900 dark:border-teal-900 dark:bg-teal-950/30 dark:text-teal-200">
        <span className="inline-flex items-center gap-1.5">
          <Sparkles className="h-4 w-4" /> Patient-isolated RAG • Mock safe provider • Source-cited • Prompt-injection protected
        </span>
        <select
          value={locale}
          onChange={(e) => setLocale(e.target.value as any)}
          className="rounded-lg border border-teal-300 bg-white px-2 py-1 text-xs font-semibold dark:border-teal-800 dark:bg-slate-900"
        >
          <option value="en">English</option>
          <option value="hi">हिंदी</option>
          <option value="te">తెలుగు</option>
        </select>
      </div>

      <div className="mb-card flex min-h-[520px] flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto pb-4">
          {messages.length === 0 && (
            <div className="py-10 text-center">
              <Bot className="mx-auto h-10 w-10 text-teal-600" />
              <h2 className="mt-2 text-base font-bold">Ask about your authorized medical records</h2>
              <p className="mt-1 text-xs text-slate-500">Try a question below (English, Hindi, or Telugu supported).</p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {SAMPLES.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-full border border-slate-200 bg-slate-50 px-3.5 py-1.5 text-xs font-medium text-slate-700 hover:border-teal-400 hover:bg-teal-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-2xl rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${
                  m.role === "user"
                    ? "bg-teal-600 text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                }`}
              >
                {m.content}
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-3 space-y-1 border-t border-slate-200 pt-2 text-[11px] dark:border-slate-600">
                    <div className="font-bold text-slate-500 dark:text-slate-300">Sources:</div>
                    {m.citations.map((c: any, ci: number) => (
                      <div key={ci} className="text-teal-700 dark:text-teal-300">
                        • {c.document_title} ({c.hospital_name || "Facility"}, {c.document_date || "Date N/A"})
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <div className="text-xs text-slate-500">Searching authorized records...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="flex gap-2 border-t border-slate-100 pt-4 dark:border-slate-800"
        >
          <input
            className="mb-input flex-1"
            placeholder="Ask a question about your uploaded medical records..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button disabled={loading} type="submit" className="mb-btn-primary px-5">
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </AppShell>
  );
}
