# Render Worker Report

Date: 2026-12-20 · Project: AutoCreator AI (existing website, upgraded in place)
Platforms: YouTube + Instagram only. Facebook: none, anywhere.
Videos appear in the website Testing Studio only, never in chat.

## Actual rendering engine today
In-app code-based engine: Python PIL scene animation (character rig,
layered environments, maps/charts/timelines/newspaper, kinetic type)
piped to FFmpeg (encode, audio mix/ducking, subtitles), edge-tts voice.
Background: scheduler thread + asyncio tasks; one render at a time
(free-tier RAM). Job records in Mongo kv (backend/jobs.py).

## Job management (implemented 2026-12-20)
Unique job IDs, stage progress (research/script/storyboard/animation/
voice/render/QC/backup/publish), cancel flag checked at stage
boundaries (running FFmpeg encode is not killed mid-flight; cancel
stops publish/backup and marks the job cancelled), retry creates a new
job linked to the parent (duplicate publish blocked by content hash/QC),
worker health endpoint (FFmpeg, CPU, RAM, disk, queue counts),
Render Jobs UI with progress bars on Home + Automation Agent.

## Capacity — real numbers, no fabrication
Observed average short render on this server: ~390s (samples recorded in
app; capacity panel shows live average). Theoretical 24x7 single-server:
~221 shorts/day. Practical now: 4 scheduled slots/day because the free
server sleeps when idle and shares CPU.
Target 500/day: NOT possible on free infrastructure. Needs roughly
3 such workers running 24x7 at theoretical rate (more in practice),
object storage, and paid always-on hosting; plus YouTube/Instagram
upload quotas would not accept 500 uploads/day on one account.
Maximum stable capacity implemented: 4/day scheduled + manual runs,
single concurrency, retries and duplicate protection.

## Free worker alternative
User's Windows PC as local render worker (animated-shorts kit /
Remotion / Blender class tools run there), exposed to the website via
RENDER_WORKER_URL; website stays the control center, PC does heavy
renders when on, local engine is the fallback. No paid cloud activated.
A GitHub repository is not a free cloud server; Video Ware/Redis/
PocketBase were audited and not installed on free hosting (see
EDITOR_INTEGRATION_REPORT.md).


## Antigravity note (2026-12-20)

Google Antigravity is an IDE/agent platform (desktop tool), not an embeddable website component or render API. It cannot be added inside this website. Use it externally to write code or run a worker, and connect that worker via `RENDER_WORKER_URL`. No fake integration.
