export const API_BASE =
  typeof window !== "undefined"
    ? process.env.NEXT_PUBLIC_API_URL || "/api/v1"
    : process.env.INTERNAL_API_ORIGIN
      ? `${process.env.INTERNAL_API_ORIGIN}/api/v1`
      : "http://127.0.0.1:8000/api/v1";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("mb_access_token");
}

export function setStoredTokens(access: string, refresh: string) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem("mb_access_token", access);
  window.localStorage.setItem("mb_refresh_token", refresh);
}

export function clearStoredTokens() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem("mb_access_token");
  window.localStorage.removeItem("mb_refresh_token");
}

export async function apiFetch<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    const rawText = await res.text().catch(() => "");
    if (rawText) {
      try {
        const data = JSON.parse(rawText);
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || data);
      } catch {
        // Non-JSON response (typically HTML 404/500/502 when backend API origin is not configured or waking up)
        if (res.status === 502 || res.status === 504 || res.status === 500 || res.status === 404) {
          detail =
            `Backend API unreachable (HTTP ${res.status}). On Vercel, verify INTERNAL_API_ORIGIN points to your live Render backend URL (e.g. https://medical-report-storage-api.onrender.com) and redeploy.`;
        } else {
          detail = rawText.slice(0, 180);
        }
      }
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function verificationBadgeClass(status: string): string {
  switch (status) {
    case "clinician_verified":
    case "lab_verified":
    case "verified":
    case "clinician_reviewed":
      return "bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800";
    case "ai_extracted":
    case "ai_generated_unreviewed":
    case "pending_review":
      return "bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800";
    case "rejected":
    case "revoked":
      return "bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800";
    default:
      return "bg-sky-50 text-sky-700 border border-sky-200 dark:bg-sky-950/50 dark:text-sky-300 dark:border-sky-800";
  }
}

export function formatVerificationLabel(status: string): string {
  return status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
