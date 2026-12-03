import { useState } from "react";
import { api } from "../../api.js";

const STATUS = { open: "مفتوحة", closed: "تم الحل" };

export default function Complaints({ data, reload }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    const r = await api.createComplaint(title, description);
    setBusy(false);
    if (r.ok) {
      setTitle("");
      setDescription("");
      setMsg({ ok: true, text: "تم تسجيل الشكوى، هنتابعها معاك." });
      reload();
    } else {
      setMsg({ ok: false, text: r.data.error || "تعذر تسجيل الشكوى" });
    }
  }

  return (
    <>
      <form className="card form" onSubmit={submit}>
        <h2>شكوى جديدة</h2>
        <input
          placeholder="عنوان الشكوى"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={255}
          required
        />
        <textarea
          placeholder="اشرح المشكلة بالتفصيل"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={4}
          required
        />
        {msg && <div className={`banner ${msg.ok ? "ok" : "warn"}`}>{msg.text}</div>}
        <button disabled={busy || !title.trim() || !description.trim()}>
          {busy ? "..." : "إرسال الشكوى"}
        </button>
      </form>

      <h3 className="section">شكاويّ السابقة</h3>
      {data.complaints.length === 0 && (
        <div className="card muted">مفيش شكاوي سابقة.</div>
      )}
      {data.complaints.map((c) => (
        <div key={c.id} className="card complaint">
          <div className="plan-head">
            <strong>{c.title}</strong>
            <span className={`pill ${c.status === "closed" ? "ok" : ""}`}>
              {STATUS[c.status] || c.status}
            </span>
          </div>
          <p>{c.description}</p>
          <span className="muted small">
            {new Date(c.created_at).toLocaleString("ar-EG")}
          </span>
        </div>
      ))}
    </>
  );
}
