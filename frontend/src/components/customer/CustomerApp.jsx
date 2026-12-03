import { useCallback, useState } from "react";
import { api } from "../../api.js";
import { usePolling } from "../../usePolling.js";
import Home from "./Home.jsx";
import Plans from "./Plans.jsx";
import Complaints from "./Complaints.jsx";
import CustomerChat from "../CustomerChat.jsx";

const TABS = [
  { id: "home", icon: "🏠", label: "الرئيسية" },
  { id: "plans", icon: "📦", label: "الباقات" },
  { id: "complaints", icon: "📝", label: "الشكاوي" },
  { id: "chat", icon: "💬", label: "المساعدة" },
];

export default function CustomerApp({ user, onLogout }) {
  const [tab, setTab] = useState("home");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    const r = await api.overview();
    if (r.ok) {
      setData(r.data);
      setError("");
    } else {
      setError(r.data.error || "تعذر تحميل بياناتك");
    }
  }, []);

  usePolling(load, 30000);

  function goto(next) {
    setTab(next);
    if (next !== "chat") load(); // chat may have renewed the package
  }

  return (
    <div className="app">
      <header className="app-head">
        <div>
          <span className="small">أهلاً</span>
          <h1>{data?.customer.name || user.display_name}</h1>
          {data && <span className="small phone">{data.customer.phone}</span>}
        </div>
        <button className="ghost light" onClick={onLogout}>خروج</button>
      </header>

      <main className={`app-body ${tab === "chat" ? "is-chat" : ""}`}>
        {error && <div className="banner warn">{error}</div>}
        {!data && !error && <div className="muted center-text">جاري التحميل...</div>}

        {data && tab === "home" && <Home data={data} reload={load} goto={goto} />}
        {data && tab === "plans" && <Plans data={data} />}
        {data && tab === "complaints" && <Complaints data={data} reload={load} />}
        {tab === "chat" && <CustomerChat />}
      </main>

      <nav className="tabbar">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={t.id === tab ? "on" : ""}
            onClick={() => goto(t.id)}
          >
            <span>{t.icon}</span>
            {t.label}
          </button>
        ))}
      </nav>
    </div>
  );
}
