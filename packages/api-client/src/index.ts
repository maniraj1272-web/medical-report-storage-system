import type { AuthTokens } from "@medibridge/shared-types";

export interface ApiClientOptions {
  baseUrl: string;
  getToken: () => Promise<string | null> | string | null;
  onUnauthorized?: () => void;
}

export class MediBridgeApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

export function createApiClient(options: ApiClientOptions) {
  const baseUrl = options.baseUrl.replace(/\/$/, "");

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const token = await options.getToken();
    const headers = new Headers(init.headers || {});
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    const res = await fetch(`${baseUrl}${path}`, {
      ...init,
      headers,
      credentials: "include",
    });

    if (res.status === 401 && options.onUnauthorized) {
      options.onUnauthorized();
    }

    if (!res.ok) {
      let body: unknown = null;
      const rawText = await res.text().catch(() => "");
      if (rawText) {
        try {
          body = JSON.parse(rawText);
        } catch {
          body = rawText.slice(0, 180);
        }
      }
      const message =
        typeof body === "object" && body && "detail" in body
          ? String((body as { detail: unknown }).detail)
          : `Request failed with status ${res.status}`;
      throw new MediBridgeApiError(res.status, message, body);
    }

    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  return {
    request,
    login: (email: string, password: string, totp_code?: string) =>
      request<AuthTokens>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, totp_code }),
      }),
    getDashboard: () => request<Record<string, unknown>>("/patients/me/dashboard"),
    getTimeline: (params = "") => request<unknown[]>(`/records/timeline${params}`),
    getConsents: () => request<unknown[]>("/consents"),
    getEmergencyProfile: () => request<Record<string, unknown>>("/emergency/profile"),
    askAssistant: (question: string, language = "en", conversation_id?: string) =>
      request<Record<string, unknown>>("/ai/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ question, language, conversation_id }),
      }),
  };
}
