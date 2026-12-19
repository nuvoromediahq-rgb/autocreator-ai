"""Local template script generator (Hindi/English). No paid API.
If the user later sets their own LLM_API_KEY they can extend generate() - never required."""
from . import db
import json

def generate(title, language="hi", fmt="short", summary=""):
    topic = title.replace("Trending now: ", "").replace(" - what happened?", "")
    # Master Animated Shorts style: strange hook in first seconds, rule of
    # three, wrong-way beat, calm turn, reveal, hard quotable closer, no CTA.
    if language == "hi":
        hook = f"{topic} bilkul ulta kaam karta hai, aur yahi iski sabse badi taakat hai."
        beats = [
            ("Frame 1: ajeeb cheez close-up, camera moving", hook),
            ("Visual: duniya ke andar ghuso", f"Socho, tum {topic} ke saamne khade ho. Sab kehte hain ye bekaar hai."),
            ("Visual: teen cheezein ek-ek karke", "Pehli cheez ajeeb lagti hai. Dusri cheez aur ajeeb. Teesri cheez dekh kar sab has padte hain."),
            ("Visual: galat disha me jaati kahani", "Lekin yahi woh pal hai jahan sab galti karte hain. Jo dikhta hai, wahi sach nahi hota."),
            ("Visual: raat, shant pal, turn", "Phir ek raat, chhupa hua raaz khulta hai. Asli kaam andar ho raha tha."),
            ("Visual: mechanism andar se dikhao", f"{summary[:150] if summary else 'Andar ek chhota sa niyam hai, jo poori kahani badal deta hai.'}"),
            ("Visual: payoff bada frame", "Isiliye jo cheez sabko bekaar lagi, wahi sabse kaam ki nikli."),
            ("Visual: hard stop, quotable closer", "Ajeeb dikhna, galat hona nahi hota."),
        ]
    else:
        hook = f"{topic} works completely backwards, and that is exactly its power."
        beats = [
            ("Frame 1: the strange thing, camera moving", hook),
            ("Visual: enter the world", f"Imagine standing in front of {topic}. Everyone says it is useless."),
            ("Visual: three objects, one by one", "The first part looks odd. The second looks odder. The third makes everyone laugh."),
            ("Visual: story moves the wrong way", "But this is where everyone goes wrong. What you see is not the truth."),
            ("Visual: one quiet night, the turn", "Then one night, the hidden secret opens. The real work was inside."),
            ("Visual: mechanism from inside", f"{summary[:150] if summary else 'Inside sits one small rule that changes the whole story.'}"),
            ("Visual: payoff, huge in frame", "So the thing everyone called useless was the most useful of all."),
            ("Visual: hard stop, quotable closer", "Looking strange is not being wrong."),
        ]
    if fmt == "long":  # stretch into documentary chapters
        beats = beats[:2] + [("Visual: chapter - history", beats[2][1]),
                             ("Visual: chapter - how it works", beats[3][1]),
                             ("Visual: chapter - why it matters", beats[2][1])] + beats[4:]
    per = 5 if fmt != "long" else 45
    scenes = [{"n": i+1, "visual": v, "narration": n, "duration_sec": per} for i, (v, n) in enumerate(beats)]
    full = " ".join(n for _, n in beats)
    sid = db.execute("INSERT INTO scripts(idea_id,title,language,format,hook,scenes_json,full_text,created_at) VALUES(NULL,?,?,?,?,?,?,?)",
                     (title, language, fmt, hook, json.dumps(scenes, ensure_ascii=False), full, db.now()))
    db.log("info", "script", f"Script #{sid} generated locally ({language}/{fmt}): {title}")
    return {"id": sid, "title": title, "language": language, "format": fmt, "hook": hook,
            "scenes": scenes, "full_text": full, "generator": "local-template (no paid API)"}
