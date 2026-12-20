import * as SecureStore from "expo-secure-store";

const TOKEN_KEY = "medibridge_access_token";
const REFRESH_KEY = "medibridge_refresh_token";
const EMERGENCY_CACHE_KEY = "medibridge_offline_emergency_profile";

export const API_URL = process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000/api/v1";

/** Tokens stored exclusively in hardware-backed SecureStore (Keychain / EncryptedSharedPreferences). */
export async function saveTokens(accessToken: string, refreshToken: string) {
  await SecureStore.setItemAsync(TOKEN_KEY, accessToken);
  await SecureStore.setItemAsync(REFRESH_KEY, refreshToken);
}

export async function getAccessToken(): Promise<string | null> {
  return SecureStore.getItemAsync(TOKEN_KEY);
}

export async function clearTokens() {
  await SecureStore.deleteItemAsync(TOKEN_KEY);
  await SecureStore.deleteItemAsync(REFRESH_KEY);
}

/** Cache ONLY minimal patient-approved emergency fields for offline viewing. */
export async function cacheMinimalEmergencyProfile(profile: Record<string, unknown>) {
  await SecureStore.setItemAsync(EMERGENCY_CACHE_KEY, JSON.stringify(profile));
}

export async function getCachedEmergencyProfile(): Promise<Record<string, unknown> | null> {
  const raw = await SecureStore.getItemAsync(EMERGENCY_CACHE_KEY);
  return raw ? JSON.parse(raw) : null;
}

export async function mobileApiFetch<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((init.headers as Record<string, string>) || {}),
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}
