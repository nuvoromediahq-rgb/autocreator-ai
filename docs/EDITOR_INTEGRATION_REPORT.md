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

## Alternatives compared (license / architecture)
| Tool | License | Architecture | Fit here |
|---|---|---|---|
| Video Ware | AGPL-3.0-only | Next.js editor + NestJS/BullMQ worker + PocketBase + Redis, FFmpeg | Heavy second stack; AGPL network-service source disclosure. Separate service only. |
| Remotion | Custom Remotion License (free for individuals / for-profits up to 3 employees / non-profits; paid company licence above) | React components rendered frame-by-frame via headless Chrome + FFmpeg; Node/Lambda | Great for code shorts (animated-shorts kit uses it) but Node+Chrome render is heavy for free Render; best on Windows PC worker. Licence must be rechecked if team/company grows. |
| Motion Canvas | MIT | TypeScript code animation + browser preview editor, FFmpeg export | Permissive licence, good motion-graphics; still a Node/browser render pipeline, better as worker than in FastAPI app. |
| OpenShot / Shotcut (MLT) | OpenShot GPL-3.0 (libopenshot LGPL-3.0); Shotcut GPL-3.0; MLT LGPL-2.1 | Desktop timeline editors on MLT framework + FFmpeg | Desktop apps, not a web service; embedding GPL editor code into the site is a copyleft problem. Useful on user's PC for manual finishing, not integrated. |
| ffmpeg.wasm | MIT wrapper, GPL-2.0+ core | FFmpeg compiled to WebAssembly in the browser | Runs on visitor's phone/browser: slow, memory-heavy, SharedArrayBuffer constraints; GPL core trap. Not used. |
| Current engine | Own code + FFmpeg (LGPL/GPL parts as system binary) | Python PIL code animation piped to FFmpeg, in-app job queue | Fits free hosting, zero licence risk, already integrated with voice/subtitles/SEO/backup/publish. |

## AGPL boundary (decision)
Do NOT integrate AGPL code (Video Ware or similar) into this website:
combining it would risk forcing AGPL source disclosure over the combined
network service and entangle existing code. Recommended boundary if ever
needed: run it as a SEPARATE worker service (own repo/deployment, e.g.
user's Windows PC or a VPS), communicate only via HTTP job API
(RENDER_WORKER_URL), keep its source available per AGPL, and keep this
website's code independent. Same boundary applies to GPL editors.

## Backup / rollback
Every change is a GitHub commit on nuvoromediahq-rgb/autocreator-ai
(public repo). Rollback = redeploy a previous commit (Render deploy of
that SHA / revert commit). Accounts/settings/job records live in
MongoDB, not in code, so rollback does not lose connections. Preview
files are ephemeral and regenerate. Recent commits include render-jobs
(f52893f) and this recovery/alternatives update.
