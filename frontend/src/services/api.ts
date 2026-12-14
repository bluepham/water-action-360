const TOKEN_KEY = 'wa360_jwt_session';
const OFFLINE_DRAFTS_KEY = 'wa360_offline_activity_drafts';

export function getAuthToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY) || localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token: string | null): void {
  if (token) {
    sessionStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    sessionStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const resp = await fetch(path, { ...options, headers });
  if (!resp.ok) {
    let msg = `HTTP ${resp.status}`;
    try {
      const errJson = await resp.json();
      msg = errJson.detail || errJson.error?.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  const ct = resp.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    return resp.json() as Promise<T>;
  }
  return (resp as unknown) as T;
}

export async function uploadMediaFile(file: File): Promise<{ url: string; media_type: string }> {
  const fd = new FormData();
  fd.append('file', file);
  return apiFetch('/api/uploads/media', { method: 'POST', body: fd });
}

// PWA Offline Draft Helper (ONLY for temporary offline form drafts, synced to server DB upon reconnect)
export function saveOfflineActivityDraft(draft: Record<string, any>): void {
  const current = getOfflineActivityDrafts();
  current.push({ ...draft, saved_offline_at: new Date().toISOString() });
  localStorage.setItem(OFFLINE_DRAFTS_KEY, JSON.stringify(current));
}

export function getOfflineActivityDrafts(): Record<string, any>[] {
  try {
    return JSON.parse(localStorage.getItem(OFFLINE_DRAFTS_KEY) || '[]');
  } catch {
    return [];
  }
}

export async function syncOfflineActivityDrafts(): Promise<number> {
  const drafts = getOfflineActivityDrafts();
  if (!drafts.length || !navigator.onLine || !getAuthToken()) return 0;
  const remaining: Record<string, any>[] = [];
  let synced = 0;
  for (const d of drafts) {
    try {
      await apiFetch('/api/activities', { method: 'POST', body: JSON.stringify(d) });
      synced++;
    } catch {
      remaining.push(d);
    }
  }
  localStorage.setItem(OFFLINE_DRAFTS_KEY, JSON.stringify(remaining));
  return synced;
}
