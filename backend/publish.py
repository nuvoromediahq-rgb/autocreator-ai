"""Official-API publishing with hard idempotency.

Rule: same file content (SHA-256) + platform can publish at most once.
The attempt is recorded in a persistent ledger BEFORE the platform call.
Ambiguous outcomes (timeout/5xx after the request may have landed) are
verified against the platform's own list and are NEVER auto-retried.
"""
import os, hashlib, asyncio, hmac, json, re, subprocess
import httpx
from . import db
from .oauth import get_token, fresh_token, _account

_lock = asyncio.Lock()

class PublishError(Exception):
    def __init__(self, msg, ambiguous=False):
        super().__init__(msg); self.ambiguous = ambiguous

def public_token(fname):
    key = (os.environ.get("ADMIN_PASSWORD") or os.environ.get("FERNET_KEY") or "autocreator").encode()
    return hmac.new(key, fname.encode(), hashlib.sha256).hexdigest()[:32]

def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def _norm(t):
    return re.sub(r"\W+", " ", (t or "").lower()).strip()

# ---- persistent ledger (SQLite + Mongo mirror, survives redeploy) ----
def _ledger_all():
    out = {}
    try:
        raw = db.kv_get("publish_ledger_v1")
        if isinstance(raw, str): raw = json.loads(raw)
        if isinstance(raw, dict): out.update(raw)
    except Exception: pass
    try:
        for r in db.rows("SELECT * FROM publish_ledger"):
            out[r["key"]] = r
    except Exception: pass
    return out

def ledger_get(key):
    return _ledger_all().get(key)

def ledger_set(key, platform, title, status, external_id=None, url=None, error=None):
    rec = {"key": key, "platform": platform, "title": title, "status": status,
           "external_id": external_id, "url": url, "error": error,
           "updated_at": db.now()}
    try:
        db.execute("""INSERT INTO publish_ledger(key,platform,title,status,external_id,url,error,created_at,updated_at)
                      VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET
                      status=excluded.status,external_id=excluded.external_id,url=excluded.url,
                      error=excluded.error,updated_at=excluded.updated_at""",
                   (key, platform, title, status, external_id, url, error, db.now(), db.now()))
    except Exception as e:
        db.log("error", "publish", f"ledger sqlite write failed: {e}")
    try:
        all_ = _ledger_all(); all_[key] = rec
        # keep ledger bounded
        if len(all_) > 500:
            all_ = dict(sorted(all_.items(), key=lambda kv: kv[1].get("updated_at", ""))[-500:])
        db.kv_set("publish_ledger_v1", json.dumps(all_))
    except Exception as e:
        db.log("error", "publish", f"ledger mongo write failed: {e}")
    return rec

def idem_key(fhash, platform, account=None):
    # Account in key: same file CAN go to channel 1 and channel 2,
    # but never twice to the same account.
    return hashlib.sha256(f"{fhash}:{account or platform}".encode()).hexdigest()

def ensure_faststart(path):
    """Move moov atom to front with stream-copy ONLY (no recompression,
    quality bilkul same). Helps Instagram fetch + instant playback.
    Original file untouched if anything fails."""
    try:
        with open(path, "rb") as fh: head = fh.read(8 * 1024 * 1024)
        moov, mdat = head.find(b"moov"), head.find(b"mdat")
        if moov != -1 and (mdat == -1 or moov < mdat):
            return {"faststart": "already", "recompressed": False}
        tmp = path + ".faststart.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path,
                            "-c", "copy", "-movflags", "+faststart", tmp],
                           capture_output=True, timeout=300)
        if r.returncode == 0 and os.path.getsize(tmp) > 0:
            os.replace(tmp, path)
            return {"faststart": "remuxed-stream-copy", "recompressed": False}
        if os.path.exists(tmp): os.remove(tmp)
        return {"faststart": "skipped-ffmpeg-fail", "recompressed": False}
    except Exception as e:
        return {"faststart": f"skipped: {e}", "recompressed": False}

def schedule(video_id, platform, title, description, when, tags='', privacy=None, fhash=None, account=None):
    account = account if account in ("youtube", "youtube2", "instagram", "instagram2") else platform
    db.init()
    video = db.one("SELECT * FROM videos WHERE id=?", (video_id,))
    if not fhash and video:
        fhash = video.get("file_hash")
        if not fhash and video.get("file_path") and os.path.exists(video["file_path"]):
            fhash = file_hash(video["file_path"])
            db.execute("UPDATE videos SET file_hash=? WHERE id=?", (fhash, video_id))
    if not fhash:
        fhash = hashlib.sha256(f"video:{video_id}:{title}".encode()).hexdigest()
    key = idem_key(fhash, platform, account)
    led = ledger_get(key)
    if led and led.get("status") in ("published", "publishing", "ambiguous"):
        return {"id": None, "status": led["status"], "url": led.get("url"),
                "external_id": led.get("external_id"), "duplicate_prevented": True,
                "idempotency_key": key}
    try:
        sid = db.execute("""INSERT INTO scheduled_posts(video_id,platform,title,description,scheduled_at,idempotency_key,created_at,tags,privacy,file_hash,account)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                         (video_id, platform, title, description, when, key, db.now(), tags, privacy, fhash, account))
        return {"id": sid, "status": "queued", "idempotency_key": key}
    except Exception:
        existing = db.one("SELECT * FROM scheduled_posts WHERE idempotency_key=?", (key,))
        if existing:
            pub = db.one("SELECT * FROM published WHERE scheduled_id=? ORDER BY id DESC", (existing["id"],))
            return {"id": existing["id"], "status": existing["status"],
                    "url": (pub or {}).get("url"), "duplicate_prevented": True,
                    "idempotency_key": key}
        raise

async def publish_youtube(post, video):
    token = await fresh_token(post.get("account") or "youtube")
    if not token: raise PublishError("YouTube not connected - connect a new account first")
    privacy = post.get("privacy") or db.get_setting("youtube_privacy", "private")
    if privacy not in ("private", "unlisted", "public"): privacy = "private"
    tags = [t.strip() for t in (post.get("tags") or "").split(",") if t.strip()]
    meta = {"snippet": {"title": post["title"][:100], "description": post["description"] or "",
                        "tags": tags, "categoryId": "27", "defaultLanguage": "en"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    async with httpx.AsyncClient(timeout=600) as c:
        try:
            r = await c.post("https://www.googleapis.com/upload/youtube/v3/videos",
                             params={"uploadType": "resumable", "part": "snippet,status"},
                             headers={"Authorization": f"Bearer {token}",
                                      "X-Upload-Content-Type": "video/mp4",
                                      "X-Upload-Content-Length": str(os.path.getsize(video["file_path"]))},
                             json=meta)
        except httpx.HTTPError as e:
            raise PublishError(f"YouTube upload init network error: {e}")
        if r.status_code >= 400:
            raise PublishError(f"YouTube upload init {r.status_code}: {r.text[:220]}")
        upload_url = r.headers.get("Location")
        if not upload_url:
            raise PublishError("YouTube upload init: no upload URL returned")
        async def _chunks():
            # Stream as-is, byte-for-byte: no recompression anywhere.
            with open(video["file_path"], "rb") as fh:
                while True:
                    chunk = fh.read(1024 * 1024)
                    if not chunk: break
                    yield chunk
        try:
            r2 = await c.put(upload_url, content=_chunks(), headers={"Content-Type": "video/mp4"})
        except httpx.HTTPError as e:
            raise PublishError(f"YouTube upload network error (may have landed): {e}", ambiguous=True)
        if r2.status_code >= 500:
            raise PublishError(f"YouTube upload {r2.status_code} (may have landed)", ambiguous=True)
        if r2.status_code >= 400:
            raise PublishError(f"YouTube upload {r2.status_code}: {r2.text[:220]}")
        vid = r2.json().get("id")
        if not vid:
            raise PublishError("YouTube upload response me video id nahi (may have landed)", ambiguous=True)
    return vid, f"https://youtu.be/{vid}"

async def publish_instagram(post, video):
    token = await fresh_token(post.get("account") or "instagram")
    if not token: raise PublishError("Instagram not connected - connect a new Professional account first")
    public_url = (os.environ.get("PUBLIC_VIDEO_BASE_URL") or os.environ.get("APP_BASE_URL", "")).rstrip("/")
    if not public_url:
        raise PublishError("Instagram API needs the video at a PUBLIC https URL. Set APP_BASE_URL to your deployed site URL.")
    acct = _account(post.get("account") or "instagram") or {}
    ig_id = acct.get("account_id")
    if not ig_id: raise PublishError("Instagram account id nahi mila - reconnect karo")
    fname = os.path.basename(video["file_path"])
    async with httpx.AsyncClient(timeout=120) as c:
        try:
            # Explicit bright cover frame: without thumb_offset Meta may show a
            # black placeholder in the profile grid. 1000ms is past any fade-in.
            r = await c.post(f"https://graph.facebook.com/v27.0/{ig_id}/media",
                             data={"media_type": "REELS", "video_url": f"{public_url}/api/public-video/{fname}?t={public_token(fname)}",
                                   "caption": f"{post['title']}\n{post['description'] or ''}",
                                   "thumb_offset": "1000", "share_to_feed": "true",
                                   "access_token": token})
        except httpx.HTTPError as e:
            raise PublishError(f"Instagram container network error: {e}")
        if r.status_code >= 400:
            raise PublishError(f"Instagram container {r.status_code}: {r.text[:220]}")
        container = r.json().get("id")
        if not container:
            raise PublishError("Instagram container id nahi mila")
        finished = False
        for _ in range(30):
            try:
                s = await c.get(f"https://graph.facebook.com/v27.0/{container}",
                                params={"fields": "status_code", "access_token": token})
                code = s.json().get("status_code")
            except Exception:
                code = None
            if code == "FINISHED": finished = True; break
            if code == "ERROR":
                raise PublishError("Instagram video processing ERROR")
            await asyncio.sleep(10)
        if not finished:
            raise PublishError("Instagram processing timeout - publish nahi kiya, dobara try safe hai")
        try:
            r2 = await c.post(f"https://graph.facebook.com/v27.0/{ig_id}/media_publish",
                              data={"creation_id": container, "access_token": token})
        except httpx.HTTPError as e:
            raise PublishError(f"Instagram publish network error (may have landed): {e}", ambiguous=True)
        if r2.status_code >= 500:
            raise PublishError(f"Instagram publish {r2.status_code} (may have landed)", ambiguous=True)
        if r2.status_code >= 400:
            raise PublishError(f"Instagram publish {r2.status_code}: {r2.text[:220]}")
        mid = r2.json().get("id")
        if not mid:
            raise PublishError("Instagram publish response me id nahi (may have landed)", ambiguous=True)
    return mid, f"https://www.instagram.com/reel/{mid}/"

async def verify_existing(platform, title, account=None):
    """Check the platform's own recent list for this exact title.
    Returns (external_id, url) or None. Used after ambiguous errors."""
    want = _norm(title)
    try:
        if platform == "youtube":
            token = await fresh_token(account or "youtube")
            if not token: return None
            hdr = {"Authorization": f"Bearer {token}"}
            async with httpx.AsyncClient(timeout=60) as c:
                r = await c.get("https://www.googleapis.com/youtube/v3/channels",
                                params={"part": "contentDetails", "mine": "true"}, headers=hdr)
                items = r.json().get("items", []) if r.status_code == 200 else []
                uploads = (((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {})
                           .get("uploads")) if items else None
                if not uploads: return None
                pr = await c.get("https://www.googleapis.com/youtube/v3/playlistItems",
                                 params={"part": "snippet,contentDetails", "playlistId": uploads,
                                         "maxResults": 50}, headers=hdr)
                for i in pr.json().get("items", []):
                    t = (i.get("snippet") or {}).get("title", "")
                    if _norm(t) == want:
                        vid = (i.get("contentDetails") or {}).get("videoId")
                        if vid: return vid, f"https://youtu.be/{vid}"
        else:
            token = await fresh_token(account or "instagram")
            acct = _account(account or "instagram") or {}
            ig_id = acct.get("account_id")
            if not token or not ig_id: return None
            async with httpx.AsyncClient(timeout=60) as c:
                r = await c.get(f"https://graph.facebook.com/v27.0/{ig_id}/media",
                                params={"fields": "id,caption,permalink", "limit": 50,
                                        "access_token": token})
                for m in r.json().get("data", []):
                    first = (m.get("caption") or "").split("\n")[0]
                    if _norm(first) == want:
                        return m["id"], m.get("permalink") or f"https://www.instagram.com/reel/{m['id']}/"
    except Exception as e:
        db.log("warn", "publish", f"verify_existing {platform} failed: {e}")
    return None

def _mark_published(post, ext_id, url):
    db.execute("UPDATE scheduled_posts SET status='published',last_error=NULL WHERE id=?", (post["id"],))
    if not db.one("SELECT id FROM published WHERE scheduled_id=? AND external_id=?", (post["id"], ext_id)):
        db.execute("INSERT INTO published(scheduled_id,platform,external_id,url,published_at) VALUES(?,?,?,?,?)",
                   (post["id"], post["platform"], ext_id, url, db.now()))
    ledger_set(post["idempotency_key"], post["platform"], post["title"], "published", ext_id, url)

def _cleanup_video(video_id):
    """Delete library file once every platform post for it is published."""
    posts = db.rows("SELECT status FROM scheduled_posts WHERE video_id=?", (video_id,))
    if not posts or not all(p["status"] == "published" for p in posts):
        return False
    v = db.one("SELECT * FROM videos WHERE id=?", (video_id,))
    if not v: return False
    for fp in (v.get("file_path"), v.get("thumbnail_path")):
        if fp and os.path.exists(fp):
            try: os.remove(fp)
            except Exception: pass
    db.execute("DELETE FROM videos WHERE id=?", (video_id,))
    return True

async def run_queue():
    if _lock.locked():
        return [{"result": "already running"}]
    async with _lock:
        return await _run_queue_locked()

async def _run_queue_locked():
    db.init(); results = []
    due = db.rows("""SELECT * FROM scheduled_posts
                     WHERE status IN ('queued','failed') AND attempts<3 AND scheduled_at<=?
                     ORDER BY scheduled_at""", (db.now(),))
    for post in due:
        key = post["idempotency_key"]
        led = ledger_get(key)
        if led and led.get("status") == "published":
            _mark_published(post, led.get("external_id"), led.get("url"))
            _cleanup_video(post["video_id"])
            results.append({"id": post["id"], "result": "published (ledger)", "url": led.get("url")})
            continue
        if led and led.get("status") in ("publishing", "ambiguous"):
            db.execute("UPDATE scheduled_posts SET status=?,last_error=? WHERE id=?",
                       (led["status"], "Duplicate rokne ke liye auto-retry band hai - pehle platform par check karo", post["id"]))
            results.append({"id": post["id"], "result": led["status"] + ": auto-retry blocked"})
            continue
        video = db.one("SELECT * FROM videos WHERE id=?", (post["video_id"],))
        if not video or video["status"] != "ready" or not video["file_path"] or not os.path.exists(video["file_path"]):
            results.append({"id": post["id"], "result": "waiting: video not ready"}); continue
        if not get_token(post.get("account") or post["platform"]):
            db.execute("UPDATE scheduled_posts SET last_error=? WHERE id=?",
                       (f"{post['platform']} not connected - job stays queued", post["id"]))
            results.append({"id": post["id"], "result": "queued: account not connected"}); continue
        # Claim BEFORE calling the platform. This is the duplicate lock.
        ledger_set(key, post["platform"], post["title"], "publishing")
        db.execute("UPDATE scheduled_posts SET status='publishing',attempts=attempts+1 WHERE id=?", (post["id"],))
        try:
            fn = publish_youtube if post["platform"] == "youtube" else publish_instagram
            ext_id, url = await fn(post, video)
            _mark_published(post, ext_id, url)
            if post["platform"] == "youtube" and video.get("thumbnail_path"):
                await set_youtube_thumbnail(ext_id, video["thumbnail_path"], post.get("account"))
            _cleanup_video(post["video_id"])
            db.log("info", "publish", f"Post #{post['id']} published to {post['platform']}: {url}")
            results.append({"id": post["id"], "result": "published", "url": url,
                            "external_id": ext_id, "platform": post["platform"]})
        except PublishError as e:
            if e.ambiguous:
                await asyncio.sleep(5)
                found = await verify_existing(post["platform"], post["title"], post.get("account"))
                if found:
                    _mark_published(post, found[0], found[1])
                    _cleanup_video(post["video_id"])
                    results.append({"id": post["id"], "result": "published (verified after error)",
                                    "url": found[1], "platform": post["platform"]})
                else:
                    ledger_set(key, post["platform"], post["title"], "ambiguous", error=str(e)[:300])
                    db.execute("UPDATE scheduled_posts SET status='ambiguous',last_error=? WHERE id=?",
                               (str(e)[:500] + " | Platform list me nahi mila, duplicate rokne ke liye auto-retry band", post["id"]))
                    results.append({"id": post["id"], "result": "ambiguous: auto-retry blocked",
                                    "error": str(e)[:300]})
            else:
                ledger_set(key, post["platform"], post["title"], "failed", error=str(e)[:300])
                db.execute("UPDATE scheduled_posts SET status='failed',last_error=? WHERE id=?",
                           (str(e)[:500], post["id"]))
                results.append({"id": post["id"], "result": "failed", "error": str(e)[:300]})
        except Exception as e:  # unknown -> treat as ambiguous, never blind-retry
            ledger_set(key, post["platform"], post["title"], "ambiguous", error=str(e)[:300])
            db.execute("UPDATE scheduled_posts SET status='ambiguous',last_error=? WHERE id=?",
                       (str(e)[:500], post["id"]))
            results.append({"id": post["id"], "result": "ambiguous: auto-retry blocked",
                            "error": str(e)[:300]})
    return results

async def resolve_ambiguous(sid):
    """Manual check for an ambiguous post: verify on platform, never repost."""
    post = db.one("SELECT * FROM scheduled_posts WHERE id=?", (sid,))
    if not post: return {"ok": False, "error": "post nahi mila"}
    found = await verify_existing(post["platform"], post["title"], post.get("account"))
    if found:
        _mark_published(post, found[0], found[1])
        _cleanup_video(post["video_id"])
        return {"ok": True, "status": "published", "url": found[1]}
    return {"ok": True, "status": post["status"],
            "note": "Platform list me abhi nahi mila. Duplicate rokne ke liye repost nahi kiya."}

def status_for(ids):
    out = []
    for sid in ids:
        if sid is None: continue
        post = db.one("SELECT * FROM scheduled_posts WHERE id=?", (sid,))
        if not post: continue
        pub = db.one("SELECT * FROM published WHERE scheduled_id=? ORDER BY id DESC", (sid,))
        out.append({"id": sid, "platform": post["platform"], "status": post["status"],
                    "url": (pub or {}).get("url"), "error": post.get("last_error")})
    return out

async def set_youtube_thumbnail(video_id, thumb_path, account=None):
    token = await fresh_token(account or "youtube")
    if not token:
        return {"ok": False, "error": "YouTube not connected"}
    if not os.path.exists(thumb_path):
        return {"ok": False, "error": "Thumbnail file nahi mili (redeploy wipe?)"}
    try:
        async with httpx.AsyncClient(timeout=120) as c:
            with open(thumb_path, "rb") as f:
                r = await c.post(
                    "https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
                    params={"videoId": video_id, "uploadType": "media"},
                    headers={"Authorization": f"Bearer {token}",
                             "Content-Type": "image/jpeg"}, content=f.read())
            if r.status_code == 200:
                return {"ok": True, "video_id": video_id}
            return {"ok": False, "error": f"YouTube thumbnail {r.status_code}: {r.text[:220]}"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}

if __name__ == "__main__":
    print(asyncio.run(run_queue()))
