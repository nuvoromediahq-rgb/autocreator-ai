"""Local template script generator (Hindi/English). No paid API.
If the user later sets their own LLM_API_KEY they can extend generate() - never required."""
from . import db
import json

def generate(title, language="hi", fmt="short", summary=""):
    topic = title.replace("Trending now: ", "").replace(" - what happened?", "")
    if language == "hi":
        hook = f"Ruko! {topic} ke baare mein ye baat aapko hairaan kar degi."
        beats = [
            ("Hook shot: bold text, fast zoom", hook),
            ("Visual: topic ki simple animation", f"Aaj hum samjhenge: {topic}. {summary[:160]}"),
            ("Visual: 3 key points ek-ek karke", "Pehli baat, iske peeche ek simple science hai. Dusri baat, zyadaatar log isse galat samajhte hain. Teesri baat sabse interesting hai."),
            ("Visual: example / kahani", "Ek chhota sa example lete hain, taaki ye baat hamesha yaad rahe."),
            ("Visual: recap + subscribe prompt", "Toh ye thi aaj ki kahani. Aisi aur videos ke liye follow karo, aur comment mein batao agla topic kya ho!"),
        ]
    else:
        hook = f"Stop scrolling! This fact about {topic} will surprise you."
        beats = [
            ("Hook shot: bold text, fast zoom", hook),
            ("Visual: simple animation of the topic", f"Today we explore: {topic}. {summary[:160]}"),
            ("Visual: 3 key points, one by one", "First, there is simple science behind it. Second, most people get it wrong. Third is the most interesting part."),
            ("Visual: a short example story", "Here is a small example so you remember this forever."),
            ("Visual: recap + follow prompt", "That was today's story. Follow for more, and comment what topic we should cover next!"),
        ]
    if fmt == "long":  # stretch into documentary chapters
        beats = beats[:2] + [("Visual: chapter - history", beats[2][1]),
                             ("Visual: chapter - how it works", beats[3][1]),
                             ("Visual: chapter - why it matters", beats[2][1])] + beats[4:]
    per = 6 if fmt != "long" else 45
    scenes = [{"n": i+1, "visual": v, "narration": n, "duration_sec": per} for i, (v, n) in enumerate(beats)]
    full = " ".join(n for _, n in beats)
    sid = db.execute("INSERT INTO scripts(idea_id,title,language,format,hook,scenes_json,full_text,created_at) VALUES(NULL,?,?,?,?,?,?,?)",
                     (title, language, fmt, hook, json.dumps(scenes, ensure_ascii=False), full, db.now()))
    db.log("info", "script", f"Script #{sid} generated locally ({language}/{fmt}): {title}")
    return {"id": sid, "title": title, "language": language, "format": fmt, "hook": hook,
            "scenes": scenes, "full_text": full, "generator": "local-template (no paid API)"}
