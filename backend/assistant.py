"""In-app AI assistant: chat commands that actually run the pipeline.
Rule-based (free, no API token needed) - understands Hindi/Hinglish/English
commands like "video banao", "research karo", "status batao".
Honest scope: this is the app's built-in assistant, not an external LLM."""
import asyncio, re
from . import db, research, script_gen, seo, autopilot, drive, documentary, studio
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
        "• \"Drive list\" - Drive me kya-kya hai bataunga\n"
        "• \"Reference jaisi video banao: <topic>\" - Drive wali reference video ki style (pace/colors) me nayi video")

async def _make_video(topic=None, style=None):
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
    if style and style.get("avg_shot_sec"):
        pace = min(6.0, max(2.5, float(style["avg_shot_sec"])))
        for sc in script["scenes"]:
            sc["duration_sec"] = pace
    video = await asyncio.to_thread(video_mod.render_video, script, fmt, lang, True, None, style)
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
        if "instagram.com" in low or "youtu.be" in low or "youtube.com" in low:
            return {"reply": ("Link mil gaya partner 🔗 Ek sach baat: Instagram/YouTube "
                              "link se video direct download karna unke rules ke khilaf hai, "
                              "isliye main link se copy nahi kar sakta.\n\n"
                              "Lekin style bilkul waisi bana sakta hoon, free me:\n"
                              "1. Wo reel apne phone me download karo\n"
                              "2. Google Drive me naam \"reference\" rakh kar upload karo\n"
                              "3. Yahan bolo: \"Reference jaisi video banao: <apna topic>\"\n\n"
                              "Main reference ki editing style analyze karunga - kitni der me "
                              "scene cut hota hai, colors, format - aur usi style me tumhare "
                              "topic par nayi original video bana kar post kar dunga.")}
        if "reference" in low:
            listing = await drive.list_files()
            if not listing.get("connected"):
                return {"reply": "Pehle Google Drive connect karo, phir reference video wahan daalo."}
            if listing.get("error"):
                return {"reply": "Drive connected hai lekin " + listing["error"]}
            vids = [f for f in listing.get("files", []) if f["kind"] == "video"]
            ref = next((f for f in vids if "reference" in f["name"].lower()
                        or "ref" in f["name"].lower()), vids[0] if vids else None)
            if not ref:
                return {"reply": ("Drive me koi reference video nahi mili. Reel download karke "
                                  "Drive me \"reference\" naam se upload karo, phir bolo.")}
            import os, tempfile
            dest = os.path.join(tempfile.gettempdir(), "ac_reference.mp4")
            await drive._download(ref["id"], dest)
            style = await asyncio.to_thread(video_mod.reference_style, dest)
            topic = None
            mm = re.search(r"[:\-]\s*(.+)$", m)
            if mm and len(mm.group(1).strip()) > 3:
                topic = mm.group(1).strip()
            head = (f"Reference analyze ho gayi 🎬 \"{ref['name']}\": {style['duration_sec']}s, "
                    f"{style['cuts']} cuts, har scene ~{style['avg_shot_sec']}s, "
                    f"colors {', '.join(style['colors'][:3])}. Usi style me bana raha hoon...\n")
            return {"reply": head + await _make_video(topic, style=style)}
        if "documentary" in low and any(w in low for w in ["banao","bana","create","make"]):
            topic = ""
            mm = re.search(r"(?:documentary)\s*(?:banao|bana|create|make)?\s*[:\-]?\s*(.+)", m, re.I)
            if mm and len(mm.group(1).strip()) > 3: topic = mm.group(1).strip()
            if documentary.status()["running"]:
                return {"reply": "Documentary already ban rahi hai partner, thoda wait karo."}
            asyncio.create_task(documentary.generate_and_publish(
                "test", topic_text=topic[:200],
                voice=db.get_setting("documentary_voice","aria")))
            return {"reply": "🎬 Documentary server par ban rahi hai" +
                    (f" topic: {topic}" if topic else " (auto mystery topic)") +
                    ". Testing Video / Video Library me preview dikhega."}
        if "voice" in low and any(w in low for w in ["preview","sunao","sunna","test"]):
            cat = ", ".join(v["name"] for v in documentary.VOICE_CATALOG)
            return {"reply": f"🎙 Voice Studio me har voice ka PLAY button hai, wahi asal awaaz sun sakte ho. Voices: {cat}"}
        if "thumbnail" in low:
            seo_pack = documentary._kv_json("documentary_seo") or {}
            title = seo_pack.get("topic") or "The Untold Mystery"
            thumbs = await asyncio.to_thread(studio.make_thumbnails, title[:90], "")
            db.kv_set("documentary_thumbs", __import__("json").dumps(thumbs))
            return {"reply": f"🖼 3 thumbnail variations ban gaye: {title}. Thumbnail Studio me dekho aur chuno."}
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
