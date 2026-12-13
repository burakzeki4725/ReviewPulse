// Stand-in data for endpoints the backend does not have yet.
// Each function in api.ts says whether it is real or mocked; switch it to the real
// endpoint when Ömer's / Eylül's side is ready, then delete the matching mock here.

import type { Analysis } from './types';

export const mockAnalyses: Analysis[] = [
  { review_id: 1, category: 'Crash/Bug', sentiment: 'Negative', score: -0.9, root_cause: 'Settings screen crashes on open in v1.2' },
  { review_id: 2, category: 'Crash/Bug', sentiment: 'Negative', score: -0.85, root_cause: 'Settings screen crashes on open in v1.2' },
  { review_id: 3, category: 'Crash/Bug', sentiment: 'Negative', score: -0.9, root_cause: 'Settings screen crashes on open in v1.2' },
];

export const mockMembers = [
  { id: 1, name: 'Eylül' },
  { id: 2, name: 'Ömer' },
  { id: 3, name: 'Burak' },
];
