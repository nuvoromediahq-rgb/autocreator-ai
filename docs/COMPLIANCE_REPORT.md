# Compliance Report

Date: 2026-12-20 · Project: AutoCreator AI (existing website, upgraded in place)
Platforms: YouTube + Instagram only. Facebook: none, anywhere.
Videos appear in the website Testing Studio only, never in chat.

## Licenses
- Video Ware: AGPL-3.0-only. Audited only; NO Video Ware code was copied
  or installed, so no AGPL obligation was triggered by this upgrade.
  If it is ever run as a network service (modified or not, per its
  README terms), complete corresponding source must be offered to users
  under AGPL-3.0. Decide deliberately before any such deployment.
- This app: FastAPI, Pillow, FFmpeg, edge-tts, gTTS, pymongo etc. under
  their own licenses; rendered output uses generated graphics and
  synthesized audio (no copyrighted footage/music). Reference styles
  (VOX/Timecuts/PDF guide) are inspiration only; no branding, characters
  or footage copied.
- Music/SFX: procedurally generated in code, copyright-safe.
- Platforms: official YouTube/Instagram APIs + OAuth only. No Facebook
  anywhere. No browser bots, no rate-limit bypass, no duplicate uploads
  (content hash + QC gate), secrets only in hosting env / encrypted kv,
  never in frontend or chat.
- Muse subscription: no official API; not integrated, not bypassed.
  Zero Token Mode keeps generation on free server tools.
- Paid services: none activated. Google Cloud Video Intelligence
  (Video Ware optional feature) was not enabled.

## Alternatives + AGPL boundary
Compared Remotion (custom licence, free up to 3-person for-profits),
Motion Canvas (MIT), OpenShot/Shotcut+MLT (GPL/LGPL desktop), and
ffmpeg.wasm (MIT wrapper, GPL core). None installed. AGPL/GPL editor
code must not be merged into this website; if used at all, it runs as a
separate worker service behind an HTTP boundary with its own source
disclosure. See EDITOR_INTEGRATION_REPORT.md.
