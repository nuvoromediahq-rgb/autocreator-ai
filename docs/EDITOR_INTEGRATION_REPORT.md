# Editor Integration Report — Video Ware audit

Date: 2026-12-20 · Project: AutoCreator AI (existing website, upgraded in place)
Platforms: YouTube + Instagram only. Facebook: none, anywhere.
Videos appear in the website Testing Studio only, never in chat.

## Video Ware audit (github.com/make-ware/video-ware, checked 2026-12-20)
- What it is: self-hosted web video editor + `vw` CLI. Browser drag-and-drop
  multi-track timeline, nested timelines, captions, live preview; ingest
  footage, speech/visual search, clip, compose, render to file.
- Stack (README + CLAUDE.md + package.json): Yarn 4 monorepo, Node >=22.
  `webapp/` Next.js 16 + React 19 + Tailwind; `worker/` NestJS + BullMQ
  (Redis) with TRANSCODE/INTELLIGENCE/RENDER/LABELS queues; `pb/` PocketBase
  (DB, auth, realtime SSE); `shared/` Zod schemas/mutators/job definitions;
  `cli/` standalone tool. FFmpeg for proxies/thumbnails/render. Storage:
  local disk or S3-compatible. Optional Google Cloud Video Intelligence
  (paid API) for visual labels. Docker monolith image bundles web+DB+worker.
- License: AGPL-3.0-only. Self-hosting/commercial use allowed; if modified
  and distributed or run as a network service, complete source must be made
  available to users under AGPL. CLA required for contributions.
- Maturity: public repo, ~513 commits, 70 releases, few stars at audit time.
  Active but young; schemas/invariants in CLAUDE.md are extensive.

## Compatibility with this website
Current: FastAPI (Python 3.12) + vanilla JS, Docker on Render free
(single web service, sleeps when idle, ephemeral disk, ~512MB-class RAM),
MongoDB for accounts/settings/kv, PIL code animation + FFmpeg render,
edge-tts voice, official YouTube/Instagram APIs.

Verdict: NOT compatible as a drop-in replacement on current hosting.
1. It is a second full stack (Next.js + NestJS + PocketBase + Redis),
   needing Node>=22, a Redis server, persistent disk and far more RAM
   than the free service has. Render free cannot run it alongside (or
   instead of) the current app without losing existing accounts,
   automation, documentary pipeline and integrations.
2. It edits uploaded footage; our pipeline generates animated
   documentaries from a topic. Replacing our Timeline Editor with it
   would remove narration-driven scene generation, voice, Hindi
   subtitles, SEO/thumbnail/backup/publishing already working.
3. AGPL-3.0: embedding its code into this website would make the whole
   network service subject to AGPL source disclosure. Our repo is public
   already, but the obligation and CLA must be accepted deliberately,
   not by accident.

## What was integrated instead (safe alternative, implemented)
- The job-queue pattern, re-implemented natively (no Video Ware code
  copied): every documentary render is a job with unique ID, stage
  progress %, cancel flag, retry with stored params, attempts/parent,
  error, timestamps; persisted in Mongo kv.
  Endpoints: GET /api/jobs, GET /api/jobs/{id},
  POST /api/jobs/{id}/cancel, POST /api/jobs/{id}/retry,
  GET /api/worker/health. UI: Render Jobs panel on Home (Testing Studio
  area) and Automation Agent, with progress bar + Cancel/Retry buttons.
- Existing Timeline Editor preserved and remains the editor of record:
  multi-track view, cut/trim, split, duplicate, delete, reorder,
  zoom/pan keyframes, transitions, overlay/subtitle edit, volume,
  undo/redo, autosave, regenerate preview as a new version.

## Optional future path (not installed, needs user decision)
Run Video Ware separately on the user's Windows PC or a paid VPS via its
Docker image, as an external editing/render worker; connect through
RENDER_WORKER_URL. Then AGPL source-disclosure applies to that service.
Do not install it on the free Render service.
