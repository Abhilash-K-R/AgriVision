/**
 * Anonymous browser session identifier for scoping scan history locally
 * without requiring user accounts or collecting personal data.
 */

const SESSION_STORAGE_KEY = "agrivision_session_id";

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

function generateSessionId(): string {
  if (typeof globalThis.crypto !== "undefined" && typeof globalThis.crypto.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }
  return `sess_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Returns a persistent anonymous session ID for the current browser,
 * or null in non-DOM/restricted storage environments.
 */
export function getOrCreateSessionId(storage?: StorageLike | null): string | null {
  try {
    const store =
      storage !== undefined
        ? storage
        : typeof window !== "undefined" && window.localStorage
          ? window.localStorage
          : null;

    if (!store) return null;

    const existing = store.getItem(SESSION_STORAGE_KEY);
    if (existing && /^[A-Za-z0-9_-]{8,64}$/.test(existing)) {
      return existing;
    }

    const created = generateSessionId();
    store.setItem(SESSION_STORAGE_KEY, created);
    return created;
  } catch {
    return null;
  }
}
