const API = "http://localhost:8000";

export function getToken() {
  return localStorage.getItem("token") || "";
}

export function setToken(token) {
  localStorage.setItem("token", token);
}

export function clearToken() {
  localStorage.removeItem("token");
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.json) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const res = await fetch(`${API}${path}`, { ...options, headers });
  if (res.status === 401) {
    clearToken();
    if (!path.startsWith("/auth")) window.location.href = "/login";
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data.detail || JSON.stringify(data);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return null;
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

export const api = {
  login: (email, password) => request("/auth/login", { method: "POST", json: { email, password } }),
  skills: () => request("/skills"),
  jobs: () => request("/jobs"),
  job: (id) => request(`/jobs/${id}`),
  createJob: (body) => request("/jobs", { method: "POST", json: body }),
  createInterview: (jobId) => request(`/jobs/${jobId}/interview`, { method: "POST" }),
  interview: (id) => request(`/interviews/${id}`),
  candidate: (token) => request(`/candidate/${token}`),
  complete: (token) => request(`/candidate/${token}/complete`, { method: "POST" }),
};

export async function uploadAnswer(token, questionId, { blob, text }) {
  const form = new FormData();
  if (blob) form.append("audio", blob, "answer.webm");
  if (text) form.append("text", text);
  const res = await fetch(`${API}/candidate/${token}/questions/${questionId}/answer`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "Upload failed");
  }
  return res.json();
}

export async function fetchAudioUrl(path) {
  const res = await fetch(`${API}${path}`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (!res.ok) throw new Error("Could not load audio");
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}
