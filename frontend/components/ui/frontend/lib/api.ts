// The only place the frontend talks to the backend. Pages call these functions,
// never fetch() directly, so endpoint changes stay in this file.

import type { Analysis, Review, Status, Task } from './types';
import { mockAnalyses } from './mock';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

// Demo backend only has project 1. Becomes the selected project in Step 6 (login & projects).
export const DEFAULT_PROJECT_ID = 1;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers },
    });
  } catch {
    throw new ApiError(0, `Backend unreachable at ${BASE}. Is FastAPI running on port 8000?`);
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

// ---- Mocked until the backend has them ----

// TODO(Eylül/Ömer): replace with GET /api/projects/{id}/analyses (name to be agreed).
export const getAnalyses = async (_projectId = DEFAULT_PROJECT_ID): Promise<Analysis[]> => mockAnalyses;
