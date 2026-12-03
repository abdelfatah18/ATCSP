import { useState } from "react";
import { api } from "../api.js";

const REASONS = {
  bad_credentials: "اسم المستخدم أو كلمة المرور غلط",
  staff_account: "ده حساب موظف. ادخل من صفحة الموظفين.",
  customer_account: "ده حساب عميل. ادخل من صفحة العملاء.",
};

export default function Login({ portal, onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const staff = portal === "staff";

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const r = await api.login(username, password, portal);
    setBusy(false);
    if (r.data.success) onLogin(r.data);
    else setError(REASONS[r.data.reason] || "تعذر تسجيل الدخول");
  }

  return (
    <div className={`login-screen ${staff ? "staff" : ""}`}>
      <div className="login-hero">
        <div className="logo">{staff ? "🎧" : "📶"}</div>
        <h1>{staff ? "بوابة موظفي خدمة العملاء" : "أهلاً بيك في خدمتك"}</h1>
        <p>
          {staff
            ? "ادخل لمتابعة محادثات العملاء والرد عليهم"
            : "تابع رصيدك وباقتك، وكلّم خدمة العملاء في أي وقت"}
        </p>
      </div>

      <form className="login-card" onSubmit={submit}>
        <label>
          اسم المستخدم
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
          />
        </label>
        <label>
          كلمة المرور
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        <button disabled={busy}>{busy ? "..." : "دخول"}</button>
        <div className="err">{error}</div>
        <a className="switch" href={staff ? "/" : "/staff"}>
          {staff ? "دخول العملاء" : "دخول الموظفين"}
        </a>
      </form>
    </div>
  );
}
