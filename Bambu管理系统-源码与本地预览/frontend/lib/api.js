const BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
const TOKEN_KEY = "bambu_token";

let memoryToken = null;

export function setToken(token) {
  memoryToken = token;
  if (typeof window !== "undefined") {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  }
}

export function getToken() {
  if (!memoryToken && typeof window !== "undefined") {
    memoryToken = window.localStorage.getItem(TOKEN_KEY);
  }
  return memoryToken;
}

export async function api(path, options = {}) {
  const { method = "GET", body, ...rest } = options;
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    ...rest,
  });

  let data;
  try {
    data = await response.json();
  } catch {
    data = { detail: "服务返回了无法解析的响应" };
  }

  if (!response.ok) {
    if (response.status === 401 && path !== "/api/auth/login") {
      setToken(null);
      if (typeof window !== "undefined") window.location.href = "/login";
    }
    const error = new Error(data.detail || `请求失败（${response.status}）`);
    error.status = response.status;
    throw error;
  }
  return data;
}
