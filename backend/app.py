import os, asyncio, json, shutil, secrets, hashlib, hmac
# Load .env if present (simple parser, no extra dependency)
_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_env):
    for line in open(_env):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from . import db, research, script_gen, video as video_mod, oauth, publish, seo, autopilot, assistant, drive, gemini, changelog, documentary, studio, studio_core, telegram_archive, storage, backup, jobs, google_ai
from .scheduler import loop as scheduler_loop

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
app = FastAPI(title="AutoCreator AI")

def _token(pw): return hmac.new(pw.encode(), b"autocreator-login", hashlib.sha256).hexdigest()
LOGIN_HTML = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>AutoCreator AI Login</title>
<body style="font-family:sans-serif;background:#0b1020;color:#fff;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0">
<form method=post action=/login style="background:#151b33;padding:32px;border-radius:16px;width:min(90vw,340px)">
<h2 style="margin:0 0 20px">AutoCreator AI</h2>
<input name=username placeholder=Username value=admin style="width:100%;padding:12px;margin-bottom:12px;border-radius:8px;border:0;box-sizing:border-box">
<input name=password type=password placeholder=Password style="width:100%;padding:12px;margin-bottom:16px;border-radius:8px;border:0;box-sizing:border-box">
<button style="width:100%;padding:12px;border:0;border-radius:8px;background:#f5c518;font-weight:bold">Login</button>
<p style="color:#f88">{msg}</p></form></body>"""
@app.get("/login")
def login_page(): return Response(LOGIN_HTML.format(msg=""), media_type="text/html")
@app.post("/login")
async def login_submit(request: Request):
    form = await request.form(); pw = os.environ.get("ADMIN_PASSWORD", "")
    if pw and form.get("username") == "admin" and secrets.compare_digest(str(form.get("password","")), pw):
        r = RedirectResponse("/", status_code=303)
        r.set_cookie("ac_auth", _token(pw), httponly=True, secure=True, samesite="lax", max_age=2592000)
        return r
    return Response(LOGIN_HTML.format(msg="Galat username ya password"), media_type="text/html", status_code=401)
@app.middleware("http")
async def admin_lock(request, call_next):
    pw = os.environ.get("ADMIN_PASSWORD", "")
    if pw and request.url.path not in ("/api/health", "/login") and not request.url.path.startswith("/api/public-video/"):
        if not secrets.compare_digest(request.cookies.get("ac_auth", ""), _token(pw)):
            if request.url.path.startswith("/api/"):
                return JSONResponse({"error": "login required"}, status_code=401)
            return RedirectResponse("/login", status_code=303)
    return await call_next(request)
@app.on_event("startup")
async def startup():
    db.init(); db.log("info", "server", "AutoCreator AI started")
    asyncio.create_task(scheduler_loop())

class IdeaIn(BaseModel): title: str; platform: str = "youtube"; category: str = "education"; summary: str = ""
class ScriptIn(BaseModel): title: str; language: str = "hi"; format: str = "short"; summary: str = ""
class VideoIn(BaseModel): script_id: int = 0; title: str = ""; language: str = "hi"; format: str = "short"; burn_subtitles: bool = True
class VoiceIn(BaseModel): text: str = ""; language: str = "hi"; rate: float = -5; pitch: float = 2
class ThumbIn(BaseModel): title: str; format: str = "short"
class ScheduleIn(BaseModel): video_id: int; platform: str; title: str; description: str = ""; scheduled_at: str; tags: str = ""
class SettingIn(BaseModel): key: str; value: str

@app.get("/api/health")
def health(): return {"status": "ok", "app": "AutoCreator AI", "platforms": ["youtube", "instagram"],
                       "persistence": db.persistence()}

@app.get("/api/overview")
def overview():
    db.init()
    return {"ideas": db.one("SELECT COUNT(*) c FROM ideas")["c"],
            "scripts": db.one("SELECT COUNT(*) c FROM scripts")["c"],
            "videos_ready": db.one("SELECT COUNT(*) c FROM videos WHERE status='ready'")["c"],
            "scheduled": db.one("SELECT COUNT(*) c FROM scheduled_posts WHERE status='queued'")["c"],
            "published": db.one("SELECT COUNT(*) c FROM published")["c"],
            "accounts": oauth.accounts_status(),
            "recent_logs": db.rows("SELECT * FROM automation_logs ORDER BY id DESC LIMIT 10")}

@app.get("/api/ideas")
def ideas(platform: str = ""):
    q = "SELECT * FROM ideas" + (" WHERE platform=?" if platform else "") + " ORDER BY id DESC LIMIT 200"
    return db.rows(q, (platform,) if platform else ())

@app.post("/api/ideas")
def create_idea(i: IdeaIn):
    nid = db.add_idea(i.title, i.platform, i.category, i.summary, "", "manual")
    if nid is None: return {"duplicate_prevented": True, "message": "Same idea already exists"}
    return {"id": nid}

@app.post("/api/research/run")
async def research_run(): return await asyncio.to_thread(research.run_research)

@app.get("/api/trending")
def trending(): return db.rows("SELECT * FROM ideas WHERE category='trending' ORDER BY id DESC LIMIT 50")

@app.post("/api/scripts/generate")
def gen_script(s: ScriptIn): return script_gen.generate(s.title, s.language, s.format, s.summary)

@app.get("/api/scripts")
def scripts(): return db.rows("SELECT id,title,language,format,hook,created_at FROM scripts ORDER BY id DESC LIMIT 100")

@app.post("/api/videos/generate")
async def gen_video(v: VideoIn):
    if v.script_id:
        row = db.one("SELECT * FROM scripts WHERE id=?", (v.script_id,))
        if not row: raise HTTPException(404, "script not found")
        script = {"id": row["id"], "title": row["title"], "scenes": json.loads(row["scenes_json"]),
                  "full_text": row["full_text"]}
    else:
        script = script_gen.generate(v.title or "Untitled", v.language, v.format)
    try:
        return await asyncio.to_thread(video_mod.render_video, script, v.format, v.language, v.burn_subtitles)
    except Exception as e: raise HTTPException(500, str(e))

@app.get("/api/videos")
def videos():
    out = db.rows("SELECT * FROM videos ORDER BY id DESC LIMIT 100")
    for v in out:
        if v["file_path"]: v["url"] = "/output/" + os.path.basename(v["file_path"])
        if v["thumbnail_path"]: v["thumbnail_url"] = "/output/" + os.path.basename(v["thumbnail_path"])
    return out

@app.get("/api/voice/choices")
def voice_choices():
    return [{"voice": v, "label": l} for v, l in video_mod.VOICE_CHOICES]

@app.post("/api/voice/preview")
async def voice_preview(v: VoiceIn):
    os.makedirs(video_mod.OUT, exist_ok=True)
    name = "preview_" + "".join(ch for ch in v.language if ch.isalnum()) + ".mp3"
    path = os.path.join(video_mod.OUT, name)
    text = v.text or ("This door looks useless. But behind it, "
                      "something impossible is happening.")
    ok = await asyncio.to_thread(video_mod.make_voice_named, text, v.language, path, v.rate, v.pitch)
    return {"file": "/output/" + name, "voice": v.language, "ok": ok}

@app.post("/api/voice/generate")
async def gen_voice(v: VoiceIn):
    path = os.path.join(video_mod.OUT, f"voice_{abs(hash(v.text))%99999}.mp3")
    ok = await asyncio.to_thread(video_mod.make_voice, v.text, v.language, path)
    return {"file": "/output/" + os.path.basename(path), "voice_ok": ok,
            "note": "free TTS voice (edge-tts, gTTS fallback)" if ok else "TTS failed - silent fallback, see logs"}

@app.post("/api/subtitles/generate")
def gen_subs(s: ScriptIn):
    script = script_gen.generate(s.title, s.language, s.format, s.summary)
    os.makedirs(video_mod.OUT, exist_ok=True)
    path = video_mod.make_srt(script["scenes"], os.path.join(video_mod.OUT, f"subs_{script['id']}.srt"))
    return {"file": "/output/" + os.path.basename(path), "content": open(path, encoding="utf-8").read()}

@app.post("/api/thumbnails/generate")
def gen_thumb(t: ThumbIn):
    os.makedirs(video_mod.OUT, exist_ok=True)
    w, h = (1080, 1920) if t.format in ("short", "reel") else (1280, 720)
    path = video_mod.make_thumbnail(t.title, w, h, os.path.join(video_mod.OUT, f"thumb_{abs(hash(t.title))%99999}.jpg"))
    return {"file": "/output/" + os.path.basename(path), "width": w, "height": h}

@app.post("/api/reference/upload")
async def reference(file: UploadFile = File(...)):
    up = os.path.join(ROOT, "uploads"); os.makedirs(up, exist_ok=True)
    path = os.path.join(up, file.filename)
    with open(path, "wb") as f: shutil.copyfileobj(file.file, f)
    style = await asyncio.to_thread(video_mod.reference_style, path)
    style["filename"] = file.filename
    style["saved_at"] = db.now()
    style["note"] = ("Style save ho gayi - aage ki documentary videos isi pace/colors/"
                     "format ko follow karengi. Sirf style, content copy nahi hota.")
    db.kv_set("reference_style", json.dumps(style))
    return style

@app.get("/api/reference/style")
def reference_saved():
    raw = db.kv_get("reference_style")
    try: return {"saved": bool(raw), "style": json.loads(raw) if raw else None}
    except Exception: return {"saved": False, "style": None}

@app.get("/api/viral/ideas")
def viral_ideas():
    """Next viral topic candidates from research ideas, ranked: real
    facts/documentary topics first, junk search phrases last."""
    db.init()
    rows = db.rows("SELECT * FROM ideas ORDER BY id DESC LIMIT 200")
    junk = ("admit card", "result", "login", "download", " link", "apply online",
            "vacancy", "syllabus", "answer key", "cut off", "hall ticket")
    def score(i):
        t = (i.get("title") or "").lower()
        sc = 0
        if i.get("category") in ("facts", "education", "documentary", "history"): sc += 50
        if i.get("category") == "trending": sc += 10
        if any(j in t for j in junk): sc -= 60
        if len(t.split()) <= 2: sc -= 30
        if any(w in t for w in ("mystery", "vanish", "secret", "never", "hidden",
                                "untold", "surviv", "empire", "origin")): sc += 25
        return sc
    ranked = sorted(rows, key=score, reverse=True)
    for i in ranked: i["viral_score"] = score(i)
    return {"ideas": ranked[:20], "total": len(rows)}

@app.post("/api/videos/upload")
async def upload_video(file: UploadFile = File(...), title: str = "Untitled"):
    db.init(); os.makedirs(video_mod.OUT, exist_ok=True)
    vid = db.execute("INSERT INTO videos(script_id,title,format,status,created_at,updated_at) VALUES(NULL,?,'short','rendering',?,?)",
                     (title, db.now(), db.now()))
    final = os.path.join(video_mod.OUT, f"video{vid}.mp4")
    with open(final, "wb") as f: shutil.copyfileobj(file.file, f)
    db.execute("UPDATE videos SET status='ready',file_path=?,updated_at=? WHERE id=?", (final, db.now(), vid))
    return {"id": vid, "status": "ready", "file": final, "size_bytes": os.path.getsize(final)}


@app.get("/api/public-video/{name}")
def public_video(name: str, t: str = ""):
    name = os.path.basename(name)
    if not secrets.compare_digest(t, publish.public_token(name)):
        raise HTTPException(403, "bad token")
    path = os.path.join(video_mod.OUT, name)
    if not os.path.exists(path): raise HTTPException(404, "video not found")
    return FileResponse(path, media_type="video/mp4")

@app.post("/api/manual-upload")
async def manual_upload(file: UploadFile = File(...), title: str = Form(...),
                        description: str = Form(""), privacy: str = Form("public"),
                        platforms: str = Form("youtube,instagram"), tags: str = Form(""),
                        youtube_account: str = Form("youtube"),
                        instagram_account: str = Form("instagram"),
                        thumbnail: UploadFile = File(None)):
    """Async publish: file save + queue, turant jawab. Status polling se milega.
    Same file dobara bhejne par duplicate nahi banta - purana link/status milega."""
    if not (file.filename or "").lower().endswith(".mp4"):
        raise HTTPException(400, "Sirf .mp4 file chalegi")
    if privacy not in ("public", "private", "unlisted"): privacy = "private"
    plats = [p.strip() for p in platforms.split(",") if p.strip() in ("youtube", "instagram")]
    if not plats: raise HTTPException(400, "Kam se kam ek platform chuno")
    db.init(); os.makedirs(video_mod.OUT, exist_ok=True)
    vid = db.execute("INSERT INTO videos(script_id,title,format,status,created_at,updated_at) VALUES(NULL,?,'short','rendering',?,?)",
                     (title, db.now(), db.now()))
    final = os.path.join(video_mod.OUT, f"video{vid}.mp4")
    with open(final, "wb") as f: shutil.copyfileobj(file.file, f)
    thumb_path = None
    if thumbnail is not None and thumbnail.filename:
        ext = os.path.splitext(thumbnail.filename)[1].lower()
        if ext in (".jpg", ".jpeg", ".png"):
            thumb_path = os.path.join(video_mod.OUT, f"thumb{vid}{ext}")
            with open(thumb_path, "wb") as f: shutil.copyfileobj(thumbnail.file, f)
    quality = await asyncio.to_thread(publish.ensure_faststart, final)
    fhash = publish.file_hash(final)
    db.execute("UPDATE videos SET status='ready',file_path=?,thumbnail_path=?,file_hash=?,updated_at=? WHERE id=?",
               (final, thumb_path, fhash, db.now(), vid))
    acct_for = {"youtube": youtube_account, "instagram": instagram_account}
    results = []
    for plat in plats:
        r = publish.schedule(vid, plat, title, description, db.now(), tags=tags,
                             privacy=privacy, fhash=fhash, account=acct_for[plat])
        if r.get("duplicate_prevented") and r.get("status") == "failed" and r.get("id"):
            db.execute("UPDATE scheduled_posts SET status='queued',attempts=0,video_id=?,scheduled_at=? WHERE id=?",
                       (vid, db.now(), r["id"]))
            r["status"] = "queued"
        results.append({"platform": plat, "id": r.get("id"), "status": r.get("status"),
                        "url": r.get("url"), "duplicate_prevented": bool(r.get("duplicate_prevented"))})
    asyncio.create_task(publish.run_queue())
    return JSONResponse({"video_id": vid, "privacy": privacy, "results": results,
                         "quality": {**quality, "note": "File as-is gayi, website ne recompress nahi kiya. YouTube/Instagram apne server par khud compress karte hain - 1080p upload par best quality milti hai."},
                         "note": "Publish background me chal raha hai - status check karo, dobara upload mat karo"},
                        status_code=202)

class LibraryPostIn(BaseModel):
    source: str; ref: str; title: str; description: str = ""
    privacy: str = "public"; platforms: str = "youtube,instagram"; tags: str = ""
    youtube_account: str = "youtube"; instagram_account: str = "instagram"

@app.get("/api/library")
async def library():
    db.init()
    local = db.rows("SELECT id,title,file_path,thumbnail_path,created_at FROM videos WHERE status='ready' ORDER BY id DESC LIMIT 50")
    local = [v for v in local if v["file_path"] and os.path.exists(v["file_path"])]
    d = await drive.list_files()
    drive_videos = [f for f in d.get("files", []) if f.get("kind") == "video"] if d.get("connected") else []
    return {"local": local, "drive_connected": bool(d.get("connected")),
            "drive_error": d.get("error") or d.get("note"), "drive": drive_videos}

@app.post("/api/library/post")
async def library_post(d: LibraryPostIn):
    db.init(); os.makedirs(video_mod.OUT, exist_ok=True)
    if d.privacy not in ("public", "private", "unlisted"): d.privacy = "private"
    plats = [p.strip() for p in d.platforms.split(",") if p.strip() in ("youtube", "instagram")]
    if not plats: raise HTTPException(400, "Kam se kam ek platform chuno")
    if d.source == "drive":
        vid = db.execute("INSERT INTO videos(script_id,title,format,status,created_at,updated_at) VALUES(NULL,?,'short','rendering',?,?)",
                         (d.title, db.now(), db.now()))
        final = os.path.join(video_mod.OUT, f"video{vid}.mp4")
        try: await drive._download(d.ref, final)
        except Exception as e:
            db.execute("DELETE FROM videos WHERE id=?", (vid,)); raise HTTPException(502, f"Drive download fail: {e}")
        await asyncio.to_thread(publish.ensure_faststart, final)
        fhash = publish.file_hash(final)
        db.execute("UPDATE videos SET status='ready',file_path=?,file_hash=?,updated_at=? WHERE id=?",
                   (final, fhash, db.now(), vid))
    else:
        vid = int(d.ref)
        v = db.one("SELECT * FROM videos WHERE id=?", (vid,))
        if not v or not v["file_path"] or not os.path.exists(v["file_path"]):
            raise HTTPException(404, "Library video nahi mili")
        fhash = v.get("file_hash") or publish.file_hash(v["file_path"])
    results = []
    for plat in plats:
        r = publish.schedule(vid, plat, d.title, d.description, db.now(), tags=d.tags,
                             privacy=d.privacy, fhash=fhash,
                             account=d.youtube_account if plat == "youtube" else d.instagram_account)
        if r.get("duplicate_prevented") and r.get("status") == "failed" and r.get("id"):
            db.execute("UPDATE scheduled_posts SET status='queued',attempts=0,video_id=?,scheduled_at=? WHERE id=?",
                       (vid, db.now(), r["id"]))
            r["status"] = "queued"
        results.append({"platform": plat, "id": r.get("id"), "status": r.get("status"),
                        "url": r.get("url"), "duplicate_prevented": bool(r.get("duplicate_prevented"))})
    asyncio.create_task(publish.run_queue())
    return JSONResponse({"video_id": vid, "results": results,
                         "note": "Publish background me chal raha hai - status check karo"},
                        status_code=202)

@app.get("/api/schedule")
def schedule_list(): return db.rows("SELECT * FROM scheduled_posts ORDER BY scheduled_at DESC LIMIT 100")

@app.post("/api/schedule")
def schedule_create(s: ScheduleIn):
    if s.platform not in ("youtube", "instagram"): raise HTTPException(400, "Only youtube or instagram")
    return publish.schedule(s.video_id, s.platform, s.title, s.description, s.scheduled_at, tags=s.tags)

@app.delete("/api/schedule/{sid}")
def schedule_delete(sid: int):
    db.execute("DELETE FROM scheduled_posts WHERE id=?", (sid,)); return {"deleted": sid}

@app.post("/api/publish/run-queue")
async def run_queue(): return await publish.run_queue()

@app.get("/api/published")
def published(): return db.rows("SELECT * FROM published ORDER BY id DESC LIMIT 100")

@app.get("/api/analytics")
def analytics():
    return {"by_platform_published": db.rows("SELECT platform,COUNT(*) c FROM published GROUP BY platform"),
            "queue_by_status": db.rows("SELECT status,COUNT(*) c FROM scheduled_posts GROUP BY status"),
            "videos_by_status": db.rows("SELECT status,COUNT(*) c FROM videos GROUP BY status"),
            "note": "Real view/like analytics need the connected account's API; counts above are from your local database."}

@app.get("/api/accounts")
async def accounts(): return await oauth.refresh_account_names()

@app.get("/api/publish/status")
def publish_status(ids: str = ""):
    id_list = [int(x) for x in ids.split(",") if x.strip().isdigit()]
    return {"results": publish.status_for(id_list)}

@app.post("/api/publish/resolve/{sid}")
async def publish_resolve(sid: int):
    return await publish.resolve_ambiguous(sid)

@app.get("/api/oauth/youtube/start")
def yt_start(slot: int = 1):
    try: return RedirectResponse(oauth.youtube_auth_url(slot))
    except RuntimeError as e: raise HTTPException(400, str(e))

@app.get("/api/oauth/youtube/callback")
async def yt_cb(code: str = "", error: str = "", state: str = ""):
    if error or not code: return RedirectResponse("/?oauth_error=" + (error or "no_code"))
    try:
        await oauth.youtube_callback(code, oauth.slot_from_state(state))
    except Exception as e:
        db.log("error", "oauth", f"youtube callback failed: {e}")
        return RedirectResponse("/?oauth_error=youtube_callback_failed")
    return RedirectResponse("/?connected=youtube")

@app.get("/api/oauth/instagram/start")
def ig_start(slot: int = 1):
    try: return RedirectResponse(oauth.instagram_auth_url(slot))
    except RuntimeError as e: raise HTTPException(400, str(e))

@app.get("/api/oauth/instagram/callback")
async def ig_cb(code: str = "", error: str = "", state: str = ""):
    if error or not code: return RedirectResponse("/?oauth_error=" + (error or "no_code"))
    try:
        await oauth.instagram_callback(code, oauth.slot_from_state(state))
    except Exception as e:
        db.log("error", "oauth", f"instagram callback failed: {e}")
        return RedirectResponse("/?oauth_error=instagram_callback_failed")
    return RedirectResponse("/?connected=instagram")

@app.get("/api/oauth/drive/start")
def drive_start():
    try: return RedirectResponse(oauth.drive_auth_url())
    except Exception as e: return JSONResponse({"error": str(e)}, status_code=400)

@app.get("/api/oauth/drive/callback")
async def drive_cb(code: str = "", error: str = ""):
    if error or not code: return RedirectResponse("/?oauth_error=" + (error or "no_code"))
    try:
        await oauth.drive_callback(code)
        return RedirectResponse("/?connected=drive")
    except Exception as e:
        db.log("error", "oauth", f"drive callback failed: {e}")
        return RedirectResponse("/?oauth_error=drive_callback_failed")

@app.get("/api/drive/status")
def drive_status(): return drive.status()

@app.get("/api/drive/files")
async def drive_files(): return await drive.list_files()

class DriveProcessIn(BaseModel):
    file_id: str; name: str; mime: str; publish: bool = True

@app.post("/api/drive/process")
async def drive_process(d: DriveProcessIn):
    try:
        return await drive.process_file(d.file_id, d.name, d.mime, d.publish)
    except Exception as e:
        db.log("error", "drive", str(e))
        return JSONResponse({"error": str(e)[:500]}, status_code=400)

@app.post("/api/oauth/{platform}/disconnect")
async def disconnect(platform: str):
    if platform not in oauth.SLOTS: raise HTTPException(400, "unknown platform")
    return await oauth.disconnect(platform)

class SeoIn(BaseModel):
    title: str; summary: str = ""; language: str = "hi"; niche: str = ""; format: str = "short"

@app.post("/api/seo/generate")
def seo_generate(s: SeoIn):
    return seo.make_seo(s.title, s.summary, s.language, s.niche, s.format)

class ChatIn(BaseModel):
    message: str

@app.get("/api/gemini/status")
def gemini_status(): return {"configured": gemini.configured(), "model": gemini.MODEL}

@app.post("/api/gemini/chat")
async def gemini_chat(c: ChatIn): return await gemini.chat(c.message)

def _admin_requests():
    import json as _json
    raw = db.kv_get("admin_requests") or []
    if isinstance(raw, str):
        try: raw = _json.loads(raw)
        except Exception: raw = []
    return raw

@app.get("/api/admin/requests")
def admin_requests():
    return {"requests": _admin_requests(), "updates": changelog.UPDATES}

@app.post("/api/admin/requests")
def admin_request_new(c: ChatIn):
    import json as _json, uuid
    reqs = _admin_requests()
    req = {"id": uuid.uuid4().hex[:8], "text": c.message[:2000],
           "status": "pending", "at": db.now(), "note": ""}
    reqs.append(req)
    db.kv_set("admin_requests", _json.dumps(reqs[-100:]))
    db.log("info", "admin", f"New admin request: {c.message[:120]}")
    return {"ok": True, "request": req,
            "reply": "Request Muse tak pahunch gayi ✅ Fix hote hi yahin Admin section me update dikhega."}

@app.post("/api/admin/requests/{rid}/done")
def admin_request_done(rid: str, c: ChatIn):
    import json as _json
    reqs = _admin_requests()
    for r in reqs:
        if r["id"] == rid:
            r["status"] = "done"; r["note"] = c.message[:500]; r["done_at"] = db.now()
    db.kv_set("admin_requests", _json.dumps(reqs[-100:]))
    return {"ok": True}

@app.post("/api/assistant/chat")
async def assistant_chat(c: ChatIn):
    return await assistant.chat(c.message)

@app.get("/api/autopilot/status")
def autopilot_status(): return autopilot.status()

@app.post("/api/autopilot/run")
async def autopilot_run(): return await autopilot.run_autopilot(force=True)

class DocumentaryIn(BaseModel):
    mode: str = "publish"; topic: str = ""; duration: str = "short"
    voice: str = "aria"; hindi_subtitles: bool = True; style: str = "vox"

@app.get("/api/google-ai/status")
def google_ai_status(): return google_ai.status()

class ProviderKeysIn(BaseModel):
    meta_video: str = ""; veo: str = ""; gemini: str = ""; gemini_omni: str = ""

@app.post("/api/google-ai/keys")
def google_ai_keys(k: ProviderKeysIn):
    return {"ok": True, "keys": google_ai.save_keys(k.dict()),
            "note": "Keys encrypted save ho gayi, wapas kabhi nahi dikhengi"}

@app.get("/api/documentary/status")
def documentary_status(): return documentary.status()

@app.get("/api/voice/catalog")
def voice_catalog():
    return {"voices": documentary.VOICE_CATALOG,
            "settings": documentary.studio_settings(),
            "narration_styles": documentary.NARRATION_STYLES,
            "provider": "edge-tts (Microsoft neural voices, free)",
            "limits": "Free neural TTS hai - studio voice actor jaisi emotion nahi, "
                      "lekin rate/pitch/style se kaafi natural ho jati hai."}

@app.get("/api/documentary/storyboard")
def documentary_storyboard():
    return documentary._kv_json("documentary_storyboard") or {"scenes": [],
        "note": "Abhi storyboard nahi bana - pehle documentary banao"}

@app.get("/api/documentary/dashboard")
def documentary_dashboard():
    db.init(); doc = documentary.status()
    q = db.rows("SELECT status,COUNT(*) c FROM scheduled_posts GROUP BY status")
    qs = {r["status"]: r["c"] for r in q}
    return {"generated_total": doc["usage"]["total"], "generated_today": doc["usage"]["today"],
      "processing": 1 if doc["running"] else 0, "state": doc["state"],
      "ready_preview": bool(doc.get("preview")),
      "scheduled": qs.get("queued", 0), "failed": qs.get("failed", 0) + qs.get("error", 0),
      "published": db.one("SELECT COUNT(*) c FROM published")["c"],
      "automation_on": doc["enabled"], "slots_ist": doc["slots_ist"],
      "accounts": oauth.accounts_status(), "usage": doc["usage"],
      "history": doc["history"][:6], "topic": doc.get("topic")}

@app.post("/api/documentary/run")
async def documentary_run(d: DocumentaryIn = DocumentaryIn()):
    mode = "test" if d.mode == "test" else "publish"
    if documentary.status()["running"]:
        return {"ok": False, "error": "Documentary already ban rahi hai, thoda wait karo"}
    asyncio.create_task(documentary.generate_and_publish(
        mode, topic_text=d.topic[:200],
        duration=d.duration if d.duration in documentary.DURATIONS else "short",
        voice=d.voice, hindi_subtitles=d.hindi_subtitles, style=d.style))
    return {"ok": True, "started": True, "mode": mode,
            "message": "Documentary server par ban rahi hai. Status yahin dikhega."}


@app.get("/api/jobs")
def jobs_list():
    return {"jobs": jobs.list_jobs(),
            "worker": jobs.worker_health(documentary.status()["running"],
                                         documentary.status().get("topic"))}

@app.get("/api/jobs/{job_id}")
def job_get(job_id: str):
    j = jobs.get(job_id)
    if not j: raise HTTPException(404, "Job nahi mila")
    return j

@app.post("/api/jobs/{job_id}/cancel")
def job_cancel(job_id: str):
    r = jobs.cancel(job_id)
    if not r["ok"]: raise HTTPException(400, r["error"])
    return r

@app.post("/api/jobs/{job_id}/retry")
async def job_retry(job_id: str):
    j = jobs.get(job_id)
    if not j: raise HTTPException(404, "Job nahi mila")
    if documentary.status()["running"]:
        raise HTTPException(409, "Ek documentary already ban rahi hai")
    prm = j.get("params") or {}
    asyncio.create_task(documentary.generate_and_publish(
        prm.get("mode", "test"), topic_text=prm.get("topic_text", ""),
        duration=prm.get("duration", "short"), voice=prm.get("voice", "aria"),
        hindi_subtitles=prm.get("hindi_subtitles", True),
        style=prm.get("style", "vox"), parent_job_id=job_id))
    return {"ok": True, "retry_of": job_id,
            "note": "Naya job banega, purana record history me rahega. "
                    "Duplicate publish QC/hash check se rukega."}

@app.get("/api/worker/health")
def worker_health():
    st = documentary.status()
    return jobs.worker_health(st["running"], st.get("topic"))

@app.get("/api/documentary/srt")
def documentary_srt():
    text = db.kv_get("documentary_srt")
    if not text:
        raise HTTPException(404, "Abhi koi SRT nahi bani - pehle documentary banao")
    return Response(text, media_type="application/x-subrip",
                    headers={"Content-Disposition": "attachment; filename=documentary.srt"})

class ThumbIn2(BaseModel):
    title: str = ""; stamp: str = ""; selected: int = -1

@app.post("/api/documentary/thumbnails")
async def documentary_thumbnails(t: ThumbIn2):
    if t.selected >= 0:
        cur = documentary._kv_json("documentary_thumbs") or {}
        cur["selected"] = t.selected
        db.kv_set("documentary_thumbs", json.dumps(cur))
        return cur
    title = t.title.strip()
    if not title:
        seo_pack = documentary._kv_json("documentary_seo") or {}
        title = seo_pack.get("topic") or "The Untold Mystery"
    thumbs = await asyncio.to_thread(studio.make_thumbnails, title[:90], t.stamp)
    db.kv_set("documentary_thumbs", json.dumps(thumbs))
    return thumbs

@app.get("/api/documentary/seo")
def documentary_seo():
    return documentary._kv_json("documentary_seo") or {"empty": True,
        "note": "Abhi SEO pack nahi bana - pehle documentary banao"}

@app.post("/api/documentary/seo")
async def documentary_seo_make(t: ThumbIn2):
    topic_text = t.title.strip() or "Unsolved mystery"
    topic, note = await documentary.build_topic(topic_text, "short", True)
    pack = studio.build_seo(topic, [5.0] * len(topic["lines"]))
    pack["note"] = note
    db.kv_set("documentary_seo", json.dumps(pack))
    return pack

@app.get("/api/documentary/viral-analysis")
async def documentary_viral():
    return await studio.viral_analysis()

@app.get("/api/documentary/agent")
def documentary_agent():
    return studio.agent_status()

class CommandIn(BaseModel): text: str = ""; confirm: bool = False
class TimelineIn(BaseModel): scenes: list = []; topic: str = ""

@app.post("/api/command-center")
async def command_center(c: CommandIn):
    return await studio_core.run_command(c.text, confirm=c.confirm)

@app.get("/api/command-center/history")
def command_history():
    return {"history": studio_core._cmd_history()[-20:],
            "examples": ["documentary banao: Dyatlov Pass", "cinematic karo",
                         "voice aria karo", "music kam karo", "queue dikhao",
                         "status batao", "thumbnail banao", "capacity batao"]}

@app.get("/api/documentary/motion-plan")
def motion_plan():
    plan = documentary._kv_json("documentary_motion_plan")
    if plan: return plan
    topic = documentary._kv_json("documentary_last_topic")
    if topic and topic.get("lines"):
        return studio_core.motion_plan(topic, db.get_setting("documentary_style","vox"))
    return {"scenes": [], "note": "Abhi motion plan nahi bana - pehle documentary banao"}

@app.get("/api/documentary/capacity")
def documentary_capacity():
    return {"capacity": studio_core.capacity(),
            "unique_metrics": studio_core.unique_metrics(),
            "tech_note": studio_core.TECH_NOTE}

@app.get("/api/documentary/timeline")
def timeline_get():
    cur = studio_core.timeline_get()
    if cur: return cur
    sb = documentary._kv_json("documentary_storyboard") or {}
    scenes = [{"narration": x.get("narration",""), "duration_sec": x.get("duration_sec",5),
               "kind": x.get("kind","")} for x in sb.get("scenes", [])]
    return {"topic": sb.get("topic",""), "scenes": scenes,
            "note": "Storyboard se liya gaya - edit karke save karo"}

@app.post("/api/documentary/timeline")
def timeline_save(t: TimelineIn):
    scenes = [x for x in t.scenes if str(x.get("narration","")).strip()]
    if len(scenes) < 2: raise HTTPException(400, "Kam se kam 2 scenes rakho")
    return studio_core.timeline_save(scenes, t.topic)

@app.post("/api/documentary/timeline/undo")
def timeline_undo():
    return studio_core.timeline_undo()

@app.post("/api/documentary/timeline/redo")
def timeline_redo():
    return studio_core.timeline_redo()

@app.post("/api/documentary/timeline/regenerate")
async def timeline_regen():
    if documentary.status()["running"]:
        raise HTTPException(409, "Documentary already ban rahi hai")
    cur = studio_core.timeline_get()
    if not cur or not cur.get("scenes"):
        raise HTTPException(400, "Pehle timeline save karo")
    saved = documentary._kv_json("documentary_last_topic") or {}
    topic = dict(saved)
    topic.setdefault("id", "edited"); topic.setdefault("stamp", "EDITED")
    topic.setdefault("place", ""); topic.setdefault("tags", "documentary")
    topic["title"] = cur.get("topic") or saved.get("title") or "Edited Documentary"
    topic["lines"] = [x["narration"] for x in cur["scenes"]]
    topic["scene_edits"] = cur["scenes"]
    topic.pop("subs", None)
    db.kv_set("documentary_last_topic", json.dumps(topic))
    asyncio.create_task(documentary.generate_and_publish(
        "test", topic_text="__last__",
        voice=db.get_setting("documentary_voice","aria"),
        style=db.get_setting("documentary_style","vox")))
    return {"ok": True, "note": "Edited scenes se preview ban raha hai - Testing Video me dikhega"}

class TelegramIn(BaseModel): token: str = ""; chat_id: str = ""

@app.get("/api/telegram/status")
def telegram_status(): return telegram_archive.status()

@app.post("/api/telegram/config")
def telegram_config(t: TelegramIn):
    return telegram_archive.save_config(t.token, t.chat_id)

@app.post("/api/telegram/disconnect")
def telegram_disconnect(): return telegram_archive.disconnect()

@app.post("/api/telegram/test")
def telegram_test(): return telegram_archive.test_connection()

@app.get("/api/telegram/archive")
def telegram_list(): return telegram_archive.list_archive()

@app.post("/api/telegram/archive/{entry_id}/delete")
def telegram_delete(entry_id: str): return telegram_archive.delete_archived(entry_id)

@app.post("/api/telegram/archive/{entry_id}/retry")
def telegram_retry(entry_id: str): return telegram_archive.retry_archived(entry_id)

class S3In(BaseModel):
    endpoint: str = ""; bucket: str = ""; access_key: str = ""
    secret_key: str = ""; region: str = "auto"

@app.get("/api/storage/dashboard")
def storage_dashboard(): return storage.dashboard(documentary.OUT)

@app.post("/api/storage/s3")
def storage_s3(t: S3In):
    return storage.save_s3(t.endpoint, t.bucket, t.access_key, t.secret_key, t.region)

@app.get("/api/telegram/archive/{entry_id}/restore")
def telegram_restore(entry_id: str): return telegram_archive.restore_link(entry_id)

@app.get("/api/backup/ledger")
def backup_ledger(): return backup.list_backups()

@app.post("/api/backup/retry")
async def backup_retry(): return await backup.retry_failed()

@app.get("/api/backup/{video_uuid}/restore-test")
async def backup_restore_test(video_uuid: str):
    return await backup.restore_test(video_uuid)

@app.post("/api/comments/run")
async def comments_run(): return await autopilot.run_comment_replies()

@app.post("/api/youtube/rename")
async def youtube_rename(s: SettingIn):
    return await autopilot.youtube_rename(s.value)

@app.get("/api/youtube/comments")
async def youtube_comments(): return await autopilot.youtube_comments()

@app.get("/api/instagram/analytics")
async def instagram_analytics(account: str = "instagram"):
    return await autopilot.instagram_analytics(account if account in ("instagram", "instagram2") else "instagram")


@app.get("/api/instagram/posts")
async def instagram_posts(account: str = "instagram"):
    return await autopilot.instagram_list_posts(account if account in ("instagram", "instagram2") else "instagram")

@app.post("/api/instagram/delete-old")
async def instagram_delete_old(s: SettingIn): return await autopilot.instagram_delete_old(s.value)

@app.post("/api/youtube/delete-video")
async def youtube_delete_video(s: SettingIn):
    acct = s.key if s.key in ("youtube", "youtube2") else "youtube"
    return await autopilot.youtube_delete_video(s.value, acct)

@app.post("/api/instagram/delete-post")
async def instagram_delete_post(s: SettingIn):
    acct = s.key if s.key in ("instagram", "instagram2") else "instagram"
    return await autopilot.instagram_delete_post(s.value, acct)

@app.get("/api/analytics/youtube")
async def analytics_youtube(account: str = "youtube"):
    return await autopilot.youtube_analytics(account if account in ("youtube", "youtube2") else "youtube")


@app.get("/api/report/overall")
async def overall_report():
    """One-shot overall report: channel stats, ranking, queue, failures,
    automation status and account connections. Errors are reported
    honestly per-source instead of failing the whole report."""
    import datetime as _dt
    db.init()
    async def safe(coro):
        try: return await coro
        except Exception as e: return {"connected": False, "error": str(e)[:300]}
    yt, ig = await asyncio.gather(safe(autopilot.youtube_analytics()),
                                  safe(autopilot.instagram_analytics()))
    published = db.rows("SELECT * FROM published ORDER BY id DESC LIMIT 100")
    queue = db.rows("SELECT * FROM scheduled_posts ORDER BY scheduled_at DESC LIMIT 100")
    today_ist = (_dt.datetime.now(_dt.timezone.utc)
                 + _dt.timedelta(hours=5, minutes=30)).date().isoformat()
    def ist_date(ts):
        try:
            d = _dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            if d.tzinfo is None: d = d.replace(tzinfo=_dt.timezone.utc)
            return (d + _dt.timedelta(hours=5, minutes=30)).date().isoformat()
        except Exception: return ""
    failures = [q for q in queue if q.get("status") in ("failed", "error")
                or q.get("last_error")]
    return {
        "generated_at": db.now(),
        "youtube": yt,
        "instagram": ig,
        "published": published,
        "published_total": len(published),
        "published_today": sum(1 for x in published
                               if ist_date(x.get("published_at")) == today_ist),
        "published_by_platform": db.rows(
            "SELECT platform,COUNT(*) c FROM published GROUP BY platform"),
        "queue": queue,
        "queue_by_status": db.rows(
            "SELECT status,COUNT(*) c FROM scheduled_posts GROUP BY status"),
        "failures": failures,
        "autopilot": autopilot.status(),
        "accounts": oauth.accounts_status(),
        "persistence": db.persistence(),
    }

@app.get("/api/settings")
def settings():
    out = dict(autopilot.DEFAULTS); out.update(db.all_settings()); return out

@app.post("/api/settings")
def set_setting(s: SettingIn):
    db.set_setting(s.key, s.value); return {"ok": True}

@app.get("/api/logs")
def logs(): return db.rows("SELECT * FROM automation_logs ORDER BY id DESC LIMIT 100")

@app.get("/icon-{size}.png")
def app_icon(size: int):
    # PWA icon generated on the fly (gradient + play button), no binary in repo
    if size not in (192, 512):
        raise HTTPException(404)
    import io
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (size, size), (11, 16, 32))
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.line([(0, y), (size, y)], fill=(int(124 + 112 * y / size),
                                           int(58 + 14 * y / size),
                                           int(237 - 84 * y / size)))
    m = size // 5
    d.rounded_rectangle([m, m, size - m, size - m], radius=size // 8, fill=(255, 255, 255))
    cx = cy = size // 2; s = size // 7
    d.polygon([(cx - s // 2, cy - s), (cx - s // 2, cy + s), (cx + s, cy)], fill=(124, 58, 237))
    buf = io.BytesIO(); img.save(buf, "PNG")
    return Response(buf.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "public, max-age=86400"})

os.makedirs(video_mod.OUT, exist_ok=True)
app.mount("/output", StaticFiles(directory=video_mod.OUT), name="output")
app.mount("/", StaticFiles(directory=os.path.join(ROOT, "frontend"), html=True), name="frontend")
