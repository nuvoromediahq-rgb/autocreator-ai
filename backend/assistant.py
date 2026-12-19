"""In-app AI assistant: chat commands that actually run the pipeline.
Rule-based (free, no API token needed) - understands Hindi/Hinglish/English
commands like "video banao", "research karo", "status batao".
Honest scope: this is the app's built-in assistant, not an external LLM."""
import asyncio, re
from . import db, research, script_gen, seo, autopilot, drive
from . import video as video_mod
from .oauth import _account
from .publish import schedule, run_queue
import datetime

HELP = ("Main AutoCreator ka assistant hoon 🤖 Tum mujhe ye bol sakte ho:\n"
        "• \"Video banao\" - trending topic par video bana kar publish karunga\n"
        "• \"Video banao: <topic>\" - apne topic par video\n"
        "• \"Research karo\" - naye trending ideas launga\n"
        "• \"Status batao\" - channel + autopilot ki halat\n"
        "• \"Comments reply karo\" - naye comments ka jawab dunga\n"
        "• \"Analytics\" - channel ke views/subscribers\n"
        "• \"Drive se video uthao\" - Drive ki nayi video/PDF edit karke post karunga\n"
        "• \"Drive list\" - Drive me kya-kya hai bataunga")

async def _make_video(topic=None):
    lang = autopilot.setting("autopilot_language")
    fmt = autopilot.setting("autopilot_format")
    summary = ""
    if not topic:
        await asyncio.to_thread(research.run_research)
        idea, used = autopilot._pick_idea()
        if not idea:
            return "Abhi koi idea nahi mila. Pehle \"Research karo\" bolo."
        topic, summary = idea["title"], idea.get("summary") or ""
    script = script_gen.generate(topic, lang, fmt, summary)
    video = await asyncio.to_thread(video_mod.render_video, script, fmt, lang, True)
    pack = seo.make_seo(topic, summary, lang,
                        autopilot.setting("autopilot_niche"), fmt)
    when = (datetime.datetime.now(datetime.timezone.utc)
            - datetime.timedelta(minutes=1)).isoformat()
    schedule(video["id"], "youtube", pack["title"], pack["description"],
             when, tags=",".join(pack["tags"]))
    results = await run_queue()
    pub = [r for r in results if r.get("result") == "published"]
    if pub:
        return (f"Ho gaya partner! 🎉 Video publish ho gayi:\n{pack['title']}\n"
                f"{pub[0].get('url', '')}\nTags: {', '.join(pack['tags'][:6])}")
    return (f"Video ban gayi hai: {pack['title']}\n"
            f"Publish queue me hai ({results}). Channel connected hai to "
            "thodi der me upload ho jayegi.")

async def chat(message):
    m = (message or "").strip()
    low = m.lower()
    try:
        if any(w in low for w in ["video banao", "video bana", "make video",
                                  "create video", "upload karo", "publish karo"]):
            topic = None
            mm = re.search(r"(?:video banao|video bana|make video|create video)"
                           r"\s*[:\-]?\s*(.+)", m, re.I)
            if mm and len(mm.group(1).strip()) > 3:
                topic = mm.group(1).strip()
            return {"reply": await _make_video(topic)}
        if "drive" in low:
            listing = await drive.list_files()
            if not listing.get("connected"):
                return {"reply": "Google Drive connected nahi hai partner. "
                                 "Google Drive section me jaakar pehle connect karo."}
            if listing.get("error"):
                return {"reply": "Drive connected hai lekin " + listing["error"]}
            files = listing.get("files", [])
            if any(w in low for w in ["list", "kya hai", "dikhao", "batao kya"]):
                if not files:
                    return {"reply": "Drive me abhi koi video/PDF nahi hai. "
                                     "Video upload karke bolo: \"Drive se video uthao\""}
                lines = "\n".join(
                    f"• {f['name']} ({f['kind'].upper()}, {f['size_mb']} MB)"
                    f"{' ✅ processed' if f['processed'] else ''}" for f in files[:10])
                return {"reply": f"📁 Drive me {len(files)} file hain:\n{lines}"}
            fresh = [f for f in files if not f["processed"]]
            if not fresh:
                if not files:
                    return {"reply": "Drive me abhi koi video/PDF nahi hai partner. "
                                     "Pehle Drive me video upload karo, phir bolo "
                                     "\"Drive se video uthao\" - main edit karke post kar dunga."}
                return {"reply": "Drive ki saari files pehle hi process ho chuki hain ✅ "
                                 "Nayi video upload karke phir bolo."}
            f = fresh[0]
            r = await drive.process_file(f["id"], f["name"], f["mimeType"], publish=True)
            pub = [x for x in r.get("publish", []) if x.get("result") == "published"]
            if pub:
                return {"reply": (f"Ho gaya partner! 🎉 Drive se \"{f['name']}\" uthayi, "
                                  f"edit + subtitles + thumbnail + SEO karke publish kar di:\n"
                                  f"{r['seo_title']}\n{pub[0].get('url', '')}")}
            return {"reply": (f"Drive wali file edit ho gayi: {r['seo_title']}\n"
                              "Publish queue me hai, channel connected hai to jald upload hogi.")}
        if "research" in low or "idea" in low or "trending" in low:
            out = await asyncio.to_thread(research.run_research)
            ideas = db.rows("SELECT title FROM ideas ORDER BY id DESC LIMIT 5")
            top = "\n".join(f"• {i['title']}" for i in ideas)
            return {"reply": f"Research ho gayi 🔍 {out}\nLatest ideas:\n{top}\n"
                             "Kisi par video chahiye to bolo: \"Video banao: <topic>\""}
        if "comment" in low:
            out = await autopilot.run_comment_replies()
            return {"reply": f"Comment replies: {out}"}
        if "analytics" in low or "views" in low or "subscriber" in low:
            a = await autopilot.youtube_analytics()
            if not a.get("connected"):
                return {"reply": "Channel connected nahi hai, analytics nahi mil sakta."}
            st = a["channel"]["statistics"]
            return {"reply": (f"📊 {a['channel']['name']}\n"
                              f"Subscribers: {st.get('subscriberCount', '?')}\n"
                              f"Total views: {st.get('viewCount', '?')}\n"
                              f"Videos: {st.get('videoCount', '?')}")}
        if any(w in low for w in ["status", "halat", "kya chal", "autopilot"]):
            st = autopilot.status()
            acct = _account("youtube")
            name = acct.get("account_name") if acct else None
            return {"reply": (f"🤖 Autopilot: {'ON' if st['enabled'] else 'OFF'} - "
                              f"roz {st['videos_per_day']} videos "
                              f"({', '.join(st['times_ist'])} IST)\n"
                              f"YouTube: {name or 'not connected'}\n"
                              f"Niche: {st['niche']} · Language: {st['language']} · "
                              f"Privacy: {st['youtube_privacy']}\n"
                              f"Database: {st['persistence']}")}
        if any(w in low for w in ["namaste", "hello", "hi", "hey", "kaise ho"]):
            return {"reply": "Namaste partner! 🙏\n" + HELP}
        return {"reply": HELP}
    except Exception as e:
        db.log("error", "assistant", str(e))
        return {"reply": f"Kuch gadbad ho gayi: {str(e)[:300]}"}
