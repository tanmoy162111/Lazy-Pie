import { useState, useRef, useEffect, useCallback } from "react";

interface Message { role: "user" | "assistant"; content: string; }

export default function CEOChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [threadId] = useState(() => crypto.randomUUID());
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const handleSubmit = useCallback(async () => {
    const msg = input.trim();
    if (!msg || isStreaming) return;
    setInput("");
    setIsStreaming(true);
    setMessages((prev) => [...prev, { role: "user", content: msg }, { role: "assistant", content: "" }]);
    try {
      const resp = await fetch("/api/chat/ceo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg, thread_id: threadId }),
      });
      if (!resp.body) throw new Error("No response body");
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (data === "[DONE]") continue;
          try {
            const parsed = JSON.parse(data);
            if (parsed.token) {
              setMessages((prev) => { const n=[...prev]; const l=n[n.length-1]; if(l?.role==="assistant") n[n.length-1]={...l,content:l.content+parsed.token}; return n; });
            } else if (parsed.question) {
              setMessages((prev) => { const n=[...prev]; const l=n[n.length-1]; if(l?.role==="assistant") n[n.length-1]={...l,content:parsed.question}; return n; });
            } else if (parsed.error) {
              setMessages((prev) => { const n=[...prev]; const l=n[n.length-1]; if(l?.role==="assistant") n[n.length-1]={...l,content:`Error: ${parsed.error}`}; return n; });
            }
          } catch { /* ignore */ }
        }
      }
    } catch (err) {
      setMessages((prev) => { const n=[...prev]; const l=n[n.length-1]; if(l?.role==="assistant") n[n.length-1]={...l,content:`Error: ${String(err)}`}; return n; });
    } finally { setIsStreaming(false); }
  }, [input, isStreaming, threadId]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role==="user"?"justify-end":"justify-start"}`}>
            <div className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${m.role==="user"?"bg-blue-600 text-white":"bg-slate-800 text-slate-200"}`}>
              {m.content || (isStreaming && i===messages.length-1 ? "▊" : "")}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="p-3 border-t border-slate-800 flex gap-2">
        <input type="text" value={input} onChange={(e)=>setInput(e.target.value)}
          onKeyDown={(e)=>e.key==="Enter"&&handleSubmit()} disabled={isStreaming}
          placeholder="Type a project idea…"
          className="flex-1 bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none disabled:opacity-50" />
        <button onClick={handleSubmit} disabled={isStreaming||!input.trim()}
          className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm px-4 py-2 rounded">Send</button>
      </div>
    </div>
  );
}
