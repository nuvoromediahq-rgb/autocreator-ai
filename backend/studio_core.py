"""Code-based animation core: character rig, layered environments,
unique identity/duplicate check, QC, capacity, AI Command Center,
Motion Plan + Timeline editor state. Pure PIL/FFmpeg engine (free server);
Blender/Remotion/Motion Canvas/Manim evaluated, not installed (see TECH_NOTE)."""
import os, json, math, uuid, hashlib, random, re, subprocess, time
from . import db

TECH_NOTE = ("Actual engine: Python PIL code animation + FFmpeg (free, server-safe). "
 "Evaluated, NOT installed: Blender (3D render RAM/GPU - free Render 512MB par "
 "nahi chalega), Remotion (Node+Chromium heavy, license company use par paid), "
 "Motion Canvas (Node render heavy), Manim (LaTeX/ffmpeg deps heavy, sirf diagrams). "
 "Inhe alag bade server par joda ja sakta hai; yahan code-based rig/environment "
 "animation hi asal engine hai. Antigravity (Google ka IDE/agent platform) "
 "website ke andar embed nahi ho sakta - wo alag desktop tool hai; use "
 "code likhne/worker chalane ke liye bahar se istemal kar sakte ho, "
 "RENDER_WORKER_URL se worker jodna hi sahi rasta hai. Fake integration nahi.")

# ---------- character rig: separate parts, joint angles, states ----------
def _limb(d, x, y, length, angle_deg, color, width=17):
    a = math.radians(angle_deg)
    x2, y2 = x + math.sin(a) * length, y + math.cos(a) * length
    d.line([(x, y), (x2, y2)], fill=color, width=width)
    return x2, y2

def draw_rig(img, t, accent, state="talk", cx=128, ground=None, scale=1.0, mouth_amp=None):
    """Rig: head/torso/upper+fore arms/thigh+shin, joint angles per state.
    States: idle walk run talk point explain react. Lip-sync approximate:
    mouth height from narration amplitude proxy (sine envelope) - disclosed."""
    from PIL import ImageDraw
    H = img.height
    ground = ground or (H - 110)
    d = ImageDraw.Draw(img, "RGBA")
    s = scale
    speed = {"walk": 5.2, "run": 8.5}.get(state, 2.0)
    ph = t * speed
    bob = abs(math.sin(ph)) * (16 if state in ("walk", "run") else 5) * s
    hip_y = ground - 190 * s - bob
    sh_y = hip_y - 105 * s
    head_cy = sh_y - 62 * s
    swing = math.sin(ph) * (38 if state == "walk" else 55 if state == "run" else 6)
    # legs: thigh + shin with knee bend
    for side, sgn in ((-1, 1), (1, -1)):
        hip_x = cx + side * 20 * s
        thigh = swing * sgn
        knee_x, knee_y = _limb(d, hip_x, hip_y, 92 * s, thigh, (30, 27, 75), int(19 * s))
        shin = thigh - max(0, math.sin(ph * sgn)) * 42
        fx, fy = _limb(d, knee_x, knee_y, 92 * s, shin, (30, 27, 75), int(16 * s))
        d.ellipse([fx - 24 * s, fy - 8 * s, fx + 26 * s, fy + 12 * s], fill=(2, 132, 199))
    # torso (jacket) slight lean
    lean = 8 if state == "run" else 3 * math.sin(t * 2)
    d.rounded_rectangle([cx - 48 * s, sh_y - 14 * s, cx + 56 * s, hip_y + 16 * s],
                        int(26 * s), fill=(13, 148, 136))
    d.polygon([(cx - 8 * s, sh_y), (cx + 24 * s, sh_y), (cx + 8 * s, sh_y + 64 * s)],
              fill=(255, 255, 255))
    # arms: upper + forearm joints per state
    def arm(side, upper, fore):
        sx, sy = cx + side * 46 * s, sh_y + 16 * s
        ex, ey = _limb(d, sx, sy, 74 * s, upper, (13, 148, 136), int(19 * s))
        hx, hy = _limb(d, ex, ey, 68 * s, fore, (13, 148, 136), int(16 * s))
        d.ellipse([hx - 17 * s, hy - 17 * s, hx + 17 * s, hy + 17 * s], fill=(255, 205, 160))
    if state == "point":
        arm(1, -105, -100); arm(-1, 18, 30)
    elif state == "explain":
        arm(1, -70 + math.sin(t * 6) * 18, -115 + math.sin(t * 6) * 22)
        arm(-1, 55 + math.cos(t * 6) * 16, 105)
    elif state == "react":
        arm(1, -150 + math.sin(t * 10) * 14, -165); arm(-1, 150, 165)
    elif state in ("walk", "run"):
        # one arm swings with walk, other gestures/points while talking
        arm(-1, -swing * 0.8, -swing * 0.8 - 24)
        if math.sin(t * 1.9) > 0.15:
            arm(1, -88 + math.sin(t * 7) * 20, -118 + math.sin(t * 7 + 1) * 24)
        else:
            arm(1, swing * 0.8, swing * 0.8 - 24)
    elif state == "talk":
        arm(1, -55 + math.sin(t * 7) * 22, -95 + math.sin(t * 7 + 1) * 26)
        arm(-1, 22, 38 + math.cos(t * 5) * 10)
    else:  # idle breathing
        arm(1, 12 + math.sin(t * 2) * 5, 22); arm(-1, -12 - math.sin(t * 2) * 5, -22)
    # head + face
    hx = cx + lean * s + math.sin(ph) * 4 * s  # head bob/sway
    d.ellipse([hx - 54 * s, head_cy - 56 * s, hx + 58 * s, head_cy + 58 * s], fill=(255, 205, 160))
    d.pieslice([hx - 58 * s, head_cy - 64 * s, hx + 62 * s, head_cy + 34 * s], 180, 360,
               fill=(41, 32, 28))
    blink = (t % 2.7) > 2.52
    wide = state == "react"
    for ex in (hx - 24 * s, hx + 24 * s):
        if blink:
            d.line([(ex - 11 * s, head_cy), (ex + 11 * s, head_cy)], fill=(30, 27, 75), width=5)
        else:
            r = (14 if wide else 11) * s
            d.ellipse([ex - r, head_cy - r, ex + r, head_cy + r], fill=(255, 255, 255))
            d.ellipse([ex - 5 * s, head_cy - 5 * s, ex + 5 * s, head_cy + 6 * s], fill=(30, 27, 75))
    brow = -14 if state == "react" else -8
    d.arc([hx - 36 * s, head_cy + brow * s - 14 * s, hx - 10 * s, head_cy + brow * s + 10 * s],
          200, 340, fill=(30, 27, 75), width=4)
    d.arc([hx + 12 * s, head_cy + brow * s - 14 * s, hx + 38 * s, head_cy + brow * s + 10 * s],
          200, 340, fill=(30, 27, 75), width=4)
    amp = mouth_amp if mouth_amp is not None else abs(math.sin(t * 9.0)) * (0.6 + 0.4 * math.sin(t * 2.3))
    if state == "idle":
        amp *= 0.25  # walk/run me bhi bolta hai (talk mouth)
    mh = (4 + amp * 20) * s
    d.ellipse([hx - 14 * s, head_cy + 26 * s, hx + 16 * s, head_cy + 26 * s + mh], fill=(146, 64, 64))
    d.ellipse([hx - 46 * s, head_cy + 16 * s, hx - 22 * s, head_cy + 34 * s], fill=(251, 146, 60, 150))
    d.ellipse([hx + 32 * s, head_cy + 16 * s, hx + 54 * s, head_cy + 34 * s], fill=(251, 146, 60, 150))
    return img

RIG_STATE_FOR = {"hook": "react", "map": "point", "chart": "explain",
                 "timeline": "point", "news": "talk", "pulse": "react",
                 "panels": "explain", "infographic": "explain",
                 "date": "talk", "ending": "idle"}

# ---------- layered environments fg/mg/bg with parallax ----------
ENV_WORDS = [
    (("forest", "tree", "trees", "jungle", "wood"), "forest"),
    (("city", "town", "street", "streets", "building", "colony", "village", "house", "train", "trains", "bus", "buses", "car", "cars", "traffic"), "city"),
    (("ocean", "sea", "ship", "sail", "boat", "coast", "island", "wreck"), "ocean"),
    (("mountain", "snow", "tent", "hiker", "frozen", "winter", "peak"), "mountain"),
    (("lab", "machine", "computer", "engine", "factory", "signal", "radio", "device"), "lab"),
    (("office", "file", "document", "desk", "letter", "book", "manuscript"), "office"),
]
def env_for(line):
    low = (line or "").lower()
    for words, env in ENV_WORDS:
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words):
            return env
    return None

def draw_environment(img, env, t):
    from PIL import ImageDraw
    W, H = img.width, img.height
    d = ImageDraw.Draw(img, "RGBA")
    ground = H - 150
    if env == "forest":
        for layer, (col, hgt, spd, n) in enumerate([
                ((21, 101, 52, 120), 420, 6, 9), ((22, 163, 74, 165), 540, 14, 7),
                ((16, 185, 129, 205), 660, 26, 5)]):
            rnd = random.Random(100 + layer)
            for k in range(n):
                x = (rnd.randint(-80, W) - t * spd) % (W + 160) - 80
                th = hgt + rnd.randint(-70, 70)
                d.rectangle([x - 9, ground - th * 0.35, x + 9, ground], fill=(120, 53, 15, 220))
                d.polygon([(x - 62, ground - th * 0.3), (x + 62, ground - th * 0.3),
                           (x, ground - th)], fill=col)
        d.rectangle([0, ground, W, H], fill=(20, 83, 45, 230))
    elif env == "city":
        for layer, (col, spd) in enumerate([((90, 130, 190, 110), 8), ((51, 85, 140, 175), 20)]):
            rnd = random.Random(200 + layer); x = -((t * spd) % 140)
            while x < W:
                bw, bh = rnd.randint(70, 120), rnd.randint(180, 460 - layer * 60)
                d.rectangle([x, ground - bh, x + bw, ground], fill=col)
                for wy in range(ground - bh + 22, ground - 30, 44):
                    for wx in range(int(x) + 14, int(x) + bw - 18, 34):
                        if rnd.random() > 0.35:
                            d.rectangle([wx, wy, wx + 17, wy + 21], fill=(255, 214, 64, 215))
                x += bw + 16
        d.rectangle([0, ground, W, H], fill=(51, 65, 85, 235))
        for k in range(6):
            x = (k * 150 - t * 90) % (W + 150) - 75
            d.rounded_rectangle([x, ground + 34, x + 74, ground + 46], 6, fill=(255, 255, 255, 220))
    elif env == "ocean":
        for layer, (col, y0, spd) in enumerate([
                ((14, 116, 144, 130), ground - 190, 10), ((2, 132, 199, 180), ground - 90, 22),
                ((56, 189, 248, 220), ground + 10, 38)]):
            pts = [(x, y0 + int(math.sin((x + t * spd * 3) / 52 + layer) * 17))
                   for x in range(-10, W + 20, 22)]
            d.polygon(pts + [(W + 10, H), (-10, H)], fill=col)
        sx = W // 2 + int(math.sin(t * 0.8) * 26); sy = ground - 215 + int(math.sin(t * 2) * 9)
        d.polygon([(sx - 150, sy), (sx + 160, sy), (sx + 105, sy + 58), (sx - 95, sy + 58)],
                  fill=(120, 53, 15, 240))
        d.line([(sx, sy), (sx, sy - 190)], fill=(255, 255, 255), width=9)
        d.polygon([(sx + 7, sy - 185), (sx + 7, sy - 18), (sx + 128, sy - 18)], fill=(255, 251, 235, 245))
    elif env == "mountain":
        for layer, (col, spd, base) in enumerate([
                ((147, 197, 253, 130), 5, 520), ((191, 219, 254, 185), 12, 640),
                ((241, 245, 249, 225), 22, 760)]):
            rnd = random.Random(300 + layer)
            for k in range(4):
                cx = (rnd.randint(0, W) - t * spd) % (W + 420) - 210
                d.polygon([(cx - 300, ground), (cx, ground - base), (cx + 300, ground)], fill=col)
                d.polygon([(cx - 62, ground - base + 108), (cx, ground - base),
                           (cx + 62, ground - base + 108)], fill=(255, 255, 255, 240))
        d.rectangle([0, ground, W, H], fill=(226, 232, 240, 235))
        for k in range(26):  # falling snow fg
            x = (random.Random(k).randint(0, W) + t * 24) % W
            y = (random.Random(k + 50).randint(0, H) + t * 68) % H
            d.ellipse([x, y, x + 7, y + 7], fill=(255, 255, 255, 200))
    elif env in ("lab", "office"):
        d.rectangle([0, ground, W, H], fill=(71, 85, 105, 235))
        for k in range(3):  # desks/machines mg
            x = 70 + k * 220 + int(math.sin(t * 1.5 + k) * 4)
            d.rounded_rectangle([x, ground - 150, x + 170, ground], 12,
                                fill=(14, 116, 144, 220) if env == "lab" else (180, 83, 9, 220))
            d.rounded_rectangle([x + 22, ground - 268, x + 148, ground - 162], 10,
                                fill=(15, 23, 60, 240))
            for r in range(3):
                wlen = 40 + int(abs(math.sin(t * 3 + k + r)) * 66)
                d.line([(x + 36, ground - 238 + r * 30), (x + 36 + wlen, ground - 238 + r * 30)],
                       fill=(52, 211, 153), width=8)
            blink = (t * 2 + k) % 1 < 0.5
            d.ellipse([x + 128, ground - 132, x + 150, ground - 110],
                      fill=(239, 68, 68) if blink else (120, 53, 15))
    return img

# ---------- unique identity + duplicate ledger ----------
def content_identity(topic, style=""):
    lines = [re.sub(r"\s+", " ", (l or "").strip().lower()) for l in topic.get("lines", [])]
    scenes = [f"{i}:{l[:60]}" for i, l in enumerate(lines)]
    canonical = json.dumps({"topic": (topic.get("title") or "").strip().lower(),
                            "script": lines, "scenes": scenes, "style": style},
                           sort_keys=True)
    return {"video_uuid": str(uuid.uuid4()),
            "content_hash": hashlib.sha256(canonical.encode()).hexdigest(),
            "script_hash": hashlib.sha256(" ".join(lines).encode()).hexdigest()}

def _ledger():
    try: return json.loads(db.kv_get("documentary_ledger") or "[]")
    except Exception: return []

def duplicate_check(identity):
    for e in _ledger():
        if e.get("content_hash") == identity["content_hash"] and e.get("published"):
            return {"duplicate": True, "of": e.get("video_uuid"), "topic": e.get("topic")}
        if e.get("script_hash") == identity["script_hash"] and e.get("published"):
            return {"duplicate": True, "of": e.get("video_uuid"), "topic": e.get("topic"),
                    "reason": "same script"}
    return {"duplicate": False}

def ledger_add(entry):
    led = _ledger(); led.append(entry)
    db.kv_set("documentary_ledger", json.dumps(led[-300:]))
    return entry

def unique_metrics():
    led = _ledger()
    return {"unique_generated": len({e.get("content_hash") for e in led}),
            "unique_published": len({e.get("content_hash") for e in led if e.get("published")}),
            "rejected_duplicate_qc": sum(1 for e in led if e.get("rejected")),
            "ledger_total": len(led)}

# ---------- QC ----------
def qc_check(path, topic, scene_kinds, identity):
    checks = []
    dur = 0.0; has_audio = False
    try:
        r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
                            "format=duration", "-show_streams", "-of", "json", path],
                           capture_output=True, text=True, timeout=30)
        info = json.loads(r.stdout or "{}")
        dur = float((info.get("format") or {}).get("duration") or 0)
        has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    except Exception:
        pass
    dup = duplicate_check(identity)
    checks.append({"check": "audio present", "ok": has_audio, "critical": True})
    checks.append({"check": "duration >= 10s", "ok": dur >= 10, "value": round(dur, 1), "critical": True})
    checks.append({"check": "subtitles/script lines", "ok": len(topic.get("lines", [])) >= 3, "critical": True})
    checks.append({"check": "scene variety >= 3 kinds", "ok": len(set(scene_kinds)) >= 3,
                   "value": sorted(set(scene_kinds)), "critical": False})
    checks.append({"check": "not duplicate of published", "ok": not dup["duplicate"],
                   "critical": True, "detail": dup})
    passed = all(c["ok"] for c in checks if c["critical"])
    return {"passed": passed, "checks": checks, "duration_sec": round(dur, 1)}

# ---------- capacity (real numbers) ----------
def capacity():
    cpus = os.cpu_count() or 1
    mem_mb = None
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    mem_mb = int(line.split()[1]) // 1024; break
    except Exception:
        pass
    try: times = json.loads(db.kv_get("documentary_render_times") or "[]")
    except Exception: times = []
    avg = round(sum(times) / len(times), 1) if times else 390  # observed ~6.5min server
    per_day = int(86400 / max(avg, 1)) if avg else 0
    # free server sleeps + slots; practical with 4 slots/day
    return {"cpu_cores": cpus, "ram_mb": mem_mb, "gpu": "none",
            "avg_render_sec_per_short": avg, "render_samples": len(times),
            "theoretical_videos_per_day_24x7": per_day,
            "practical_now": "4 slots/day scheduled (free server sota hai)",
            "target_1000_per_day": ("Is server par mumkin nahi. 1000 unique/day ke liye "
              f"~{max(1, round(1000 / max(per_day,1)))} aise worker servers (ya GPU render farm) + "
              "object storage + paid hosting chahiye. YouTube/Instagram upload quota bhi "
              "roz ki limit rakhta hai - 1000 uploads/day ek account par platform allow nahi karega."),
            "target_500_per_day": ("Is free server par mumkin nahi. 500 unique/day ke liye "
              f"~{max(1, round(500 / max(per_day,1)))} aise worker servers (ya GPU render farm) + "
              "object storage + paid hosting chahiye. Ek short render average "
              f"{avg} sec hai, isliye ek server 24x7 bhi ~{per_day}/day hi dega, "
              "aur free server sota bhi hai. Practical abhi 4 slots/day hai. "
              "Windows PC ko local worker bana kar RENDER_WORKER_URL se jodne par "
              "capacity us PC ki speed par badhegi, bina paid cloud ke."),
            "cost_per_video": "₹0 (free server + edge-tts)"}

def record_render_time(sec):
    try: times = json.loads(db.kv_get("documentary_render_times") or "[]")
    except Exception: times = []
    times.append(round(sec, 1))
    db.kv_set("documentary_render_times", json.dumps(times[-30:]))

# ---------- Motion Plan (structured scene config) ----------
def motion_plan(topic, style="vox", durs=None):
    from . import documentary as doc
    scenes = []
    for i, line in enumerate(topic.get("lines", [])):
        kind = doc.scene_kind(topic, i, style)
        scenes.append({
            "id": f"scene-{i+1}", "durationFrames": int((durs[i] if durs and i < len(durs) else 5) * doc.FPS),
            "narration": line, "environmentId": env_for(line) or kind,
            "objects": [{"id": f"obj-{i+1}", "assetId": kind, "action": "animate-in",
                         "startFrame": 0, "endFrame": int((durs[i] if durs and i < len(durs) else 5) * doc.FPS),
                         "animationState": kind, "position": [360, 560, 0],
                         "rotation": [0, 0, 0], "scale": [1, 1, 1]}],
            "characters": [{"id": "presenter", "rigId": "rig-presenter-v1",
                            "state": RIG_STATE_FOR.get(kind, "talk"),
                            "expression": "surprised" if kind in ("hook", "pulse") else "engaged"}],
            "camera": {"movement": "slow zoom/pan", "startPosition": [0, 0, 100],
                       "endPosition": [18, -12, 92]},
            "soundEffects": [doc.SFX_FOR.get(kind, "whoosh")]})
    plan = {"topic": topic.get("title"), "style": style, "fps": doc.FPS,
            "engine": "PIL code animation + FFmpeg", "scenes": scenes}
    plan["valid"] = all(s["narration"] and s["durationFrames"] > 0 for s in scenes)
    return plan

# ---------- Timeline editor state ----------
def timeline_get():
    try: return json.loads(db.kv_get("documentary_timeline") or "null")
    except Exception: return None

def timeline_save(scenes, topic_title=""):
    prev = timeline_get()
    if prev:
        db.kv_set("documentary_timeline_prev", json.dumps(prev))
        db.kv_set("documentary_timeline_redo", "null")
    cur = {"topic": topic_title, "scenes": scenes, "saved_at": db.now()}
    db.kv_set("documentary_timeline", json.dumps(cur))
    return cur

def timeline_undo():
    try: prev = json.loads(db.kv_get("documentary_timeline_prev") or "null")
    except Exception: prev = None
    if not prev:
        return {"ok": False, "error": "Undo ke liye purana version nahi hai"}
    cur = timeline_get()
    if cur: db.kv_set("documentary_timeline_redo", json.dumps(cur))
    db.kv_set("documentary_timeline", json.dumps(prev))
    return {"ok": True, "timeline": prev}

def timeline_redo():
    try: nxt = json.loads(db.kv_get("documentary_timeline_redo") or "null")
    except Exception: nxt = None
    if not nxt:
        return {"ok": False, "error": "Redo ke liye version nahi hai"}
    cur = timeline_get()
    if cur: db.kv_set("documentary_timeline_prev", json.dumps(cur))
    db.kv_set("documentary_timeline", json.dumps(nxt))
    db.kv_set("documentary_timeline_redo", "null")
    return {"ok": True, "timeline": nxt}

# ---------- AI Command Center ----------
def _cmd_history():
    try: return json.loads(db.kv_get("command_center_history") or "[]")
    except Exception: return []

async def run_command(text, confirm=False):
    from . import documentary as doc, publish
    raw = (text or "").strip(); low = raw.lower()
    result = {"command": raw, "ok": True}
    try:
        m = re.search(r"(?:documentary|video)\s*(?:banao|bana|create|make)?\s*[:\-]?\s*(.+)", low)
        if any(k in low for k in ("documentary banao", "video banao", "documentary bana", "create documentary")):
            topic = raw.split(":", 1)[1].strip() if ":" in raw else ""
            if doc.status()["running"]:
                result.update(ok=False, reply="Ek documentary already ban rahi hai, thoda ruko.")
            else:
                import asyncio
                asyncio.create_task(doc.generate_and_publish(
                    "test", topic_text=topic,
                    voice=db.get_setting("documentary_voice", "aria"),
                    style=db.get_setting("documentary_style", "vox")))
                result["reply"] = f"Documentary banana shuru: {topic or 'auto topic'} (preview Testing Video me aayegi)"
        elif any(k in low for k in ("cinematic", "cartoon", "vox", "educational", "style")):
            style = next((s for s in ("cinematic", "cartoon", "educational", "vox") if s in low), "vox")
            db.set_setting("documentary_style", style)
            result["reply"] = f"Style {style} save ho gayi - agli documentary isi me banegi."
        elif "voice" in low or "awaaz" in low or "awaz" in low:
            voice = next((v for v in doc.VOICES if v in low), None)
            if voice:
                db.set_setting("documentary_voice", voice)
                result["reply"] = f"Voice {voice} save ho gayi. Voice Studio me preview sun sakte ho."
            else:
                result["reply"] = "Voice Studio me jaakar preview suno aur chuno: " + ", ".join(doc.VOICES)
        elif "music" in low:
            cur = float(db.get_setting("vol_music", "0.55") or 0.55)
            new = max(0.0, cur - 0.2) if any(k in low for k in ("kam", "low", "dheema")) else min(1.0, cur + 0.2)
            db.set_setting("vol_music", str(round(new, 2)))
            result["reply"] = f"Music volume {round(new,2)} kar diya."
        elif any(k in low for k in ("queue", "publishing", "upload status")):
            result["reply"] = "Publishing queue neeche dikhai hai."
            result["queue"] = db.rows("SELECT id,platform,title,status,attempts,last_error "
                                      "FROM scheduled_posts ORDER BY id DESC LIMIT 15")
        elif "publish" in low or "upload karo" in low:
            if not confirm:
                result.update(ok=False, needs_confirm=True,
                              reply="Publish confirm karo - phir se confirm ke saath bhejo.")
            else:
                result["published"] = await publish.run_queue()
                result["reply"] = "Queue publish chala diya."
        elif "thumbnail" in low:
            from . import studio
            topic = doc._kv_json("documentary_last_topic") or {}
            thumbs = studio.make_thumbnails(topic.get("title", "The Blueprint Files"),
                                            topic.get("stamp", ""))
            db.kv_set("documentary_thumbs", json.dumps(thumbs))
            result["reply"] = "3 thumbnail variations ban gaye - Thumbnail Studio me dekho."
            result["thumbnails"] = thumbs
        elif any(k in low for k in ("scene", "regenerate", "dobara banao", "improve")):
            if doc.status()["running"]:
                result.update(ok=False, reply="Render chal raha hai, khatam hone do.")
            else:
                import asyncio
                asyncio.create_task(doc.generate_and_publish(
                    "test", topic_text="__last__",
                    voice=db.get_setting("documentary_voice", "aria"),
                    style=db.get_setting("documentary_style", "vox")))
                result["reply"] = "Wahi script nayi settings se dobara ban rahi hai (preview)."
        elif any(k in low for k in ("status", "kya haal", "report")):
            st = doc.status()
            result["reply"] = (f"Automation {'ON' if st['enabled'] else 'OFF'}, "
                               f"state={st['state']}, topic={st.get('topic')}, "
                               f"aaj {st['usage']['today']} video bani.")
            result["metrics"] = unique_metrics()
        elif any(k in low for k in ("capacity", "1000", "kitni video")):
            result["capacity"] = capacity()
            result["reply"] = capacity()["target_1000_per_day"]
        else:
            result.update(ok=False, reply="Samajh nahi aaya. Try: 'documentary banao: <topic>', "
                          "'cinematic karo', 'voice aria karo', 'music kam karo', "
                          "'queue dikhao', 'status batao', 'thumbnail banao'.")
    except Exception as e:
        result.update(ok=False, reply=f"Error: {str(e)[:300]}")
        db.log("error", "command-center", f"{raw}: {e}")
    hist = _cmd_history()
    hist.append({"at": db.now(), "command": raw, "ok": result["ok"],
                 "reply": result.get("reply", "")})
    db.kv_set("command_center_history", json.dumps(hist[-50:]))
    result["history"] = hist[-10:]
    return result

# ---------- rich sky / pseudo-3D (2026-12-20 quality fix) ----------
def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def draw_sky(img, t, top, bottom, seed=1):
    """Multi-stop gradient sky + sun glow + moving clouds + stars.
    Never flat single colour."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = img.width, img.height
    mid = _mix(top, bottom, 0.45)
    # warm horizon band
    horizon = _mix(bottom, (235, 248, 255), 0.45)  # pale natural horizon, no orange band
    strip = Image.new("RGB", (1, H))
    for y in range(H):
        f = y / H
        if f < 0.45:
            col = _mix(top, mid, f / 0.45)
        elif f < 0.78:
            col = _mix(mid, bottom, (f - 0.45) / 0.33)
        else:
            col = _mix(bottom, horizon, (f - 0.78) / 0.22)
        strip.putpixel((0, y), col)
    img.paste(strip.resize((W, H)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed * 977 + 13)
    # stars in upper sky, twinkling
    for k in range(70):
        x, y = rnd.randint(0, W), rnd.randint(0, int(H * 0.5))
        tw = 90 + int(120 * abs(math.sin(t * 2.2 + k * 1.7)))
        r = 2 if k % 5 else 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, tw))
    # sun with layered glow, slow drift
    sx = int(W * 0.78 + math.sin(t * 0.35) * 26)
    sy = int(H * 0.17 + math.cos(t * 0.28) * 14)
    for gr, ga in ((190, 34), (140, 52), (96, 78)):
        d.ellipse([sx - gr, sy - gr, sx + gr, sy + gr], fill=(255, 214, 64, ga))
    d.ellipse([sx - 56, sy - 56, sx + 56, sy + 56], fill=(255, 226, 120, 255))
    d.ellipse([sx - 56, sy - 56, sx + 56, sy + 56], outline=(255, 255, 255, 220), width=5)
    # moving clouds, two depth layers (parallax speeds)
    for layer, (spd, alpha, scale) in enumerate([(16, 85, 0.7), (34, 140, 1.05)]):
        crnd = random.Random(seed * 31 + layer * 7)
        for k in range(4):
            bx = (crnd.randint(-160, W) + t * spd) % (W + 340) - 170
            by = crnd.randint(50, int(H * 0.42))
            s = scale * (0.8 + crnd.random() * 0.5)
            for dx, dy, r in ((0, 0, 52), (48, 10, 40), (-50, 12, 38), (14, -22, 42)):
                d.ellipse([bx + (dx - r) * s, by + (dy - r * 0.62) * s,
                           bx + (dx + r) * s, by + (dy + r * 0.62) * s],
                          fill=(255, 255, 255, alpha))
    return img

def draw_globe(img, t, cx=None, cy=None, R=235, accent=(2, 132, 199)):
    """Pseudo-3D rotating globe: sphere shading, moving lat/long lines,
    continent blobs rotating, route arc with travelling dot."""
    from PIL import ImageDraw
    W, H = img.width, img.height
    cx = cx or W // 2; cy = cy or int(H * 0.36)
    d = ImageDraw.Draw(img, "RGBA")
    # glow + shadow
    for gr, ga in ((R + 46, 36), (R + 24, 58)):
        d.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(103, 232, 249, ga))
    d.ellipse([cx - R * 0.82, cy + R + 26, cx + R * 0.82, cy + R + 66],
              fill=(10, 20, 60, 110))
    # sphere body with radial-ish shading (offset highlight)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(14, 116, 200))
    for k in range(9, 0, -1):
        f = k / 9
        col = _mix((125, 211, 252), (14, 116, 200), 1 - f)
        ox, oy = -R * 0.34 * f, -R * 0.36 * f
        d.ellipse([cx - R * f + ox, cy - R * f + oy, cx + R * f + ox, cy + R * f + oy],
                  fill=col + (86,))
    # continents: blobs whose x rotates with longitude phase, clipped by sphere
    phase = t * 0.55
    blobs = [(0.0, -0.42, 0.34, 0.26), (0.9, 0.12, 0.26, 0.4), (2.1, -0.2, 0.4, 0.3),
             (3.2, 0.34, 0.3, 0.24), (4.3, -0.5, 0.24, 0.2), (5.3, 0.05, 0.32, 0.34)]
    for lon, lat, bw, bh in blobs:
        a = lon + phase
        xoff = math.sin(a)
        if math.cos(a) < -0.15:
            continue  # far side
        bx = cx + xoff * R * 0.86
        by = cy + lat * R
        squash = 0.35 + 0.65 * abs(math.cos(a))
        rw, rh = bw * R * squash, bh * R
        d.ellipse([bx - rw, by - rh, bx + rw, by + rh], fill=(34, 197, 94, 235))
        d.ellipse([bx - rw * 0.55, by - rh * 0.8, bx + rw * 0.6, by + rh * 0.45],
                  fill=(74, 222, 128, 220))
    # latitude lines
    for lat in (-0.66, -0.33, 0.0, 0.33, 0.66):
        ry = R * math.sqrt(max(0.05, 1 - lat * lat))
        yy = cy + lat * R
        d.arc([cx - ry, yy - ry * 0.30, cx + ry, yy + ry * 0.30], 0, 360,
              fill=(255, 255, 255, 150), width=3)
    # longitude lines rotating
    for k in range(6):
        a = phase + k * math.pi / 3
        rx = abs(math.cos(a)) * R
        if rx < 8:
            continue
        d.ellipse([cx - rx, cy - R, cx + rx, cy + R],
                  outline=(255, 255, 255, 140), width=3)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(224, 242, 254), width=6)
    # specular highlight
    d.ellipse([cx - R * 0.62, cy - R * 0.72, cx - R * 0.18, cy - R * 0.34],
              fill=(255, 255, 255, 92))
    # route arc + travelling plane dot
    p0 = (cx - R * 0.72, cy + R * 0.28)
    p1 = (cx + R * 0.66, cy - R * 0.44)
    ctrl = (cx - R * 0.05, cy - R * 1.28)
    pts = []
    for s in range(41):
        f = s / 40
        x = (1 - f) ** 2 * p0[0] + 2 * (1 - f) * f * ctrl[0] + f * f * p1[0]
        y = (1 - f) ** 2 * p0[1] + 2 * (1 - f) * f * ctrl[1] + f * f * p1[1]
        pts.append((x, y))
    prog = (t * 0.22) % 1.25
    shown = pts[:max(2, int(min(1.0, prog) * 40))]
    if len(shown) > 1:
        d.line(shown, fill=accent + (255,), width=7)
    for px, py in (p0, p1):
        pulse = 13 + 6 * math.sin(t * 6)
        d.ellipse([px - pulse, py - pulse, px + pulse, py + pulse],
                  outline=accent + (200,), width=4)
        d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=accent,
                  outline=(255, 255, 255), width=4)
    if prog <= 1.0:
        fx, fy = pts[int(prog * 39)]
        d.polygon([(fx + 26, fy), (fx - 18, fy - 13), (fx - 8, fy), (fx - 18, fy + 13)],
                  fill=(255, 255, 255), outline=(30, 27, 75))
    return img

def _vehicle(d, x, y, s, col, kind="car"):
    """Side-view vehicle with wheels; s=scale."""
    if kind == "bus":
        d.rounded_rectangle([x, y - 62 * s, x + 168 * s, y], int(14 * s), fill=col)
        for k in range(4):
            d.rectangle([x + (14 + k * 40) * s, y - 52 * s, x + (42 + k * 40) * s, y - 28 * s],
                        fill=(191, 219, 254))
        wheels = (34, 132)
    elif kind == "train":
        d.rounded_rectangle([x, y - 70 * s, x + 210 * s, y], int(16 * s), fill=col)
        d.polygon([(x + 210 * s, y - 70 * s), (x + 252 * s, y - 18 * s), (x + 210 * s, y)],
                  fill=col)
        for k in range(5):
            d.rectangle([x + (16 + k * 40) * s, y - 58 * s, x + (44 + k * 40) * s, y - 34 * s],
                        fill=(254, 240, 138))
        wheels = (40, 110, 190)
    else:  # car
        d.rounded_rectangle([x, y - 34 * s, x + 128 * s, y], int(13 * s), fill=col)
        d.polygon([(x + 26 * s, y - 34 * s), (x + 48 * s, y - 62 * s),
                   (x + 92 * s, y - 62 * s), (x + 110 * s, y - 34 * s)], fill=col)
        d.polygon([(x + 52 * s, y - 56 * s), (x + 66 * s, y - 56 * s),
                   (x + 66 * s, y - 38 * s), (x + 40 * s, y - 38 * s)], fill=(191, 219, 254))
        d.polygon([(x + 72 * s, y - 56 * s), (x + 90 * s, y - 56 * s),
                   (x + 102 * s, y - 38 * s), (x + 72 * s, y - 38 * s)], fill=(191, 219, 254))
        wheels = (30, 98)
    for wx in wheels:
        d.ellipse([x + (wx - 15) * s, y - 14 * s, x + (wx + 15) * s, y + 16 * s],
                  fill=(15, 23, 42))
        d.ellipse([x + (wx - 6) * s, y - 5 * s, x + (wx + 6) * s, y + 7 * s],
                  fill=(203, 213, 225))

def draw_city3d(img, t, ground=None):
    """Pseudo-3D city: buildings with lit front + shaded side + roof,
    perspective road, moving cars/bus/train, street lights."""
    from PIL import ImageDraw
    W, H = img.width, img.height
    ground = ground or (H - 230)
    d = ImageDraw.Draw(img, "RGBA")
    # far skyline silhouette (slow parallax)
    rnd = random.Random(42)
    x = -((t * 7) % 150)
    while x < W + 60:
        bw, bh = rnd.randint(80, 140), rnd.randint(260, 560)
        d.rectangle([x, ground - bh, x + bw, ground], fill=(90, 120, 170, 120))
        x += bw + 22
    # mid 3D buildings
    rnd = random.Random(7)
    cols = [(37, 99, 235), (14, 116, 144), (21, 94, 160), (8, 145, 178),
            (2, 132, 199), (22, 163, 74)]
    x = -40 - ((t * 16) % 190)
    bi = 0
    while x < W + 80:
        bw, bh = rnd.randint(92, 132), rnd.randint(250, 520)
        dep = 34  # depth offset for side face
        col = cols[bi % len(cols)]; bi += 1
        side = _mix(col, (10, 10, 40), 0.45)
        roof = _mix(col, (255, 255, 255), 0.35)
        top = ground - bh
        # side face + roof (pseudo-3D)
        d.polygon([(x + bw, top), (x + bw + dep, top - dep * 0.62),
                   (x + bw + dep, ground - dep * 0.62), (x + bw, ground)], fill=side + (255,))
        d.polygon([(x, top), (x + dep, top - dep * 0.62),
                   (x + bw + dep, top - dep * 0.62), (x + bw, top)], fill=roof + (255,))
        d.rectangle([x, top, x + bw, ground], fill=col + (255,))
        # lit windows, some flicker
        wrnd = random.Random(1000 + bi * 17)
        for wy in range(top + 26, ground - 34, 46):
            for wx in range(int(x) + 15, int(x) + bw - 20, 36):
                lit = wrnd.random()
                if lit > 0.3:
                    flick = 200 + int(55 * math.sin(t * 3 + wx * 0.1 + wy))
                    d.rectangle([wx, wy, wx + 19, wy + 24],
                                fill=(255, 214, 64, max(120, flick)))
                else:
                    d.rectangle([wx, wy, wx + 19, wy + 24], fill=(30, 41, 82, 200))
        x += bw + dep + 26
    # perspective road
    d.polygon([(0, ground), (W, ground), (W, H), (0, H)], fill=(41, 52, 74, 255))
    d.polygon([(W * 0.30, ground), (W * 0.70, ground), (W * 1.05, H), (-W * 0.05, H)],
              fill=(55, 68, 94, 255))
    # moving lane dashes (perspective)
    for k in range(7):
        f = ((k / 7) + t * 0.55) % 1.0
        y = ground + f * f * (H - ground)
        wdt = 6 + f * 30
        cxr = W // 2
        d.polygon([(cxr - wdt / 2, y), (cxr + wdt / 2, y),
                   (cxr + wdt * 0.8, y + 10 + f * 42), (cxr - wdt * 0.8, y + 10 + f * 42)],
                  fill=(254, 240, 138, 235))
    # vehicles: train far lane, bus + cars near lanes, opposite directions
    tx = (t * 150) % (W + 560) - 300
    _vehicle(d, tx, ground + 52, 0.62, (2, 132, 199), "train")
    bx = W - ((t * 105) % (W + 420)) + 60
    _vehicle(d, bx, ground + 128, 0.95, (13, 148, 136), "bus")
    for k, (spd, lane, col) in enumerate([(190, 196, (14, 165, 233)),
                                           (240, 252, (34, 197, 94))]):
        cxv = ((t * spd + k * 430) % (W + 360)) - 180
        _vehicle(d, cxv, ground + lane, 1.05 + k * 0.22, col, "car")
    # street lights with glow
    for k in range(4):
        lx = 70 + k * (W - 140) // 3
        d.line([(lx, ground + 6), (lx, ground - 118)], fill=(15, 23, 42), width=8)
        d.ellipse([lx - 34, ground - 152, lx + 34, ground - 84], fill=(255, 214, 64, 70))
        d.ellipse([lx - 13, ground - 131, lx + 13, ground - 105], fill=(255, 226, 120))
    return img

def draw_perspective_journey(img, t, accent=(2, 132, 199)):
    """Reference-style depth: blue gradient sky, fluffy cloud sea below,
    long rail bridge receding to horizon vanishing point, train travelling
    away shrinking with perspective. Original composition."""
    from PIL import Image, ImageDraw
    W, H = img.width, img.height
    # blue gradient sky (deep top -> pale horizon)
    strip = Image.new("RGB", (1, H))
    for y in range(H):
        f = y / H
        if f < 0.55:
            col = _mix((24, 78, 190), (86, 156, 240), f / 0.55)
        else:
            col = _mix((86, 156, 240), (214, 238, 255), (f - 0.55) / 0.45)
        strip.putpixel((0, y), col)
    img.paste(strip.resize((W, H)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(99)
    for k in range(46):  # faint stars upper sky
        x, y = rnd.randint(0, W), rnd.randint(0, int(H * 0.34))
        tw = 70 + int(110 * abs(math.sin(t * 2 + k)))
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, tw))
    # sun glow upper right
    sx, sy = int(W * 0.82), int(H * 0.13)
    for gr, ga in ((170, 36), (118, 58), (72, 86)):
        d.ellipse([sx - gr, sy - gr, sx + gr, sy + gr], fill=(255, 226, 140, ga))
    d.ellipse([sx - 44, sy - 44, sx + 44, sy + 44], fill=(255, 240, 180))
    vp_x, vp_y = W // 2, int(H * 0.52)  # vanishing point on horizon
    # distant mountains at horizon
    for k, (mx, mw, mh, col) in enumerate([(60, 340, 120, (96, 140, 210, 170)),
                                            (W - 80, 380, 150, (76, 120, 196, 190)),
                                            (W // 2 - 160, 300, 84, (126, 170, 226, 150))]):
        d.polygon([(mx - mw // 2, vp_y + 26), (mx, vp_y + 26 - mh), (mx + mw // 2, vp_y + 26)],
                  fill=col)
        d.polygon([(mx - 34, vp_y + 26 - mh + 40), (mx, vp_y + 26 - mh),
                   (mx + 34, vp_y + 26 - mh + 40)], fill=(255, 255, 255, 210))
    # cloud sea: layered fluffy clouds, nearer = bigger/faster (parallax)
    for layer, (ybase, scale, spd, alpha) in enumerate([
            (0.56, 0.55, 10, 190), (0.66, 0.85, 20, 225), (0.80, 1.3, 36, 248)]):
        crnd = random.Random(500 + layer * 13)
        for k in range(7):
            bx = (crnd.randint(-180, W) + t * spd) % (W + 380) - 190
            by = int(H * ybase) + crnd.randint(-26, 30)
            s = scale * (0.85 + crnd.random() * 0.45)
            for dx, dy, r in ((0, 0, 66), (62, 14, 50), (-64, 16, 48), (18, -30, 54),
                              (-30, -18, 42)):
                d.ellipse([bx + (dx - r) * s, by + (dy - r * 0.6) * s,
                           bx + (dx + r) * s, by + (dy + r * 0.6) * s],
                          fill=(255, 255, 255, alpha))
            d.ellipse([bx - 70 * s, by + 18 * s, bx + 78 * s, by + 52 * s],
                      fill=(196, 222, 250, int(alpha * 0.55)))  # cloud shadow base
    # rail bridge deck receding to vanishing point
    deck_y = H - 60
    d.polygon([(W * 0.06, deck_y), (W * 0.94, deck_y), (vp_x + 16, vp_y), (vp_x - 16, vp_y)],
              fill=(88, 64, 52, 255))
    d.polygon([(W * 0.16, deck_y), (W * 0.84, deck_y), (vp_x + 9, vp_y), (vp_x - 9, vp_y)],
              fill=(120, 88, 64, 255))
    # rails converging
    for fx in (0.30, 0.70):
        d.line([(W * fx, deck_y), (vp_x + (fx - 0.5) * 22, vp_y)],
               fill=(226, 232, 240), width=9)
        d.line([(W * fx, deck_y), (vp_x + (fx - 0.5) * 22, vp_y)],
               fill=(100, 116, 139), width=3)
    # sleepers shrinking with perspective + bridge pillars
    for k in range(16):
        f = ((k / 16) + t * 0.34) % 1.0
        y = vp_y + (deck_y - vp_y) * (f * f)
        half = 12 + f * f * W * 0.34
        d.line([(vp_x - half, y), (vp_x + half, y)], fill=(70, 48, 36), width=int(2 + f * 9))
    for k in range(6):
        f = 0.14 + k * 0.16
        y = vp_y + (deck_y - vp_y) * (f * f)
        half = 12 + f * f * W * 0.34
        for px in (vp_x - half, vp_x + half):
            d.line([(px, y), (px, y + 90 + f * 160)], fill=(71, 85, 105, 220),
                   width=int(4 + f * 13))
    # train travelling away: cars shrink toward horizon
    prog = (t * 0.16) % 1.0
    for car in range(5):
        f = prog + car * 0.085
        if f > 1.0:
            continue
        y = deck_y - (deck_y - vp_y) * (f * f)  # base of car
        s = 1.25 * (1 - f) ** 1.6 + 0.10
        cw, ch = 300 * s, 150 * s
        cx = vp_x + math.sin(t * 2 + car) * 3 * s
        col = [(2, 132, 199), (13, 148, 136), (14, 165, 233), (22, 163, 74),
               (37, 99, 235)][car % 5]
        # side face (depth) + front face
        d.polygon([(cx + cw / 2, y - ch), (cx + cw / 2 + 34 * s, y - ch - 22 * s),
                   (cx + cw / 2 + 34 * s, y - 22 * s), (cx + cw / 2, y)],
                  fill=_mix(col, (10, 10, 40), 0.45) + (255,))
        d.polygon([(cx - cw / 2, y - ch), (cx - cw / 2 + 34 * s, y - ch - 22 * s),
                   (cx + cw / 2 + 34 * s, y - ch - 22 * s), (cx + cw / 2, y - ch)],
                  fill=_mix(col, (255, 255, 255), 0.35) + (255,))
        d.rounded_rectangle([cx - cw / 2, y - ch, cx + cw / 2, y], int(18 * s), fill=col)
        # windows row
        for wk in range(4):
            wx = cx - cw / 2 + (22 + wk * 70) * s
            d.rounded_rectangle([wx, y - ch + 26 * s, wx + 48 * s, y - ch + 76 * s],
                                int(8 * s), fill=(254, 240, 138))
        d.rectangle([cx - cw / 2, y - 30 * s, cx + cw / 2, y - 16 * s], fill=(255, 255, 255))
        for wx in (-0.34, 0.34):
            d.ellipse([cx + wx * cw - 17 * s, y - 15 * s, cx + wx * cw + 17 * s, y + 19 * s],
                      fill=(15, 23, 42))
    # foreground cloud puffs bottom corners (depth framing)
    for bx, by, s in ((-40, H - 70, 1.5), (W + 30, H - 40, 1.7)):
        for dx, dy, r in ((0, 0, 80), (76, 18, 60), (-72, 20, 56)):
            d.ellipse([bx + (dx - r) * s, by + (dy - r * 0.6) * s,
                       bx + (dx + r) * s, by + (dy + r * 0.6) * s],
                      fill=(255, 255, 255, 252))
    return img
