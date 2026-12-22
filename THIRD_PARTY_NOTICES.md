# ReviewPulse third-party UI notices

## DothTrack

Parts of the frontend come from [DothTrack](https://github.com/bedirhangull/dothtrack-task-managment) by bedirhangull (commit 54c7693).

- **Adapted:** `components/board/kanban-board.tsx` (from its task dashboard), `app/(app)/layout.tsx` (from its dashboard layout), `components/ui/sidebar.tsx`
- **Copied:** the other files in `components/ui`, `app/globals.css`, `lib/utils.ts`, `components.json`, `postcss.config.mjs`, `tsconfig.json`

Many of the copied UI files originate from shadcn/ui, covered below. DothTrack's Supabase and browser-side Gemini integrations are not included.

The ReviewPulse team uses this code with the author's permission.

## Sidebar

The existing [sidebar](frontend/components/ui/sidebar.tsx) is adapted from [Aceternity UI Sidebar](https://ui.aceternity.com/components/sidebar) by Manu Arora. The [registry source](https://ui.aceternity.com/registry/sidebar.json) identifies the author. The team changed its links to use client-side navigation and an active state. The [Aceternity license](https://ui.aceternity.com/licence) permits distributing end products and restricts redistribution of the component source itself, including modifications. No separate attribution condition is stated there. This credit records provenance. It does not itself authorize redistribution. Confirm with the provider whether the existing public repository may include the component source.

## shadcn/ui

The frontend uses components and helpers from [shadcn/ui](https://github.com/shadcn-ui/ui). The following [upstream license](https://github.com/shadcn-ui/ui/blob/main/LICENSE.md) applies to that code.

```text
MIT License

Copyright (c) 2023 shadcn

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Other packages retain their respective licenses. The dependency manifests and lockfile describe the installed software. This notice does not grant a license to unrelated project code.
