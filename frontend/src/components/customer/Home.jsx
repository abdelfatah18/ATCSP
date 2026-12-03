import { useState } from "react";
import { api } from "../../api.js";
import Ring from "./Ring.jsx";

const money = (v) =>
  Number(v).toLocaleString("ar-EG", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function Home({ data, reload, goto }) {
  const { subscription: sub, customer } = data;
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  async function renew() {
    if (!sub) return;
    const price = sub.package_price ? ` بسعر ${money(sub.package_price)} ج.م` : "";
    if (!confirm(`تجدد باقة ${sub.package_name}${price}؟`)) return;
    setBusy(true);
    setNotice(null);
    const r = await api.renew();
    setBusy(false);
    if (r.ok) {
      setNotice({ ok: true, text: "تم تجديد الباقة بنجاح ✅" });
      reload();
    } else {
      setNotice({ ok: false, text: r.data.error || "تعذر تجديد الباقة" });
    }
  }

  if (!sub) {
    return (
      <div className="card">
        <h2>مفيش اشتراك على حسابك</h2>
        <p className="muted">كلّم خدمة العملاء عشان نفعّل لك باقة.</p>
        <button onClick={() => goto("chat")}>كلّم خدمة العملاء</button>
      </div>
    );
  }

  const urgent = sub.days_left <= 3;

  return (
    <>
      {customer.status === "suspended" && (
        <div className="banner warn">حسابك موقوف حالياً. كلّم خدمة العملاء.</div>
      )}

      <section className="balance-card">
        <span>رصيدك الحالي</span>
        <strong>
          {money(sub.balance)} <small>ج.م</small>
        </strong>
      </section>

      <section className="card">
        <div className="plan-head">
          <div>
            <span className="muted small">باقتك</span>
            <h2>{sub.package_name}</h2>
          </div>
          {sub.package_price && (
            <span className="pill">{money(sub.package_price)} ج.م</span>
          )}
        </div>

        <div className="rings">
          <Ring
            value={sub.remaining_data}
            max={sub.data_capacity || sub.remaining_data || 1}
            label="الإنترنت المتبقي"
            unit="جيجا"
            color="var(--brand)"
          />
          <Ring
            value={sub.remaining_minutes}
            max={sub.minutes_capacity || sub.remaining_minutes || 1}
            label="الدقائق المتبقية"
            unit="دقيقة"
            color="var(--blue)"
          />
        </div>

        <div className={`renewal ${urgent ? "urgent" : ""}`}>
          <div>
            <span className="small muted">موعد التجديد</span>
            <strong>{new Date(sub.renewal_date).toLocaleDateString("ar-EG", { day: "numeric", month: "long", year: "numeric" })}</strong>
          </div>
          <span className="days">
            {sub.days_left > 0 ? `باقي ${sub.days_left.toLocaleString("ar-EG")} يوم` : "موعد التجديد جه"}
          </span>
        </div>

        {notice && (
          <div className={`banner ${notice.ok ? "ok" : "warn"}`}>{notice.text}</div>
        )}
        <button onClick={renew} disabled={busy || customer.status !== "active"}>
          {busy ? "..." : "جدد الباقة دلوقتي"}
        </button>
      </section>

      <section className="actions">
        <button className="tile" onClick={() => goto("chat")}>
          <span>💬</span>
          كلّم خدمة العملاء
        </button>
        <button className="tile" onClick={() => goto("complaints")}>
          <span>📝</span>
          شكاوي ({data.complaints.filter((c) => c.status === "open").length.toLocaleString("ar-EG")} مفتوحة)
        </button>
        <button className="tile" onClick={() => goto("plans")}>
          <span>📦</span>
          الباقات المتاحة
        </button>
      </section>
    </>
  );
}
