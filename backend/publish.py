"""Official-API publishing. If an account is not connected the job stays queued
with a clear status - success is never faked. Idempotency key prevents duplicates."""
import os, hashlib, asyncio, hmac
import httpx
from . import db
from .oauth import get_token, fresh_token

def public_token(fname):
    key = (os.environ.get("ADMIN_PASSWORD") or os.environ.get("FERNET_KEY") or "autocreator").encode()
    return hmac.new(key, fname.encode(), hashlib.sha256).hexdigest()[:32]

def schedule(video_id, platform, title, description, when, tags=''):
    key = hashlib.sha256(f"{video_id}:{platform}:{title}".encode()).hexdigest()
    try:
        db.init()
        sid = db.execute("""INSERT INTO scheduled_posts(video_id,platform,title,description,scheduled_at,idempotency_key,created_at,tags)
                            VALUES(?,?,?,?,?,?,?,?)""", (video_id, platform, title, description, when, key, db.now(), tags))
        return {"id": sid, "status": "queued", "idempotency_key": key}
    except Exception:
        existing = db.one("SELECT id,status FROM scheduled_posts WHERE idempotency_key=?", (key,))
        return {"id": existing["id"], "status": existing["status"], "duplicate_prevented": True}

async def publish_youtube(post, video):
    token = await fresh_token("youtube")
    if not token: raise RuntimeError("YouTube not connected - connect a new account first")
    privacy = post.get("privacy") or db.get_setting("youtube_privacy", "private")
    if privacy not in ("private", "unlisted", "public"): privacy = "private"
    tags = [t.strip() for t in (post.get("tags") or "").split(",") if t.strip()]
    meta = {"snippet": {"title": post["title"][:100], "description": post["description"] or "",
                        "tags": tags, "categoryId": "27", "defaultLanguage": "en"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    async with httpx.AsyncClient(timeout=600) as c:
        r = await c.post("https://www.googleapis.com/upload/youtube/v3/videos",
                         params={"uploadType": "resumable", "part": "snippet,status"},
                         headers={"Authorization": f"Bearer {token}",
                                  "X-Upload-Content-Type": "video/mp4",
                                  "X-Upload-Content-Length": str(os.path.getsize(video["file_path"]))},
                         json=meta)
        r.raise_for_status(); upload_url = r.headers["Location"]
        with open(video["file_path"], "rb") as f: data = f.read()
        r2 = await c.put(upload_url, content=data, headers={"Content-Type": "video/mp4"})
        r2.raise_for_status(); vid = r2.json()["id"]
    return vid, f"https://youtu.be/{vid}"

async def publish_instagram(post, video):
    token = await fresh_token("instagram")
    if not token: raise RuntimeError("Instagram not connected - connect a new Professional account first")
    public_url = (os.environ.get("PUBLIC_VIDEO_BASE_URL") or os.environ.get("APP_BASE_URL", "")).rstrip("/")
    if not public_url:
        raise RuntimeError("Instagram API needs the video at a PUBLIC https URL. Set APP_BASE_URL to your deployed site URL.")
    from .oauth import _account
    acct = _account("instagram") or {}
    ig_id = acct.get("account_id")
    if not ig_id: raise RuntimeError("Instagram account id nahi mila - reconnect karo")
    fname = os.path.basename(video["file_path"])
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(f"https://graph.facebook.com/v27.0/{ig_id}/media",
                         data={"media_type": "REELS", "video_url": f"{public_url}/api/public-video/{fname}?t={public_token(fname)}",
                               "caption": f"{post['title']}\n{post['description'] or ''}",
                               "access_token": token})
        r.raise_for_status(); container = r.json()["id"]
        for _ in range(30):  # wait for processing
            s = await c.get(f"https://graph.facebook.com/v27.0/{container}",
                            params={"fields": "status_code", "access_token": token})
            if s.json().get("status_code") == "FINISHED": break
            await asyncio.sleep(10)
        r2 = await c.post(f"https://graph.facebook.com/v27.0/{ig_id}/media_publish",
                          data={"creation_id": container, "access_token": token})
        r2.raise_for_status(); mid = r2.json()["id"]
    return mid, f"https://www.instagram.com/reel/{mid}/"

async def run_queue():
    db.init(); results = []
    due = db.rows("SELECT * FROM scheduled_posts WHERE status IN ('queued','failed') AND attempts<3 AND scheduled_at<=? ORDER BY scheduled_at",
                  (db.now(),))
    for post in due:
        video = db.one("SELECT * FROM videos WHERE id=?", (post["video_id"],))
        if not video or video["status"] != "ready" or not video["file_path"] or not os.path.exists(video["file_path"]):
            results.append({"id": post["id"], "result": "waiting: video not ready"}); continue
        if not get_token(post["platform"]):
            db.execute("UPDATE scheduled_posts SET last_error=? WHERE id=?",
                       (f"{post['platform']} not connected - job stays queued", post["id"]))
            results.append({"id": post["id"], "result": "queued: account not connected"}); continue
        db.execute("UPDATE scheduled_posts SET status='publishing',attempts=attempts+1 WHERE id=?", (post["id"],))
        try:
            fn = publish_youtube if post["platform"] == "youtube" else publish_instagram
            ext_id, url = await fn(post, video)
            db.execute("UPDATE scheduled_posts SET status='published',last_error=NULL WHERE id=?", (post["id"],))
            db.execute("INSERT INTO published(scheduled_id,platform,external_id,url,published_at) VALUES(?,?,?,?,?)",
                       (post["id"], post["platform"], ext_id, url, db.now()))
            db.log("info", "publish", f"Post #{post['id']} published to {post['platform']}: {url}")
            results.append({"id": post["id"], "result": "published", "url": url, "external_id": ext_id, "platform": post["platform"]})
        except Exception as e:
            db.execute("UPDATE scheduled_posts SET status='failed',last_error=? WHERE id=?", (str(e)[:500], post["id"]))
            db.log("error", "publish", f"Post #{post['id']} failed: {e}")
            results.append({"id": post["id"], "result": "failed", "error": str(e)[:300]})
    return results

if __name__ == "__main__":
    print(asyncio.run(run_queue()))


async def set_youtube_thumbnail(video_id, thumb_path):
    """Official thumbnails.set. Needs verified app / channel permission;
    failure is reported honestly, never faked."""
    token = await fresh_token("youtube")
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
