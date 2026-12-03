export default function Plans({ data }) {
  if (!data.packages.length) {
    return <div className="card muted">مفيش باقات متاحة دلوقتي.</div>;
  }

  return (
    <>
      {data.packages.map((p) => (
        <div key={p.id} className={`card plan ${p.current ? "current" : ""}`}>
          <div className="plan-head">
            <h2>{p.name}</h2>
            {p.current && <span className="pill ok">باقتك الحالية</span>}
          </div>
          <div className="plan-price">
            {Number(p.price).toLocaleString("ar-EG")} <small>ج.م</small>
            <span className="muted small"> / {p.validity_days.toLocaleString("ar-EG")} يوم</span>
          </div>
          <ul>
            <li>📶 {Number(p.data).toLocaleString("ar-EG")} جيجا إنترنت</li>
            <li>📞 {Number(p.minutes).toLocaleString("ar-EG")} دقيقة</li>
          </ul>
        </div>
      ))}
      <p className="muted small center-text">
        لتغيير الباقة كلّم خدمة العملاء من تبويب "المساعدة".
      </p>
    </>
  );
}
