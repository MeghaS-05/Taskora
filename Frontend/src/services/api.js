const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function getToken() {
  return localStorage.getItem("taskora_token");
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  } catch {
    throw new Error("Can't reach Taskora's backend. Check that FastAPI is running.");
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message = typeof data === "object" && data?.detail
      ? data.detail
      : `Request failed (${response.status}).`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  dashboard: () => request("/dashboard/overview"),
  askAI: (question, project_id) =>
    request("/ai/ask", {
      method: "POST",
      body: JSON.stringify({
        question,
        ...(project_id ? { project_id } : {}),
      }),
    }),
};

export { API_BASE_URL };
