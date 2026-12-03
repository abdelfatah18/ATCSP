import { useEffect, useRef } from "react";

const LABELS = { agent: "موظف خدمة العملاء", ai: "المساعد" };

export default function MessageList({ messages, mine, typing }) {
  const end = useRef(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, typing]);

  return (
    <div className="log" aria-live="polite">
      {messages.map((m) => {
        if (m.sender === "system") {
          return (
            <div key={m.id} className="note">
              {m.content}
            </div>
          );
        }
        const isMine = m.sender === mine;
        return (
          <div key={m.id} className={`msg ${isMine ? "mine" : "theirs"} ${m.sender}`}>
            {!isMine && LABELS[m.sender] && (
              <span className="who">{LABELS[m.sender]}</span>
            )}
            {m.content}
          </div>
        );
      })}
      {typing && <div className="msg theirs ai typing">يكتب...</div>}
      <div ref={end} />
    </div>
  );
}
