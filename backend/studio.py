"""Thumbnail Studio, SEO Studio, SRT export, Viral Analysis, Automation
Agent data. Real data only: analytics from connected accounts, no invented
CTR/retention (those need YouTube Analytics API scope, not connected)."""
import os, json, math, random
from . import db
from .documentary import OUT, _font, _gradient, _lerp, _wrap, PALETTES, zero_token

def _ts(sec):
    sec = max(0.0, sec)
    h, m, s = int(sec // 3600), int(sec % 3600 // 60), sec % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"

def make_srt(topic, scene_durs):
    subs = topic.get("subs") or []
    out, acc = [], 0.0
    for i, line in enumerate(topic["lines"]):
        dur = scene_durs[i] if i < len(scene_durs) else 5.0
        text = subs[i] if i < len(subs) and subs[i] else line
        out.append(f"{i+1}\n{_ts(acc)} --> {_ts(acc+dur)}\n{text}\n")
        acc += dur
    return "\n".join(out)

def build_seo(topic, scene_durs):
    title = (topic["title"] + " 😱 #Shorts")[:100]
    chapters, acc = [], 0.0
    labels = ["The Hook", "The Beginning", "The Evidence", "The Numbers",
              "The Timeline", "The Turning Point", "The Mystery", "The Truth"]
    for i, dur in enumerate(scene_durs or [5] * len(topic["lines"])):
        if i % max(1, len(topic["lines"]) // 6 or 1) == 0 or i == 0:
            mm, ss = int(acc // 60), int(acc % 60)
            chapters.append(f"{mm:02d}:{ss:02d} {labels[min(i, len(labels)-1)]}")
        acc += dur
    hashtags = "#Shorts #UnsolvedMystery #TrueStory #Documentary #HistoryMystery #TheBlueprintFiles"
    sources = topic.get("sources") or ["Original script; public-domain historical facts"]
    desc = (topic["lines"][0] + "\n\n" + " ".join(topic["lines"][1:4]) +
            "\n\n⏱ Chapters:\n" + "\n".join(chapters[:8]) +
            "\n\nNew mystery documentary every day on The Blueprint Files 🔔\n" +
            hashtags + "\n\nSources: " + "; ".join(sources))
    return {"title": title, "description": desc, "hashtags": hashtags,
            "tags": topic.get("tags", "documentary") + ",shorts,viral shorts,unsolved mystery",
            "chapters": chapters[:8],
            "pinned_comment": "Tumhe kya lagta hai — asal sach kya tha? 👇 Apna theory comment karo, best theory agli video me!",
            "sources": sources, "topic": topic["title"]}

def make_thumbnails(title, stamp=""):
    """3 variations, 1280x720, colorful, bold readable title."""
    from PIL import Image, ImageDraw
    os.makedirs(OUT, exist_ok=True)
    files = []
    words = title.replace("😱", "").strip()
    for v in range(3):
        top, bottom, accent, accent2 = PALETTES[(v * 3 + 1) % len(PALETTES)]
        # horizontal gradient
        img = Image.new("RGB", (1280, 720))
        d = ImageDraw.Draw(img, "RGBA")
        for x in range(1280):
            d.line([(x, 0), (x, 720)], fill=_lerp(top, bottom, x / 1280))
        rnd = random.Random(v * 17 + 3)
        for k in range(9):
            cx, cy, r = rnd.randint(0, 1280), rnd.randint(0, 720), rnd.randint(50, 190)
            d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=accent + (36,))
        if v == 1:  # big question mark right
            d.ellipse([880, 150, 1220, 490], fill=(255, 255, 255))
            d.ellipse([880, 150, 1220, 490], outline=accent, width=14)
            d.text((1050, 320), "?", font=_font(300), fill=(190, 24, 60), anchor="mm")
        elif v == 2:  # stamp
            st = (stamp or "UNTOLD")[:16]
            d.rounded_rectangle([790, 250, 1230, 410], 26, outline=(255, 255, 255), width=10)
            d.text((1010, 330), st, font=_font(56), fill=(255, 255, 255), anchor="mm")
        else:  # rising chart bars
            for j, h in enumerate([140, 230, 190, 330, 450]):
                x = 830 + j * 86
                d.rounded_rectangle([x, 640-h, x+62, 640], 12,
                                    fill=[(255,214,64),(45,212,191),(255,255,255),(236,72,153),(220,38,38)][j])
        max_w = 760 if v else 1180
        lines = _wrap(d, words.upper(), _font(76), max_w)[:4]
        y = 120
        for ln in lines:
            d.text((64, y+5), ln, font=_font(76), fill=(20, 10, 40))
            d.text((60, y), ln, font=_font(76), fill=(255, 255, 255))
            y += 92
        d.rounded_rectangle([60, 620, 520, 680], 16, fill=(15, 23, 60, 220))
        d.text((82, 634), "THE BLUEPRINT FILES", font=_font(34), fill=accent)
        path = os.path.join(OUT, f"thumbvar{v+1}.jpg")
        img.save(path, quality=90)
        files.append(f"/output/thumbvar{v+1}.jpg")
    prev = {}
    try:
        prev = json.loads(db.kv_get("documentary_thumbs") or "{}")
    except Exception:
        pass
    return {"title": title, "files": files, "selected": prev.get("selected", 0),
            "size": "1280x720"}

async def viral_analysis():
    from . import autopilot
    async def safe(coro):
        try: return await coro
        except Exception as e: return {"connected": False, "error": str(e)[:250]}
    yt = await safe(autopilot.youtube_analytics())
    ig = await safe(autopilot.instagram_analytics())
    videos = (yt or {}).get("videos") or []
    issues, per_video = [], []
    avg_views = (yt.get("summary") or {}).get("avg_views", 0) if yt else 0
    for v in videos[:12]:
        views, likes, comments = v.get("views", 0), v.get("likes", 0), v.get("comments", 0)
        probs = []
        if v.get("privacy") == "private":
            probs.append("Private hai — views aayenge hi nahi. Google verification ke baad public hogi.")
        if views < max(10, avg_views * 0.5):
            probs.append("Views average se kam: hook/title/topic kamzor ho sakta hai.")
        if views >= 50 and likes / max(views, 1) < 0.02:
            probs.append("Like-rate kam: ending payoff ya emotion kamzor.")
        if views >= 50 and comments == 0:
            probs.append("Comments zero: pinned question/CTA nahi gaya.")
        if len(v.get("title", "")) > 70:
            probs.append("Title lamba hai: 50 akshar ke andar curiosity rakho.")
        if not probs:
            probs.append("Numbers theek hain; isi format ko repeat karo.")
        per_video.append({"title": v.get("title"), "url": v.get("url"), "views": views,
                          "likes": likes, "comments": comments, "privacy": v.get("privacy"),
                          "problems": probs})
    if videos and avg_views < 50:
        issues.append({"issue": "Overall views kam hain",
                       "evidence": f"Avg {avg_views} views/video, {len(videos)} videos (asli data)",
                       "solution": "Hook pehle 2 second me, mystery topic, roz consistency, thumbnail bada text."})
    if any(v.get("privacy") == "private" for v in videos):
        issues.append({"issue": "Kuch videos private hain",
                       "evidence": "YouTube analytics privacy field",
                       "solution": "Google OAuth verification + YouTube API audit complete karo."})
    # alt title/hook: Gemini unless zero-token
    alt = {"title": "Nobody Knows Why This Happened 😱 #Shorts",
           "hook": "This should have been impossible... but it happened.",
           "source": "template"}
    if not zero_token():
        from . import gemini
        if gemini.configured() and videos:
            raw = await gemini.generate(
                "Given these documentary video titles and views: " +
                json.dumps([{"t": v.get("title"), "views": v.get("views")} for v in videos[:6]]) +
                ' Reply ONLY JSON {"title":"better curiosity title","hook":"stronger first line"}')
            if raw:
                try:
                    d = json.loads(raw[raw.index("{"):raw.rindex("}")+1])
                    alt = {"title": str(d.get("title"))[:100], "hook": str(d.get("hook"))[:160],
                           "source": "Gemini"}
                except Exception:
                    pass
    return {"youtube_connected": bool(yt and yt.get("connected")),
            "instagram_connected": bool(ig and ig.get("connected")),
            "summary": (yt or {}).get("summary"), "videos": per_video,
            "issues": issues, "alt": alt,
            "unavailable": "CTR, impressions, retention, watch-time, traffic sources: "
                           "YouTube Analytics API scope connected nahi hai, isliye ye "
                           "numbers dikhaye nahi ja rahe (invent nahi karte).",
            "suggestions": [
                "Hook: pehli line me contradiction/sawal, intro kabhi nahi",
                "Thumbnail: 3-4 shabd, bada object/chehra, high contrast",
                "Retention: har 2-3s cut + motion, beech me twist beat",
                "Topic: mystery/history jo IG par viral chal raha ho",
                "Pinned comment me sawal poochho taaki comments aayein",
                "Roz 9/1/5/9 IST consistency; ek din miss = algorithm thanda"]}

def agent_status():
    from . import documentary
    logs = [l for l in db.rows(
        "SELECT * FROM automation_logs ORDER BY id DESC LIMIT 60")
        if l.get("task") in ("documentary", "publish", "scheduler")]
    queue = db.rows("SELECT id,platform,title,status,attempts,last_error,scheduled_at "
                    "FROM scheduled_posts ORDER BY id DESC LIMIT 20")
    return {"documentary": documentary.status(),
            "settings": {k: db.get_setting(k, d) for k, d in [
                ("documentary_automation", "1"), ("manual_approval", "0"),
                ("zero_token_mode", "0"), ("documentary_daily_limit", "4"),
                ("youtube_privacy", "public")]},
            "task_history": logs[:25], "queue": queue,
            "errors": [l for l in logs if l.get("level") == "error"][:10],
            "grouping_note": "25 requested sections ko functional panels me group kiya hai: "
                "Documentary Studio (Generator+Research+Script+Storyboard+Animation+Character+VFX+"
                "Motion+Voice+Subtitle+Sound+Editor), Thumbnail Studio, SEO Studio, "
                "Viral Analysis (+Improvement), Automation Agent (Calendar+Publisher+Settings), "
                "Usage Monitor, Overall Report (Analytics), Viral Lab, Accounts. "
                "Khaali dummy pages nahi banaye."}
