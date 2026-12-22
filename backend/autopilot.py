"""Autopilot: the AI social-media manager.
Daily: research -> pick fresh idea -> script -> render -> SEO pack -> publish.
Plus: auto comment replies and channel analytics. YouTube + Instagram only."""
import asyncio, datetime, json, re
import httpx
from . import db, research, script_gen, seo
from . import video as video_mod
from .oauth import fresh_token, _account
from .publish import schedule, run_queue

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

DEFAULTS = {
    "automation_enabled": "1", "daily_research": "1",
    "autopilot_enabled": "1", "autopilot_time": "10:00",
    "autopilot_times": "09:00,13:00,17:00,21:00",
    "autopilot_niche": "interesting facts education",
    "autopilot_language": "en", "autopilot_format": "short",
    "youtube_privacy": "private", "comment_reply_enabled": "1",
}

def setting(k):
    return db.get_setting(k, DEFAULTS.get(k, ""))

def _slots():
    raw = setting("autopilot_times") or setting("autopilot_time") or "10:00"
    out = []
    for part in str(raw).split(","):
        part = part.strip()
        if re.fullmatch(r"\d{1,2}:\d{2}", part):
            hh, mm = part.split(":")
            if int(hh) < 24 and int(mm) < 60:
                out.append(f"{int(hh):02d}:{mm}")
    return sorted(set(out)) or ["10:00"]

def _done_slots():
    v = db.kv_get("autopilot_done_slots") or []
    if isinstance(v, str):
        try: v = json.loads(v)
        except Exception: v = []
    return v

def status():
    return {"enabled": setting("autopilot_enabled") == "1",
            "time_ist": setting("autopilot_time"),
            "times_ist": _slots(),
            "videos_per_day": len(_slots()),
            "niche": setting("autopilot_niche"),
            "language": setting("autopilot_language"),
            "format": setting("autopilot_format"),
            "youtube_privacy": setting("youtube_privacy"),
            "comment_reply": setting("comment_reply_enabled") == "1",
            "last_run_day": db.kv_get("autopilot_last_day"),
            "last_result": db.kv_get("autopilot_last_result"),
            "persistence": db.persistence()}

# Raw Google Trends phrases are search queries, not video topics: single
# words ('nda') and admin lookups ('rrb ntpc graduate admit card link')
# make weak titles and ignore the channel niche. Prefer real topics;
# trending only as a last resort, and skip the admin/fragment ones.
_JUNK_TREND = ("admit card", "result", "login", "download", " link",
               "apply online", "vacancy", "syllabus", "answer key",
               "cut off", "hall ticket")

def _usable_idea(idea):
    title = (idea.get("title") or "").lower()
    topic = title.replace("trending now: ", "").replace(" - what happened?", "").strip()
    if idea.get("category") == "trending":
        if len(topic.split()) < 2:
            return False
        if any(j in topic for j in _JUNK_TREND):
            return False
    return bool(topic)

def _pick_idea():
    used = db.kv_get("autopilot_used_ideas") or []
    if isinstance(used, str):
        try: used = json.loads(used)
        except Exception: used = []
    ideas = db.rows("""SELECT * FROM ideas WHERE platform='youtube'
        ORDER BY CASE category WHEN 'facts' THEN 0 WHEN 'education' THEN 1
        WHEN 'documentary' THEN 2 WHEN 'storytelling' THEN 3
        WHEN 'trending' THEN 4 ELSE 5 END, id DESC LIMIT 100""")
    fresh = [i for i in ideas if i["title"] not in used]
    for i in fresh:
        if _usable_idea(i):
            return i, used
    if fresh:  # only junk/fragment trends left: still publish something
        return fresh[0], used
    return (ideas[0] if ideas else None), used

async def run_autopilot(force=False):
    today = datetime.datetime.now(IST).date().isoformat()
    slot = None
    if not force:
        if setting("autopilot_enabled") != "1":
            return {"result": "skipped: autopilot off"}
        now = datetime.datetime.now(IST)
        done = _done_slots()
        due_slots = [t for t in _slots()
                     if now >= now.replace(hour=int(t[:2]), minute=int(t[3:]),
                                           second=0, microsecond=0)
                     and f"{today} {t}" not in done]
        if not due_slots:
            return {"result": f"waiting: next slot today {_slots()} IST"}
        acct = _account("youtube")
        if not acct or acct.get("status") != "connected":
            return {"result": "waiting: YouTube not connected"}
        slot = due_slots[0]
        done.append(f"{today} {slot}")
        db.kv_set("autopilot_done_slots", json.dumps(done[-60:]))
    db.kv_set("autopilot_last_day", today)
    db.log("info", "autopilot", "Daily autopilot started")
    try:
        await asyncio.to_thread(research.run_research)
        idea, used = _pick_idea()
        if not idea:
            raise RuntimeError("no ideas available after research")
        lang, fmt = setting("autopilot_language"), setting("autopilot_format")
        script = script_gen.generate(idea["title"], lang, fmt, idea.get("summary") or "")
        video = await asyncio.to_thread(video_mod.render_video, script, fmt, lang, True)
        pack = seo.make_seo(idea["title"], idea.get("summary") or "", lang,
                            setting("autopilot_niche"), fmt)
        when = (datetime.datetime.now(datetime.timezone.utc)
                - datetime.timedelta(minutes=1)).isoformat()
        sch = schedule(video["id"], "youtube", pack["title"], pack["description"],
                       when, tags=",".join(pack["tags"]))
        ig = _account("instagram")
        if ig and ig.get("status") == "connected":
            schedule(video["id"], "instagram", pack["title"],
                     pack["description"], when, tags=",".join(pack["tags"]))
        results = await run_queue()
        used.append(idea["title"])
        db.kv_set("autopilot_used_ideas", json.dumps(used[-200:]))
        out = {"result": "done", "idea": idea["title"], "video_id": video["id"],
               "seo_title": pack["title"], "tags": pack["tags"],
               "schedule": sch, "publish": results, "slot": slot}
        db.kv_set("autopilot_last_result", json.dumps(out)[:1500])
        db.log("info", "autopilot", f"Daily autopilot done: {idea['title']} -> {results}")
        return out
    except Exception as e:
        db.kv_set("autopilot_last_result", f"failed: {e}"[:1500])
        db.log("error", "autopilot", f"Daily autopilot failed: {e}")
        return {"result": "failed", "error": str(e)[:500]}

REPLIES_HI = [
    "Dhanyavaad dost! 🙏 Aisi aur videos roz aayengi, subscribe kar lo 🔔",
    "Bahut badhiya sawal! Agli video me ispar bhi baat karenge. Comment ke liye shukriya ❤️",
    "Khushi hui ki video pasand aayi! Agla topic kya ho, batao 👇",
]
REPLIES_EN = [
    "Thanks for watching! 🙏 New videos every day, subscribe 🔔",
    "Great question! We will cover it in a coming video. Thanks for commenting ❤️",
    "Glad you liked it! Tell us the next topic 👇",
]

async def run_comment_replies(limit=5):
    if setting("comment_reply_enabled") != "1":
        return {"result": "skipped: comment replies off"}
    token = await fresh_token("youtube")
    acct = _account("youtube")
    if not token or not acct:
        return {"result": "skipped: YouTube not connected"}
    replied = db.kv_get("replied_comment_ids") or []
    if isinstance(replied, str):
        try: replied = json.loads(replied)
        except Exception: replied = []
    done = []
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://www.googleapis.com/youtube/v3/commentThreads",
                        params={"part": "snippet",
                                "allThreadsRelatedToChannelId": acct["account_id"],
                                "maxResults": 20, "order": "time"},
                        headers={"Authorization": f"Bearer {token}"})
        if r.status_code == 403:
            msg = ("comment reply needs the youtube.force-ssl permission - "
                   "disconnect and reconnect the channel once")
            db.log("warn", "comments", msg)
            return {"result": "blocked", "error": msg}
        r.raise_for_status()
        for item in r.json().get("items", []):
            if len(done) >= limit: break
            top = item["snippet"]["topLevelComment"]
            cid = top["id"]
            author_channel = (top["snippet"].get("authorChannelId") or {}).get("value")
            if cid in replied or author_channel == acct["account_id"]:
                continue
            pool = REPLIES_HI if setting("autopilot_language") == "hi" else REPLIES_EN
            text = pool[len(replied) % len(pool)]
            rr = await c.post("https://www.googleapis.com/youtube/v3/comments",
                              params={"part": "snippet"},
                              headers={"Authorization": f"Bearer {token}"},
                              json={"snippet": {"parentId": cid, "textOriginal": text}})
            if rr.status_code in (200, 201):
                replied.append(cid); done.append(cid)
                log = db.kv_get("comment_reply_log") or []
                if isinstance(log, str):
                    try: log = json.loads(log)
                    except Exception: log = []
                log.append({"comment_id": cid,
                            "author": top["snippet"].get("authorDisplayName", ""),
                            "comment": top["snippet"].get("textOriginal", "")[:300],
                            "reply": text, "at": db.now()})
                db.kv_set("comment_reply_log", json.dumps(log[-200:]))
                db.log("info", "comments", f"Replied to comment {cid}")
            else:
                db.log("error", "comments", f"Reply failed {rr.status_code}: {rr.text[:200]}")
                break
    db.kv_set("replied_comment_ids", json.dumps(replied[-500:]))
    return {"result": "done", "replied": len(done)}

async def youtube_rename(name):
    token = await fresh_token("youtube")
    if not token:
        return {"ok": False, "error": "YouTube not connected"}
    hdr = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://www.googleapis.com/youtube/v3/channels",
                        params={"part": "snippet,brandingSettings",
                                "mine": "true"}, headers=hdr)
        items = r.json().get("items", []) if r.status_code == 200 else []
        if not items:
            return {"ok": False, "error": f"channel nahi mila: {r.text[:200]}"}
        ch = items[0]
        body = {"id": ch["id"],
                "brandingSettings": {"channel": {"title": name}}}
        u = await c.put("https://www.googleapis.com/youtube/v3/channels",
                        params={"part": "brandingSettings"},
                        headers=hdr, json=body)
        if u.status_code != 200:
            return {"ok": False, "error": u.text[:300]}
    return {"ok": True, "name": name}

async def youtube_analytics(account="youtube"):
    token = await fresh_token(account)
    if not token:
        return {"connected": False, "note": "YouTube not connected"}
    hdr = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://www.googleapis.com/youtube/v3/channels",
                        params={"part": "snippet,statistics,contentDetails",
                                "mine": "true"}, headers=hdr)
        r.raise_for_status()
        items = r.json().get("items", [])
        channel = items[0] if items else {}
        uploads = ((channel.get("contentDetails") or {})
                   .get("relatedPlaylists") or {}).get("uploads")
        ids = []
        if uploads:
            pr = await c.get("https://www.googleapis.com/youtube/v3/playlistItems",
                             params={"part": "contentDetails",
                                     "playlistId": uploads, "maxResults": 50},
                             headers=hdr)
            if pr.status_code == 200:
                ids = [i["contentDetails"]["videoId"]
                       for i in pr.json().get("items", [])]
        if not ids:  # fallback: videos this app published
            pub = db.rows("SELECT external_id FROM published "
                          "WHERE platform='youtube' ORDER BY id DESC LIMIT 50")
            ids = [p["external_id"] for p in pub if p["external_id"]]
        videos = []
        if ids:
            vr = await c.get("https://www.googleapis.com/youtube/v3/videos",
                             params={"part": "snippet,statistics,status",
                                     "id": ",".join(ids[:50])}, headers=hdr)
            if vr.status_code == 200:
                for v in vr.json().get("items", []):
                    st = v.get("statistics", {})
                    thumbs = (v["snippet"].get("thumbnails") or {})
                    videos.append({
                        "id": v["id"], "title": v["snippet"]["title"],
                        "url": f"https://youtu.be/{v['id']}",
                        "published_at": v["snippet"].get("publishedAt"),
                        "thumbnail": (thumbs.get("medium") or
                                      thumbs.get("default") or {}).get("url"),
                        "privacy": (v.get("status") or {}).get("privacyStatus"),
                        "views": int(st.get("viewCount", 0)),
                        "likes": int(st.get("likeCount", 0)),
                        "comments": int(st.get("commentCount", 0)),
                        "statistics": st})
    ranked = sorted(videos, key=lambda v: v["views"], reverse=True)
    stats = channel.get("statistics", {})
    return {"connected": True,
            "channel": {"name": (channel.get("snippet") or {}).get("title"),
                        "statistics": stats},
            "summary": {
                "total_views": int(stats.get("viewCount", 0)),
                "subscribers": int(stats.get("subscriberCount", 0)),
                "video_count": int(stats.get("videoCount", 0)),
                "avg_views": (round(sum(v["views"] for v in videos) / len(videos), 1)
                              if videos else 0),
                "best": ranked[0] if ranked else None,
                "worst": ranked[-1] if len(ranked) > 1 else None},
            "videos": ranked}


async def youtube_comments(limit=30):
    """Recent channel comments + which ones the assistant already replied to."""
    token = await fresh_token("youtube")
    acct = _account("youtube")
    if not token or not acct:
        return {"connected": False, "comments": []}
    replied = db.kv_get("replied_comment_ids") or []
    if isinstance(replied, str):
        try: replied = json.loads(replied)
        except Exception: replied = []
    log = db.kv_get("comment_reply_log") or []
    if isinstance(log, str):
        try: log = json.loads(log)
        except Exception: log = []
    reply_by_id = {x["comment_id"]: x["reply"] for x in log}
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://www.googleapis.com/youtube/v3/commentThreads",
                        params={"part": "snippet",
                                "allThreadsRelatedToChannelId": acct["account_id"],
                                "maxResults": limit, "order": "time"},
                        headers={"Authorization": f"Bearer {token}"})
        if r.status_code == 403:
            return {"connected": True, "comments": [],
                    "error": "Comments padhne ki permission nahi hai - channel "
                             "disconnect karke dobara connect karo (force-ssl)."}
        r.raise_for_status()
        out = []
        for item in r.json().get("items", []):
            sn = item["snippet"]; top = sn["topLevelComment"]["snippet"]
            cid = sn["topLevelComment"]["id"]
            out.append({"id": cid, "author": top.get("authorDisplayName", ""),
                        "text": top.get("textOriginal", ""),
                        "likes": top.get("likeCount", 0),
                        "published_at": top.get("publishedAt", ""),
                        "video_id": sn.get("videoId"),
                        "replies": sn.get("totalReplyCount", 0),
                        "assistant_replied": cid in replied,
                        "assistant_reply": reply_by_id.get(cid)})
    return {"connected": True, "comments": out,
            "replied_total": len(replied)}

async def instagram_analytics(account="instagram"):
    token = await fresh_token(account)
    acct = _account(account)
    if not token or not acct:
        return {"connected": False,
                "note": "Instagram connected nahi hai. Account Connections se connect karo."}
    async with httpx.AsyncClient(timeout=60) as c:
        ig_id = acct.get("account_id")
        me = await c.get(f"https://graph.facebook.com/v27.0/{ig_id}",
                         params={"fields": "username,media_count,"
                                           "followers_count,follows_count",
                                 "access_token": token})
        if me.status_code != 200:
            return {"connected": True, "error": f"Instagram API {me.status_code}: {me.text[:200]}"}
        media = await c.get(f"https://graph.facebook.com/v27.0/{ig_id}/media",
                            params={"fields": "id,caption,media_type,permalink,"
                                              "timestamp,like_count,comments_count",
                                    "limit": 25, "access_token": token})
        posts = media.json().get("data", []) if media.status_code == 200 else []
    posts.sort(key=lambda x: (x.get("like_count") or 0), reverse=True)
    return {"connected": True, "profile": me.json(), "posts": posts}

async def instagram_list_posts(account="instagram"):
    token = await fresh_token(account); acct = _account(account)
    if not token or not acct: return {"connected": False}
    ig_id = acct.get("account_id"); posts = []; url = f"https://graph.facebook.com/v27.0/{ig_id}/media"
    params = {"fields": "id,caption,media_type,permalink,timestamp", "limit": 50, "access_token": token}
    async with httpx.AsyncClient(timeout=60) as c:
        me = await c.get(f"https://graph.facebook.com/v27.0/{ig_id}", params={"fields": "username,media_count", "access_token": token})
        profile = me.json() if me.status_code == 200 else {"error": me.text[:200]}
        while url:
            r = await c.get(url, params=params); params = None
            if r.status_code != 200: return {"connected": True, "profile": profile, "error": r.text[:300], "posts": posts}
            j = r.json(); posts += j.get("data", []); url = (j.get("paging") or {}).get("next")
    return {"connected": True, "profile": profile, "posts": posts}

async def instagram_delete_old(keep_from_date):
    """Delete IG posts with IST date < keep_from_date. Verify username first."""
    info = await instagram_list_posts()
    if not info.get("connected"): return {"ok": False, "error": "instagram not connected"}
    username = (info.get("profile") or {}).get("username", "")
    if username != "nuvoro_files":
        return {"ok": False, "error": f"account guard: username is {username}, not nuvoro_files", "posts": info.get("posts", [])}
    token = await fresh_token("instagram")
    kept, deleted, failed = [], [], []
    async with httpx.AsyncClient(timeout=60) as c:
        for p in info.get("posts", []):
            try:
                d = datetime.datetime.fromisoformat(str(p.get("timestamp", "")).replace("Z", "+00:00"))
                ist = (d + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
            except Exception:
                ist = ""
            if ist >= keep_from_date:
                kept.append({**p, "ist_date": ist}); continue
            r = await c.delete(f"https://graph.facebook.com/v27.0/{p['id']}", params={"access_token": token})
            if r.status_code == 200 and r.json().get("success", True):
                deleted.append({**p, "ist_date": ist})
            else:
                failed.append({**p, "ist_date": ist, "error": r.text[:300]})
    db.log("info", "instagram", f"delete-old keep>={keep_from_date}: deleted={len(deleted)} kept={len(kept)} failed={len(failed)}")
    return {"ok": not failed, "username": username, "deleted": deleted, "kept": kept, "failed": failed,
            "deleted_count": len(deleted), "kept_count": len(kept), "failed_count": len(failed)}

async def youtube_delete_video(video_id, account="youtube"):
    token = await fresh_token(account)
    if not token: return {"ok": False, "error": "youtube not connected"}
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.delete("https://www.googleapis.com/youtube/v3/videos",
                           params={"id": video_id}, headers={"Authorization": f"Bearer {token}"})
    return {"ok": r.status_code in (200, 204), "status": r.status_code, "error": r.text[:300] if r.status_code not in (200, 204) else ""}

async def instagram_delete_post(media_id, account="instagram"):
    """Delete ONE IG post by id. Meta may refuse without
    instagram_manage_contents permission - error returned clearly."""
    token = await fresh_token(account)
    if not token: return {"ok": False, "error": "instagram not connected"}
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.delete(f"https://graph.facebook.com/v27.0/{media_id}",
                           params={"access_token": token})
    ok = r.status_code == 200 and r.json().get("success", True)
    return {"ok": bool(ok), "status": r.status_code,
            "error": "" if ok else r.text[:300],
            "note": "" if ok else "Permission nahi mili to Instagram app se delete karo, ya Accounts me reconnect karke delete permission do."}
