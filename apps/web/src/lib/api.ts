import { getStoredSession, isSupabaseConfigured, supabaseRefreshSession } from "./supabase";

const PROD_API_URL = "https://studypilot-20-api.vercel.app";

function getApiUrl(): string {
  const isVercel =
    typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app");
  const envUrl = (process.env.NEXT_PUBLIC_API_URL || "").trim().replace(/\/+$/, "");
  if (envUrl) {
    // On live Vercel domains, never let a stale localhost or retired 6rb3 URL break requests
    const isStaleOnProd =
      isVercel &&
      (envUrl.includes("localhost") ||
        envUrl.includes("127.0.0.1") ||
        envUrl.includes("studypilot-20-api-6rb3"));
    if (!isStaleOnProd) {
      return envUrl;
    }
  }
  if (isVercel) {
    return PROD_API_URL;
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

  const targetUrl = `${getApiUrl()}${path}`;
  let res: Response;
  try {
    res = await fetch(targetUrl, { ...options, headers });
  } catch (err: any) {
    throw new Error(`Could not reach ${getApiUrl()}. (${err?.message || "network/CORS error"})`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    if (typeof data.detail === "string") {
      msg = data.detail;
    } else if (Array.isArray(data.detail) && data.detail.length > 0) {
      const first = data.detail[0];
      const field = Array.isArray(first?.loc) ? String(first.loc[first.loc.length - 1] || "") : "";
      msg = first?.msg ? (field ? `${field}: ${first.msg}` : first.msg) : msg;
    }
    throw new Error(msg);
  }
  return data as T;
}
