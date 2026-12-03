import { useCallback, useRef, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import MessageList from "./MessageList.jsx";

export default function AgentDashboard({ user, onLogout }) {
  const [queue, setQueue] = useState([]);
  const [mine, setMine] = useState([]);
  const [selected, setSelected] = useState(null); // session id
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const lastId = useRef(0);

  usePolling(async () => {
    const [q, m] = await Promise.all([api.agentQueue(), api.agentMyChats()]);
    if (q.ok) setQueue(q.data);
    if (m.ok) setMine(m.data);
  }, 4000);

  const loadMessages = useCallback(async (id) => {
    const r = await api.messages(id, lastId.current);
    if (!r.ok) return;
    if (r.data.messages.length) {
      lastId.current = r.data.messages[r.data.messages.length - 1].id;
      setMessages((prev) => {
        const known = new Set(prev.map((m) => m.id));
        const fresh = r.data.messages.filter((m) => !known.has(m.id));
        return fresh.length ? [...prev, ...fresh] : prev;
      });
    }
  }, []);

  usePolling(() => selected && loadMessages(selected), 2500, !!selected);

  function open(id) {
    lastId.current = 0;
    setMessages([]);
    setError("");
    setSelected(id);
  }

  async function claim(id) {
    const r = await api.agentClaim(id);
    if (!r.ok) {
      setError(r.data.error || "تعذر استلام المحادثة");
      return;
    }
    const m = await api.agentMyChats();
    if (m.ok) setMine(m.data);
    setQueue((q) => q.filter((s) => s.id !== id));
    open(id);
  }

  async function reply(e) {
    e.preventDefault();
    const message = text.trim();
    if (!message || !selected) return;
    setText("");
    const r = await api.agentReply(selected, message);
    if (!r.ok) setError(r.data.error || "تعذر إرسال الرد");
    await loadMessages(selected);
  }

  async function close() {
    if (!selected || !confirm("تقفل المحادثة؟")) return;
    const r = await api.agentClose(selected);
    if (!r.ok) {
      setError(r.data.error || "تعذر قفل المحادثة");
      return;
    }
    setMine((list) => list.filter((s) => s.id !== selected));
    setSelected(null);
    setMessages([]);
  }

  const current = mine.find((s) => s.id === selected);

  return (
    <div className="page wide">
      <header>
        <div>
          <h1>لوحة موظف خدمة العملاء</h1>
          <span className="muted">{user.display_name}</span>
        </div>
        <button className="ghost" onClick={onLogout}>خروج</button>
      </header>

      <div className="agent-grid">
        <aside className="card side">
          <h2>في الانتظار ({queue.length})</h2>
          {queue.length === 0 && <p className="muted">مفيش عملاء منتظرين</p>}
          {queue.map((s) => (
            <div key={s.id} className="item">
              <div>
                <strong>{s.customer_name}</strong>
                <div className="muted small">محادثة #{s.id}</div>
              </div>
              <button onClick={() => claim(s.id)}>استلام</button>
            </div>
          ))}

          <h2>محادثاتي ({mine.length})</h2>
          {mine.length === 0 && <p className="muted">مفيش محادثات حالياً</p>}
          {mine.map((s) => (
            <button
              key={s.id}
              className={`item link ${s.id === selected ? "on" : ""}`}
              onClick={() => open(s.id)}
            >
              <strong>{s.customer_name}</strong>
              <span className="muted small">#{s.id}</span>
            </button>
          ))}
        </aside>

        <section className="card chat">
          {!selected ? (
            <div className="center muted">اختار محادثة من القائمة</div>
          ) : (
            <>
              <div className="chat-head">
                <strong>{current?.customer_name || `محادثة #${selected}`}</strong>
                <button className="ghost" onClick={close}>قفل المحادثة</button>
              </div>
              <MessageList messages={messages} mine="agent" />
              {error && <div className="err">{error}</div>}
              <form className="composer" onSubmit={reply}>
                <input
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="اكتب ردك..."
                  autoFocus
                />
                <button disabled={!text.trim()}>إرسال</button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
