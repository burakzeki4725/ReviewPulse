// The only place the frontend talks to the backend. Pages call these functions,
// never fetch() directly, so endpoint changes stay in this file.

import type { Analysis, AnalyticsReport, Category, GeminiKeyStatus, Job, Member, PendingState, Priority, Project, Review, Status, Task, TaskNote, UploadResult, User } from './types';

const API_ORIGIN = process.env.NEXT_PUBLIC_API_URL;
const BASE = API_ORIGIN === '/' ? '' : API_ORIGIN || 'http://127.0.0.1:8000';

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
  const res = await send(path, init);
  // DELETE answers 204 with no body.
  return (res.status === 204 ? undefined : await res.json()) as T;
}

async function send(path: string, init?: RequestInit): Promise<Response> {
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
  return res;
}

const project = (id: number) => `/api/projects/${id}`;

// ---- Projects (the signed-in user's memberships) ----

export const getProjects = () => request<Project[]>('/api/projects');

export const createProject = (name: string, appId: string) =>
  request<Project>('/api/projects', { method: 'POST', body: JSON.stringify({ name, app_id: appId }) });

export const updateProject = (changes: Partial<Pick<Project, 'name' | 'auto_import'>>, projectId = activeProject) =>
  request<Project>(project(projectId), { method: 'PATCH', body: JSON.stringify(changes) });

// Removes the project with all its reviews, analyses and tasks.
export const deleteProject = (projectId = activeProject) => request<void>(project(projectId), { method: 'DELETE' });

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

export type TaskFilters = { category?: Category; priority?: Priority; assignee_id?: number; search?: string };

// The task list as CSV, using the board's filters.
export async function exportTasks(filters: TaskFilters, projectId = activeProject): Promise<Blob> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value !== undefined && value !== '') query.set(key, String(value));
  const res = await send(`${project(projectId)}/tasks/export.csv?${query}`);
  // The byte-order mark makes Excel read Turkish characters correctly.
  return new Blob(['\ufeff', await res.text()], { type: 'text/csv;charset=utf-8' });
}

// Dates are YYYY-MM-DD; leave either empty for an open range.
export const getAnalyticsReport = (from = '', to = '', projectId = activeProject) => {
  const query = new URLSearchParams();
  if (from) query.set('start_date', from);
  if (to) query.set('end_date', to);
  return request<AnalyticsReport>(`${project(projectId)}/analytics?${query}`);
};

// CSV/JSON upload (10 MB). Rows are saved at once (counts in the reply); analysis then runs as a job.
export function uploadReviews(file: File, projectId = activeProject) {
  const body = new FormData();
  body.append('file', file);
  return request<UploadResult>(`${project(projectId)}/reviews/upload`, { method: 'POST', body });
}

// Fetches the latest App Store reviews now instead of waiting for the hourly import. Follow with getJob().
export const importFromStore = (projectId = activeProject) =>
  request<{ job_id: string }>(`${project(projectId)}/reviews/import`, { method: 'POST' });

export const getJob = (jobId: string, projectId = activeProject) =>
  request<Job>(`${project(projectId)}/jobs/${jobId}`);

// A scheduled import or recovery may already be queued for the project. Wait for it instead of failing.
export async function queueAnalysis(mode: 'full' | 'incremental', projectId = activeProject) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await request<{ job_id: string }>(`${project(projectId)}/analysis?mode=${mode}`, { method: 'POST' });
    } catch (e) {
      const busy = e instanceof Error && e.message.includes('Another analysis mode is queued');
      if (!busy || attempt === 40) throw e;
      await new Promise((resolve) => setTimeout(resolve, 3000));
    }
  }
}

export async function waitForJob(jobId: string, projectId: number) {
  for (let attempt = 0; attempt < 600; attempt++) {
    const job = await getJob(jobId, projectId);
    if (job.status !== 'queued' && job.status !== 'running') return job;
    await new Promise((resolve) => setTimeout(resolve, 1500));
  }
  throw new Error('This job is still running. Return to the project later to see its results.');
}

// ---- People ----

export const getMe = () => request<User>('/api/auth/me');

export const getMembers = (projectId = activeProject) => request<Member[]>(`${project(projectId)}/members`);

// The teammate must already have an account.
export const addMember = (email: string, role: Member['role'], projectId = activeProject) =>
  request<Pick<Member, 'user_id' | 'project_id' | 'role'>>(`${project(projectId)}/members`, {
    method: 'POST', body: JSON.stringify({ email, role }),
  });

export const removeMember = (userId: number, projectId = activeProject) =>
  request<void>(`${project(projectId)}/members/${userId}`, { method: 'DELETE' });

// ---- Administration (403 unless the user is an administrator) ----

export const USERS_PER_PAGE = 100;

export const getUsers = (offset = 0) => request<User[]>(`/api/admin/users?offset=${offset}`);

export const setUserActive = (userId: number, active: boolean) =>
  request<User>(`/api/admin/users/${userId}`, { method: 'PATCH', body: JSON.stringify({ active }) });

export const getGeminiKeyStatus = () => request<GeminiKeyStatus>('/api/admin/gemini-key');

export const setGeminiKey = (key: string) =>
  request<void>('/api/admin/gemini-key', { method: 'PUT', body: JSON.stringify({ key }) });

export const getTaskReviews = (taskId: number, projectId = activeProject) =>
  request<Review[]>(`${project(projectId)}/tasks/${taskId}/reviews`);

export const getTaskNotes = (taskId: number, projectId = activeProject) =>
  request<TaskNote[]>(`${project(projectId)}/tasks/${taskId}/notes`);

export const addTaskNote = (taskId: number, text: string, projectId = activeProject) =>
  request<TaskNote>(`${project(projectId)}/tasks/${taskId}/notes`, { method: 'POST', body: JSON.stringify({ text }) });

export const getJobs = (projectId = activeProject) => request<Job[]>(`${project(projectId)}/jobs`);
