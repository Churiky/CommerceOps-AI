# Background Jobs surface brief

- Scope: add `/jobs` list and `/jobs/[job_id]` detail inside the existing authenticated dashboard; link existing Knowledge Base jobs into this surface.
- Mode: Operate.
- Audience: workspace OWNER, ADMIN, MANAGER; retry action for OWNER and ADMIN only.
- Job: inspect real indexing attempts, filter and follow lifecycle, and safely request a retry of an eligible failed attempt.
- Proof: API-backed counts, paginated rows, timestamps and retry ancestry; no demo data or inferred state transitions.
- Constraints: preserve the current slate/indigo dashboard language, current workspace and auth client, Knowledge Base legacy polling, backend RBAC, responsive and keyboard-accessible controls.

## Direction contract

**THESIS:** Put the current job queue and its factual lifecycle in one scan; avoid decorative analytics that obscure individual attempts.

**OWN-WORLD:** Existing white/slate surfaces, indigo action/focus, compact sans UI, restrained status colors and the app's current badges and table vocabulary.

**STORY:** Operators see the workspace's real counts, narrow to relevant jobs, open one attempt, inspect its actual retry chain, and request an eligible retry with explicit confirmation.

**FIRST VIEWPORT:** A compact page title and refresh action, one five-part status count strip, then a single filter toolbar and the first rows of the paginated jobs table.

**FORM:** Local extension of the established dashboard; code-led; seed: none (unavailable; context launcher was not present). Existing page patterns and the supplied functional constraints settle the structure.

**FINISH:** "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"
