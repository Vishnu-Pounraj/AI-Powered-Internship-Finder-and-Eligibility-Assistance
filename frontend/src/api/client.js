const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const TOKEN_KEY = "careerpilot_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (auth) {
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      `Cannot reach backend at ${API_BASE}. Make sure FastAPI is running.`,
      0
    );
  }

  if (res.status === 204) {
    return null;
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail =
      typeof data?.detail === "string"
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d) => d.msg).join(", ")
          : `Request failed (${res.status})`;
    throw new ApiError(detail, res.status);
  }
  return data;
}

export const api = {
  // Auth
  register: (payload) =>
    request("/auth/register", { method: "POST", body: payload, auth: false }),
  login: (payload) =>
    request("/auth/login", { method: "POST", body: payload, auth: false }),
  me: () => request("/auth/me"),

  // Profile
  getProfile: () => request("/profile/me"),
  createProfile: (payload) =>
    request("/profile/create", { method: "POST", body: payload }),
  updateProfile: (payload) =>
    request("/profile/update", { method: "PUT", body: payload }),

  // Internships
  listInternships: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/internships${suffix}`, { auth: false });
  },
  getInternship: (id) => request(`/internships/${id}`, { auth: false }),
  createInternship: (payload) =>
    request("/internships", { method: "POST", body: payload }),
  deleteInternship: (id) =>
    request(`/internships/${id}`, { method: "DELETE" }),
  reindexInternships: (force = false) =>
    request(`/internships/reindex?force=${force}`, { method: "POST" }),

  // Search & Eligibility
  semanticSearch: (payload) =>
    request("/search/semantic", { method: "POST", body: payload }),
  recommend: (payload) =>
    request("/search/recommend", { method: "POST", body: payload }),
  checkEligibility: (id) => request(`/eligibility/check/${id}`),
  explainEligibility: (id) => request(`/eligibility/explain/${id}`),

  // Agentic AI Copilot
  runAgent: (payload) =>
    request("/agent/assist", { method: "POST", body: payload }),
  agentHistory: (limit = 10) => request(`/agent/history?limit=${limit}`),

  // Application Tracker
  listApplications: (status) =>
    request(status ? `/applications?status=${status}` : "/applications"),
  saveApplication: (payload) =>
    request("/applications", { method: "POST", body: payload }),
  updateApplication: (internshipId, payload) =>
    request(`/applications/${internshipId}`, { method: "PATCH", body: payload }),
  deleteApplication: (internshipId) =>
    request(`/applications/${internshipId}`, { method: "DELETE" }),
};
