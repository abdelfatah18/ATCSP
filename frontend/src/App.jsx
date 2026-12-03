import { useEffect, useState } from "react";
import { api } from "./api.js";
import Login from "./components/Login.jsx";
import CustomerApp from "./components/customer/CustomerApp.jsx";
import AgentDashboard from "./components/AgentDashboard.jsx";

// "/" is the customers' portal, "/staff" is the support employees' portal.
const portal = window.location.pathname.startsWith("/staff")
  ? "staff"
  : "customer";

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    (async () => {
      await api.initCsrf();
      const r = await api.me();
      if (r.ok) setUser(r.data);
      setReady(true);
    })();
  }, []);

  async function logout() {
    await api.logout();
    setUser(null);
  }

  if (!ready) return <div className="center muted">جاري التحميل...</div>;
  if (!user) return <Login portal={portal} onLogin={setUser} />;

  return user.is_staff ? (
    <AgentDashboard user={user} onLogout={logout} />
  ) : (
    <CustomerApp user={user} onLogout={logout} />
  );
}
