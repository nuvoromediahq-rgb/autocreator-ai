# Video Editing Training Program

Date: 2026-12-20 · Project: AutoCreator AI (existing website, upgraded in place)
Platforms: YouTube + Instagram only. Facebook: none, anywhere.
Videos appear in the website Testing Studio only, never in chat.

Each module: concept, where it lives in this website, test/status.
Status key: Implemented+tested in app / Partial (honest limit).

1. Timeline editing — Timeline Editor section: multi-track rows
   (video/voice/music/SFX/subtitle), scene list. Implemented.
2. Cut/split/trim/rearrange — duration trim, split, duplicate, delete,
   reorder up/down, undo/redo, autosave (Mongo kv). Implemented.
3. Multi-track audio — voice/music/SFX volume sliders, ducking in
   FFmpeg mix. Implemented.
4. Keyframes — zoom start/end + pan start/end per scene, applied in
   render. Implemented (camera keyframes; not per-object AE keyframes).
5. Camera movement — slow zoom/pan, parallax layers, push-in on hook.
   Implemented.
6. Transitions — whoosh/fade/flash per scene + SFX. Implemented.
7. Character animation — rig with joints, idle/walk/run/talk/point/
   explain/react, blink, expressions. Partial: programmatic 2D, no IK.
8. Voice sync — per-line TTS, scene duration from voice length.
   Implemented.
9. Lip sync — mouth by audio-amplitude proxy. Partial: approximate,
   not phoneme-accurate (disclosed in UI/docs).
10. SFX/music mixing — scene-matched paper/camera/impact/whoosh,
    generated music bed ducked under narration. Implemented.
11. Colour grading — style palettes (VOX/cartoon/cinematic/educational
    + PDF styles), colorful gradients. Partial: palette-level, no LUTs.
12. Lighting/shadows — glow, light rays, vignette, drop shadows in
    scene drawing. Partial: 2D approximation.
13. Animated subtitles — Hindi (Devanagari) burned, size/position
    settings, SRT export, kinetic captions. Implemented.
14. Documentary pacing — hook first 3s, ~3s scenes, rule-of-three,
    reveal, hard closer; storyboard + Motion Plan. Implemented.
15. Thumbnails — 3 variations 1280x720, select, YouTube upload attempt
    via official API. Implemented (may fail until Google verification).
16. Final QC — audio/duration/subtitle/scene-variety/duplicate checks,
    QC gate blocks publish, job stages + progress, Render Jobs panel
    with cancel/retry, worker health. Implemented.

Practice loop: generate Testing Video -> open Timeline Editor -> change
one thing (trim/transition/zoom/subtitle) -> regenerate preview ->
compare in history -> publish only when QC passes.
