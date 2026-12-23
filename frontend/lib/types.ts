// Mirrors backend/schemas.py and API_CONTRACT.md. Field names stay snake_case.
// When the backend schema changes, update this file in the same PR.

export const CATEGORIES = ['Crash/Bug', 'UX/UI', 'Billing/Subscription', 'Feature Request', 'Other'] as const;
export const SENTIMENTS = ['Positive', 'Neutral', 'Negative'] as const;
export const PRIORITIES = ['Critical', 'Moderate', 'Low'] as const;
export const STATUSES = ['To Do', 'In Progress', 'Resolved'] as const;

export type Category = (typeof CATEGORIES)[number];
export type Sentiment = (typeof SENTIMENTS)[number];
export type Priority = (typeof PRIORITIES)[number];
export type Status = (typeof STATUSES)[number];

export type Review = {
  id: number;
  rating: number; // 1–5
  title: string;
  text: string;
  date: string; // YYYY-MM-DD
  app_version: string;
  country: string;
  source: string;
};

export type Analysis = {
  review_id: number;
  category: Category;
  sentiment: Sentiment;
  score: number; // -1..1
  root_cause: string; // max 200 chars, "Not enough information" when unclear
  user_edited?: boolean; // true after a manual category correction (kept across re-analysis)
};

export type Task = {
  id: number;
  title: string;
  description: string;
  category: Category;
  priority: Priority;
  status: Status;
  review_ids: number[];
  assignee_id: number | null;
  due_date: string | null;
};

export type PendingState = {
  status: 'idle' | 'Pending analysis';
  pending_review_ids: number[];
};

export type AnalysisSummary = {
  status: 'success';
  total_reviews: number;
  total_analyses: number;
  total_clusters: number;
  total_tasks: number;
  analyses: Analysis[];
  clusters: number[][];
  tasks: Task[];
};

export type Project = {
  id: number;
  name: string;
  app_id: string;
  auto_import: boolean;
};

export type User = { id: number; email: string; active?: boolean; is_admin?: boolean };

export type Member = { user_id: number; project_id: number; role: 'Owner' | 'Developer'; email: string; active: boolean };

export type UploadResult = { job_id: string; imported: number; updated: number; skipped: number };

export type Job = {
  id: string;
  kind: 'sync' | 'full' | 'feed' | 'hourly';
  created_at: string;
  finished_at: string | null;
  status: 'queued' | 'running' | 'success' | 'pending' | 'failed';
  imported: number;
  updated: number;
  skipped: number;
  processed: number;
  error: string | null;
  feed_error: string | null; // App Store could not be reached
};

/** GET /analytics: aggregates over analyzed reviews in the chosen date range. */
export type AnalyticsReport = {
  processed_count: number;
  average_rating: number | null;
  category_counts: Record<Category, number>;
  negative_ratio: number;
  top_clusters: { id: number; title: string; review_count: number }[];
  weekly_sentiment: { week_start: string; mean_score: number }[];
  ratings_by_version: { app_version: string; average_rating: number }[];
};

export type GeminiKeyStatus = { configured: boolean; source: 'database' | 'environment' | null };

export type TaskNote = { id: number; author_email: string | null; text: string; created_at: string };
