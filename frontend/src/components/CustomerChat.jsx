import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import MessageList from "./MessageList.jsx";

function statusText(s) {
  if (!s) return "";
  if (s.status === "closed") return "المحادثة انتهت";
  if (s.agent_assigned) return "مع موظف خدمة عملاء";
  if (s.status === "waiting")
    return s.handoff ? "في انتظار موظف..." : "في قائمة الانتظار...";
  return "متصل";
}

export default function CustomerChat() {
  const [sessionId, setSessionId] = useState(null);
  const [info, setInfo] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [booting, setBooting] = useState(true);
  const lastId = useRef(0);

  const load = useCallback(async (id, reset = false) => {
    if (reset) lastId.current = 0;
    const r = await api.messages(id, lastId.current);
    if (!r.ok) return;
    setInfo(r.data);
    if (r.data.messages.length) {
      lastId.current = r.data.messages[r.data.messages.length - 1].id;
      setMessages((prev) => {
        const known = new Set(prev.map((m) => m.id));
        const fresh = r.data.messages.filter((m) => !known.has(m.id));
        if (!fresh.length) return prev;
        // the saved copy of the customer's message replaces the temp bubble
        const keep = fresh.some((m) => m.sender === "user")
          ? prev.filter((m) => !String(m.id).startsWith("tmp-"))
          : prev;
        return [...keep, ...fresh];
      });
    }
  }, []);

  const start = useCallback(async () => {
    setError("");
    setMessages([]);
    setBooting(true);
    // Resume an unfinished chat if there is one, otherwise open a new one.
    const list = await api.sessions();
    const open = list.ok && list.data.find((s) => s.status !== "closed");
    let id = open?.id;
    if (!id) {
      const r = await api.startChat();
      if (!r.ok) {
        setError(r.data.error || "تعذر بدء المحادثة");
        setBooting(false);
        return;
      }
      id = r.data.session_id;
    }
    setSessionId(id);
    await load(id, true);
    setBooting(false);
  }, [load]);

  // boot once, then poll for new messages (agent replies, queue changes)
  useEffect(() => {
    start();
  }, [start]);
  usePolling(
    () => sessionId && info?.status !== "closed" && load(sessionId),
    3000,
    !!sessionId,
  );

  async function send(e) {
    e.preventDefault();
    const message = text.trim();
    if (!message || !sessionId || sending) return;
    setText("");
    setError("");
    setSending(true);
    // show the customer's message right away
    const temp = { id: `tmp-${Date.now()}`, sender: "user", content: message };
    setMessages((prev) => [...prev, temp]);
    const r = await api.send(sessionId, message);
    setSending(false);
    if (!r.ok) setError(r.data.error || "حصلت مشكلة، جرّب تاني");
    // fetch the saved messages (this also replaces the temporary bubble)
    await load(sessionId);
    setMessages((prev) => prev.filter((m) => m.id !== temp.id));
  }

  async function end() {
    if (!sessionId || !confirm("تنهي المحادثة؟")) return;
    await api.closeChat(sessionId);
    await load(sessionId);
  }

  async function newChat() {
    setSessionId(null);
    setInfo(null);
    await start();
  }

  const closed = info?.status === "closed";

  return (
    <div className="chatpane">
      <div className="chat-status">
        <span className="dot" /> {booting ? "..." : statusText(info)}
      </div>

      <MessageList messages={messages} mine="user" typing={sending} />
      {error && <div className="err">{error}</div>}

      {closed ? (
        <div className="composer">
          <button onClick={newChat}>محادثة جديدة</button>
        </div>
      ) : (
        <form className="composer" onSubmit={send}>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="اكتب رسالتك..."
            disabled={booting}
            autoFocus
          />
          <button disabled={sending || booting || !text.trim()}>إرسال</button>
          <button type="button" className="ghost" onClick={end} disabled={booting}>
            إنهاء
          </button>
        </form>
      )}
    </div>
  );
}
