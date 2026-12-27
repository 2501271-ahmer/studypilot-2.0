import { getStoredSession, isSupabaseConfigured, supabaseRefreshSession } from "./supabase";

function getApiUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/+$/, "");
  }
  if (typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app")) {
    return "https://studypilot-20-api.vercel.app";
  }
  return "http://127.0.0.1:8000";
}

export function getToken(): string {
  if (typeof window === "undefined") return "";
  if (isSupabaseConfigured()) {
    const s = getStoredSession();
    if (s?.access_token) return s.access_token;
  }
  return localStorage.getItem("sp2_token") || "";
}

export function setToken(t: string) {
  if (typeof window === "undefined") return;
  if (t) localStorage.setItem("sp2_token", t);
  else localStorage.removeItem("sp2_token");
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  let token = getToken();
  if (isSupabaseConfigured()) {
    const s = getStoredSession();
    const now = Math.floor(Date.now() / 1000);
    if (s && s.expires_at && s.expires_at - now < 60) {
      const refreshed = await supabaseRefreshSession();
      if (refreshed) token = refreshed.access_token;
    }
  }
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${getApiUrl()}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}
