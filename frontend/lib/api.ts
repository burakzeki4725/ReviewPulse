// The only place the frontend talks to the backend. Pages call these functions,
// never fetch() directly, so endpoint changes stay in this file.

import type { Analysis, AnalysisSummary, Category, Job, Member, PendingState, Project, Review, Status, Task, UploadResult, User } from './types';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

// The local ReviewPulse API seeds project 1. The project bar replaces this with the user's choice.
export const DEFAULT_PROJECT_ID = 1;

// Active project for every scoped call. Set by ProjectProvider; pages remount when it changes,
// so a late response from the previous project never lands on the new screen.
let activeProject = DEFAULT_PROJECT_ID;
export const setActiveProject = (id: number) => { activeProject = id; };
export const getActiveProject = () => activeProject;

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

// Creates the account and signs it in (the API returns a token on 201).
export async function signUp(email: string, password: string) {
  const result = await request<{ access_token: string }>('/api/auth/register', {
    method: 'POST', body: JSON.stringify({ email, password }),
  });
  sessionStorage.setItem(SESSION, result.access_token);
}

const PUBLIC = new Set(['/api/auth/login', '/api/auth/register']);

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = PUBLIC.has(path) ? null : sessionStorage.getItem(SESSION);
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      // FormData sets its own multipart boundary, so only JSON bodies get a content type.
      headers: { ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...init?.headers,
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
      // 422 validation errors arrive as a list: show their messages, not "Unprocessable Entity".
      else if (Array.isArray(body?.detail)) {
        detail = body.detail.map((e: { msg?: string }) => (e.msg ?? '').replace(/^Value error, /, '')).filter(Boolean).join(' ') || detail;
      }
    } catch {}
    throw new ApiError(res.status, `API error ${res.status}: ${detail}`);
  }
  // DELETE answers 204 with no body.
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const project = (id: number) => `/api/projects/${id}`;

// ---- Projects (the signed-in user's memberships) ----

export const getProjects = () => request<Project[]>('/api/projects');

export const createProject = (name: string, appId: string) =>
  request<Project>('/api/projects', { method: 'POST', body: JSON.stringify({ name, app_id: appId }) });

// ---- Real endpoints (exist in backend/main.py) ----

export const getTasks = (projectId = activeProject) =>
  request<Task[]>(`${project(projectId)}/tasks`);

export const getReviews = (projectId = activeProject) =>
  request<Review[]>(`${project(projectId)}/reviews`);

export const moveTask = (taskId: number, status: Status, projectId = activeProject) =>
  request<Task>(`${project(projectId)}/tasks/${taskId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  });

export const getAnalyses = (projectId = activeProject) =>
  request<Analysis[]>(`${project(projectId)}/analyses`);

export const getPending = (projectId = activeProject) =>
  request<PendingState>(`${project(projectId)}/analyses/pending`);

export const analyzeReviews = (projectId = activeProject) =>
  request<AnalysisSummary>(`${project(projectId)}/analyze`, { method: 'POST' });

export const retryPending = (projectId = activeProject) =>
  request<AnalysisSummary | { status: 'idle'; pending_review_ids: number[] }>(
    `${project(projectId)}/analyses/retry`, { method: 'POST' },
  );

// ---- Owner actions (Ömer's backend; all three are owner-only, 403 otherwise) ----

// Manual category correction. Success returns the Analysis with user_edited=true;
// 409 when the project is busy or the analysis changed, 422 for an unknown category.
export const correctCategory = (reviewId: number, category: Category, projectId = activeProject) =>
  request<Analysis>(`${project(projectId)}/reviews/${reviewId}/analysis/category`, {
    method: 'PATCH',
    body: JSON.stringify({ category }),
  });

// Saved results may contain older values for reviews awaiting a retry.
export async function getReviewResults(projectId = activeProject) {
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

// Assignee and deadline (and any other editable task field). due_date is YYYY-MM-DD or null;
// assignee_id must be an active project member or null.
export const updateTask = (
  taskId: number,
  changes: Partial<Pick<Task, 'assignee_id' | 'due_date' | 'title' | 'description' | 'priority' | 'category' | 'status'>>,
  projectId = activeProject,
) => request<Task>(`${project(projectId)}/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(changes) });

// Any member can add a card; only owners can delete one. Deleting keeps the linked reviews.
export const createTask = (
  task: Pick<Task, 'title' | 'description' | 'category' | 'priority' | 'assignee_id' | 'due_date'>,
  projectId = activeProject,
) => request<Task>(`${project(projectId)}/tasks`, { method: 'POST', body: JSON.stringify(task) });

export const deleteTask = (taskId: number, projectId = activeProject) =>
  request<void>(`${project(projectId)}/tasks/${taskId}`, { method: 'DELETE' });

// CSV/JSON upload (10 MB). Rows are saved at once (counts in the reply); analysis then runs as a job.
export function uploadReviews(file: File, projectId = activeProject) {
  const body = new FormData();
  body.append('file', file);
  return request<UploadResult>(`${project(projectId)}/reviews/upload`, { method: 'POST', body });
}

export const getJob = (jobId: string, projectId = activeProject) =>
  request<Job>(`${project(projectId)}/jobs/${jobId}`);

// ---- People ----

export const getMe = () => request<User>('/api/auth/me');

export const getMembers = (projectId = activeProject) => request<Member[]>(`${project(projectId)}/members`);
