const BASE = "/api";

function getToken() {
  return localStorage.getItem("token");
}

async function request(method, path, body, isForm = false) {
  const headers = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!isForm) headers["Content-Type"] = "application/json";

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: isForm ? body : body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401) {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    window.location.href = "/login";
    return;
  }

  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Error en la solicitud");
  return data;
}

export const api = {
  login: (email, password) => {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    return fetch(`${BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    }).then(async (r) => {
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Credenciales incorrectas");
      return d;
    });
  },

  me: () => request("GET", "/auth/me"),

  chat: (question, document_id = null) =>
    request("POST", "/chat/", { question, document_id }),

  history: (limit = 20) => request("GET", `/chat/history?limit=${limit}`),

  uploadDocument: (file, title) => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    return request("POST", "/documents/upload", form, true);
  },

  listDocuments: () => request("GET", "/documents/"),

  deleteDocument: (id) => request("DELETE", `/documents/${id}`),

  documentStatus: (id) => request("GET", `/documents/${id}/status`),
};
