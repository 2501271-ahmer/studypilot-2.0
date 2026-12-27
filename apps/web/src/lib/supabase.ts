/**
 * Lightweight Supabase Auth client (GoTrue REST API).
 * SECURITY: Uses ONLY public anon key (NEXT_PUBLIC_SUPABASE_ANON_KEY).
 * Never store service_role keys or JWT secrets in frontend code.
 * Role/permission decisions are ALWAYS fetched from the FastAPI backend (/api/v1/auth/me).
 */

const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL || "").replace(/\/+$/, "");
const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";
const SESSION_KEY = "sp2_supabase_session";

export interface SupabaseSession {
  access_token: string;
  refresh_token: string;
  expires_at: number;
  user?: {
    id: string;
    email?: string;
    email_confirmed_at?: string;
  };
}

export function isSupabaseConfigured(): boolean {
  return Boolean(SUPABASE_URL && SUPABASE_ANON_KEY);
}

function getHeaders(accessToken?: string): Record<string, string> {
  const h: Record<string, string> = {
    apikey: SUPABASE_ANON_KEY,
    "Content-Type": "application/json",
  };
  if (accessToken) h["Authorization"] = `Bearer ${accessToken}`;
  return h;
}

export function getStoredSession(): SupabaseSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as SupabaseSession;
  } catch {
    return null;
  }
}

export function saveSession(session: SupabaseSession | null): void {
  if (typeof window === "undefined") return;
  if (!session) {
    localStorage.removeItem(SESSION_KEY);
    localStorage.removeItem("sp2_token");
    return;
  }
  localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  localStorage.setItem("sp2_token", session.access_token);
}

export async function supabaseSignUp(email: string, password: string, fullName: string) {
  const res = await fetch(`${SUPABASE_URL}/auth/v1/signup`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({
      email: email.trim().toLowerCase(),
      password,
      data: { full_name: fullName.trim() }, // SECURITY: never pass role from frontend
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.msg || data.error_description || data.message || "Sign up failed");
  if (data.access_token) {
    const session: SupabaseSession = {
      access_token: data.access_token,
      refresh_token: data.refresh_token || "",
      expires_at: Math.floor(Date.now() / 1000) + (data.expires_in || 3600),
      user: data.user,
    };
    saveSession(session);
    return { session, needsEmailVerification: false };
  }
  return { session: null, needsEmailVerification: true };
}

export async function supabaseSignIn(email: string, password: string): Promise<SupabaseSession> {
  const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data.access_token) {
    throw new Error(data.error_description || data.msg || "Invalid email or password");
  }
  const session: SupabaseSession = {
    access_token: data.access_token,
    refresh_token: data.refresh_token || "",
    expires_at: Math.floor(Date.now() / 1000) + (data.expires_in || 3600),
    user: data.user,
  };
  saveSession(session);
  return session;
}

export async function supabaseRefreshSession(): Promise<SupabaseSession | null> {
  const current = getStoredSession();
  if (!current?.refresh_token || !isSupabaseConfigured()) return null;
  const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=refresh_token`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ refresh_token: current.refresh_token }),
  });
  if (!res.ok) {
    saveSession(null);
    return null;
  }
  const data = await res.json().catch(() => ({}));
  if (!data.access_token) return null;
  const session: SupabaseSession = {
    access_token: data.access_token,
    refresh_token: data.refresh_token || current.refresh_token,
    expires_at: Math.floor(Date.now() / 1000) + (data.expires_in || 3600),
    user: data.user || current.user,
  };
  saveSession(session);
  return session;
}

export async function supabaseSignOut(): Promise<void> {
  const current = getStoredSession();
  if (current?.access_token && isSupabaseConfigured()) {
    await fetch(`${SUPABASE_URL}/auth/v1/logout`, {
      method: "POST",
      headers: getHeaders(current.access_token),
    }).catch(() => {});
  }
  saveSession(null);
}

export async function supabaseRequestPasswordReset(email: string, redirectTo?: string): Promise<void> {
  const res = await fetch(`${SUPABASE_URL}/auth/v1/recover`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ email: email.trim().toLowerCase(), redirect_to: redirectTo }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.msg || data.error_description || "Could not send password reset email");
  }
}

export function hasPermission(userPermissions: string[] | undefined, required: string): boolean {
  return Boolean(userPermissions && userPermissions.includes(required));
}

export function hasRole(userRole: string | undefined, allowedRoles: string[]): boolean {
  return Boolean(userRole && allowedRoles.includes(userRole));
}
