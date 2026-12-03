// Thin client for the Django API (served through the Vite proxy at /api).

function csrfToken() {
  const m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

async function request(path, { method = "GET", body } = {}) {
  const res = await fetch("/api" + path, {
    method,
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
    },
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = {};
  try {
    data = await res.json();
  } catch {
    /* empty body */
  }

  return { ok: res.ok, status: res.status, data };
}

export const api = {
  // Django sets the csrftoken cookie when this page is requested.
  initCsrf: () => fetch("/api/chat/", { credentials: "same-origin" }),

  login: (username, password, portal) =>
    request("/users/login/", {
      method: "POST",
      body: { username, password, portal },
    }),
  logout: () => request("/users/logout/", { method: "POST" }),
  me: () => request("/users/me/"),

  // customer self-service
  overview: () => request("/crm/me/overview/"),
  renew: () => request("/crm/me/renew/", { method: "POST" }),
  createComplaint: (title, description) =>
    request("/crm/me/complaints/", {
      method: "POST",
      body: { title, description },
    }),

  // customer chat
  sessions: () => request("/chat/sessions/"),
  startChat: () => request("/chat/start/", { method: "POST" }),
  send: (session_id, message) =>
    request("/chat/send/", { method: "POST", body: { session_id, message } }),
  messages: (id, after = 0) =>
    request(`/chat/sessions/${id}/messages/?after=${after}`),
  closeChat: (id) => request(`/chat/sessions/${id}/close/`, { method: "POST" }),

  // agent
  agentQueue: () => request("/chat/agent/queue/"),
  agentMyChats: () => request("/chat/agent/my-chats/"),
  agentClaim: (id) =>
    request(`/chat/agent/chats/${id}/claim/`, { method: "POST" }),
  agentReply: (id, message) =>
    request(`/chat/agent/chats/${id}/reply/`, {
      method: "POST",
      body: { message },
    }),
  agentClose: (id) =>
    request(`/chat/agent/chats/${id}/close/`, { method: "POST" }),
};
