import { getToken } from "./session";

const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

let onUnauthorized = null;
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

async function call(path, body, method) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(BASE + path, {
    method: method ?? (body ? "POST" : "GET"),
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let detail = "";
    try { detail = (await res.json()).detail; } catch { /* no JSON body */ }
    if (res.status === 401 && path !== "/auth/google") onUnauthorized?.(); // an expired session, not a failed Google sign-in
    const err = new Error(typeof detail === "string" && detail ? detail : `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

const qs = (params) => {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (Array.isArray(v) ? v.length : v) q.set(k, Array.isArray(v) ? v.join(",") : v);
  });
  return q.toString();
};

export const api = {
  createUser: (name, topics) => call("/users", { name, topics }),
  authConfig: () => call("/auth/config"),
  google: (credential) => call("/auth/google", { credential }),
  me: () => call("/auth/me"),
  concepts: () => call("/concepts"),
  getTopics: (user_id) => call(`/users/${user_id}/topics`),
  setTopics: (user_id, topics) => call(`/users/${user_id}/topics`, { topics }, "PUT"),
  diagnostic: (user_id, level) => call(`/diagnostic?${qs({ user_id, level: level && level !== "mixed" ? level : "" })}`),
  attempt: (user_id, question_id, choice) => call("/attempts", { user_id, question_id, choice }),
  explain: (user_id, question_id, choice) => call("/tutor/explain", { user_id, question_id, choice }),
  next: (user_id, concept_id, skip = [], level) => call(`/practice/next?${qs({ user_id, concept_id, skip, level: level && level !== "auto" ? level : "" })}`),
  insights: (user_id) => call(`/insights/${user_id}`),
  map: (user_id) => call(`/map/${user_id}`),
  history: (user_id) => call(`/history/${user_id}`),
  codeStatus: () => call("/code/status"),
  codeNext: (user_id, concept_id, skip = []) => call(`/code/next?${qs({ user_id, concept_id, skip })}`),
  codeSubmit: (user_id, code_question_id, code) => call("/code/submit", { user_id, code_question_id, code }),
  codeSolution: (user_id, code_question_id) => call("/code/solution", { user_id, code_question_id }),
};
