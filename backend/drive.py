"""Google Drive source: list the user's videos/PDFs, analyze, edit and post.
Video -> vertical 720x1280 edit + burned subtitles + thumbnail + SEO -> publish.
PDF -> text extract -> script -> Hindi voice video -> SEO -> publish.
Read-only Drive scope; files are never modified or deleted in Drive."""
import asyncio, datetime, json, os, re
import httpx
from . import db, script_gen, seo, autopilot
from . import video as video_mod
from .oauth import fresh_token, _account
from .publish import schedule, run_queue

MAX_BYTES = 500 * 1024 * 1024

def status():
    a = _account("drive")
    return {"connected": bool(a and a.get("status") == "connected"),
            "account_name": a.get("account_name") if a else None,
            "auto": db.get_setting("drive_autopilot", "0") == "1",
            "processed": _processed()}

def _processed():
    v = db.kv_get("drive_processed_ids") or []
    if isinstance(v, str):
        try: v = json.loads(v)
        except Exception: v = []
    return v

async def list_files():
    token = await fresh_token("drive")
    if not token:
        return {"connected": False, "files": [],
                "note": "Google Drive connected nahi hai - pehle connect karo"}
    q = ("(mimeType contains 'video/' or mimeType = 'application/pdf') "
         "and trashed = false")
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://www.googleapis.com/drive/v3/files",
                        params={"q": q, "pageSize": 100,
                                "orderBy": "modifiedTime desc",
                                "fields": "files(id,name,mimeType,size,modifiedTime,"
                                          "thumbnailLink,videoMediaMetadata)"},
                        headers={"Authorization": f"Bearer {token}"})
        if r.status_code == 403:
            detail = ""
            try:
                detail = r.json().get("error", {}).get("message", "")[:220]
            except Exception:
                pass
            return {"connected": True, "files": [],
                    "error": "Drive API permission nahi mili - Google Cloud me "
                             "Google Drive API enable karo, phir reconnect karo",
                    "google_detail": detail}
        r.raise_for_status()
        files = r.json().get("files", [])
    done = set(_processed())
    for f in files:
        f["processed"] = f["id"] in done
        f["kind"] = "pdf" if f["mimeType"] == "application/pdf" else "video"
        f["size_mb"] = round(int(f.get("size") or 0) / 1048576, 1)
    return {"connected": True, "files": files}

async def _download(file_id, dest):
    token = await fresh_token("drive")
    if not token:
        raise RuntimeError("Google Drive connected nahi hai")
    async with httpx.AsyncClient(timeout=600, follow_redirects=True) as c:
        async with c.stream("GET",
                            f"https://www.googleapis.com/drive/v3/files/{file_id}",
                            params={"alt": "media"},
                            headers={"Authorization": f"Bearer {token}"}) as r:
            r.raise_for_status()
            total = 0
            with open(dest, "wb") as fh:
                async for chunk in r.aiter_bytes(1024 * 256):
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise RuntimeError("File 500MB se badi hai - free server "
                                           "par process nahi hogi")
                    fh.write(chunk)
    return dest

def _clean_title(name):
    t = re.sub(r"\.[a-z0-9]{2,4}$", "", name, flags=re.I)
    t = re.sub(r"[_\-]+", " ", t).strip()
    return t[:90] or "My Video"

def _edit_video(src, title, lang):
    """Vertical edit + burned subtitles from a generated script + thumbnail."""
    db.init(); os.makedirs(video_mod.OUT, exist_ok=True)
    info = video_mod.probe(src)
    dur = float(info["format"]["duration"])
    trim = min(dur, 59)  # Shorts-safe
    script = script_gen.generate(title, lang, "short", "")
    per = max(4.0, trim / max(1, len(script["scenes"])))
    for sc in script["scenes"]:
        sc["duration_sec"] = per
    vid = db.execute(
        "INSERT INTO videos(script_id,title,format,status,created_at,updated_at) "
        "VALUES(?,?,?,'rendering',?,?)",
        (script.get("id"), title, "short", db.now(), db.now()))
    work = os.path.join(video_mod.OUT, f"drive{vid}")
    os.makedirs(work, exist_ok=True)
    srt = video_mod.make_srt(script["scenes"], os.path.join(work, "subs.srt"))
    final = os.path.join(video_mod.OUT, f"video{vid}.mp4")
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,fps=30,"
          f"subtitles={srt}:force_style='FontSize=15,PrimaryColour=&Hffffff,Outline=2'")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    cmd = ["ffmpeg", "-y", "-i", src, "-t", str(trim), "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart",
           "-threads", "2", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"] if has_audio else ["-an"]
    cmd.append(final)
    video_mod.run(cmd)
    thumb = video_mod.make_thumbnail(title, 1080, 1920,
                                     os.path.join(video_mod.OUT, f"thumb{vid}.jpg"))
    out_dur = float(video_mod.probe(final)["format"]["duration"])
    db.execute("UPDATE videos SET status='ready',file_path=?,thumbnail_path=?,"
               "subtitle_path=?,duration_sec=?,updated_at=? WHERE id=?",
               (final, thumb, srt, out_dur, db.now(), vid))
    return {"id": vid, "file": final, "thumbnail": thumb, "srt": srt,
            "duration_sec": out_dur, "source_duration_sec": dur}

def _pdf_text(path, limit=6000):
    from pypdf import PdfReader
    reader = PdfReader(path)
    text = []
    for page in reader.pages[:30]:
        text.append(page.extract_text() or "")
        if sum(len(t) for t in text) > limit:
            break
    return re.sub(r"\s+", " ", " ".join(text)).strip()[:limit]

async def process_file(file_id, name, mime, publish=True):
    lang = autopilot.setting("autopilot_language")
    title = _clean_title(name)
    os.makedirs(video_mod.OUT, exist_ok=True)
    ext = ".pdf" if mime == "application/pdf" else ".mp4"
    src = os.path.join(video_mod.OUT, f"drive_src_{file_id[:12]}{ext}")
    await _download(file_id, src)
    summary = ""
    try:
        if mime == "application/pdf":
            summary = await asyncio.to_thread(_pdf_text, src)
            if len(summary) < 40:
                raise RuntimeError("PDF me padhne layak text nahi mila "
                                   "(scanned/image PDF ho sakti hai)")
            script = script_gen.generate(title, lang, "short", summary[:800])
            video = await asyncio.to_thread(video_mod.render_video,
                                            script, "short", lang, True)
        else:
            video = await asyncio.to_thread(_edit_video, src, title, lang)
    finally:
        if os.path.exists(src):
            os.remove(src)
    pack = seo.make_seo(title, summary[:500], lang,
                        autopilot.setting("autopilot_niche"), "short")
    result = {"file": name, "video_id": video["id"], "seo_title": pack["title"],
              "tags": pack["tags"], "duration_sec": video["duration_sec"]}
    if publish:
        when = (datetime.datetime.now(datetime.timezone.utc)
                - datetime.timedelta(minutes=1)).isoformat()
        schedule(video["id"], "youtube", pack["title"], pack["description"],
                 when, tags=",".join(pack["tags"]))
        result["publish"] = await run_queue()
    done = _processed()
    if file_id not in done:
        done.append(file_id)
        db.kv_set("drive_processed_ids", json.dumps(done[-300:]))
    db.log("info", "drive", f"Drive file processed: {name} -> {result}")
    return result

async def process_next():
    """Auto mode: process the newest unprocessed Drive file (one per call)."""
    if db.get_setting("drive_autopilot", "0") != "1":
        return {"result": "skipped: drive auto off"}
    listing = await list_files()
    if not listing.get("connected"):
        return {"result": "skipped: drive not connected"}
    for f in listing["files"]:
        if not f["processed"]:
            return await process_file(f["id"], f["name"], f["mimeType"])
    return {"result": "nothing new in Drive"}
