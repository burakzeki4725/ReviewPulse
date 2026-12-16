// The only place the frontend talks to the backend. Pages call these functions,
// never fetch() directly, so endpoint changes stay in this file.

import type { Analysis, AnalysisSummary, PendingState, Review, Status, Task } from './types';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

// The local ReviewPulse API exposes project 1.
export const DEFAULT_PROJECT_ID = 1;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

const SESSION = 'reviewpulse.session';

export const hasSession = () => Boolean(sessionStorage.getItem(SESSION));

export function signOut() {
  sessionStorage.removeItem(SESSION);
  window.location.reload();
}

export async function signIn(email: string, password: string) {
  const result = await request<{ access_token: string }>('/api/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  });
  sessionStorage.setItem(SESSION, result.access_token);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = path === '/api/auth/login' ? null : sessionStorage.getItem(SESSION);
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers,
        ...(token ? { Authorization: 'Bearer ' + token } : {}) },
    });
  } catch {
    throw new ApiError(0, `Backend unreachable at ${BASE}. Is FastAPI running?`);
  }
  if (res.status === 401 && token && token === sessionStorage.getItem(SESSION)) {
    sessionStorage.removeItem(SESSION);
    window.dispatchEvent(new Event('reviewpulse:expired'));
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (typeof body?.detail === 'string') detail = body.detail;
    } catch {}
    throw new ApiError(res.status, `API error ${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

const project = (id: number) => `/api/projects/${id}`;

// ---- Real endpoints (exist in backend/main.py) ----

export const getTasks = (projectId = DEFAULT_PROJECT_ID) =>
  request<Task[]>(`${project(projectId)}/tasks`);

export const getReviews = (projectId = DEFAULT_PROJECT_ID) =>
  request<Review[]>(`${project(projectId)}/reviews`);

export const moveTask = (taskId: number, status: Status, projectId = DEFAULT_PROJECT_ID) =>
  request<Task>(`${project(projectId)}/tasks/${taskId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  });

export const getAnalyses = (projectId = DEFAULT_PROJECT_ID) =>
  request<Analysis[]>(`${project(projectId)}/analyses`);

export const getPending = (projectId = DEFAULT_PROJECT_ID) =>
  request<PendingState>(`${project(projectId)}/analyses/pending`);

export const analyzeReviews = (projectId = DEFAULT_PROJECT_ID) =>
  request<AnalysisSummary>(`${project(projectId)}/analyze`, { method: 'POST' });

export const retryPending = (projectId = DEFAULT_PROJECT_ID) =>
  request<AnalysisSummary | { status: 'idle'; pending_review_ids: number[] }>(
    `${project(projectId)}/analyses/retry`, { method: 'POST' },
  );

// Saved results may contain older values for reviews awaiting a retry.
export async function getReviewResults(projectId = DEFAULT_PROJECT_ID) {
  const [reviews, saved, queue] = await Promise.all([
    getReviews(projectId), getAnalyses(projectId), getPending(projectId),
  ]);
  const pending = new Set(queue.pending_review_ids);
  const ids = new Set(reviews.map((r) => r.id));
  const analyses = new Map(
    saved.filter((a) => ids.has(a.review_id) && !pending.has(a.review_id)).map((a) => [a.review_id, a]),
  );
  return { reviews, analyses, pending };
}
