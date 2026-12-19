"""SEO pack generator: title, description, tags, hashtags. Local, no paid API."""
import re

STOP = set("the a an and or of to in is are was were what why how when where who "
           "this that with for from you your about into over under - what happened "
           "trending now untold story explained seconds facts".split())

def keywords(title, summary="", niche="", limit=12):
    words = re.findall(r"[A-Za-z][A-Za-z0-9]{2,}", f"{title} {niche} {summary}")
    seen, out = set(), []
    for w in words:
        lw = w.lower()
        if lw in STOP or lw in seen: continue
        seen.add(lw); out.append(lw)
        if len(out) >= limit: break
    return out

ACRONYMS = set("nda rrb ntpc ssc upsc ias ips jee neet gate ctet ibps sbi "
               "rbi cbse icse gta ai ipl bcci isro nasa pdf otp kyc".split())

def _pretty_topic(topic):
    """Raw trend phrases arrive all-lowercase ('nda', 'rrb ntpc ... link').
    Title-case those, keeping known acronyms uppercase. Topics that
    already have casing (facts/documentary titles) are left untouched."""
    if topic != topic.lower():
        return topic
    out = []
    for w in topic.split():
        if w in ACRONYMS or (w.isalpha() and len(w) <= 5
                             and not set(w) & set("aeiouy")):
            out.append(w.upper())
        else:
            out.append(w.capitalize())
    return " ".join(out)

ADMIN_WORDS = ("admit card", "result", "login", "download", "link",
               "apply", "vacancy", "syllabus", "answer key", "cut off")

def _seo_title(topic, language, fmt):
    tag = " #Shorts" if fmt in ("short", "reel") else ""
    pretty = _pretty_topic(topic)
    words = topic.split()
    # A bare trend phrase is not a title; give it a clear hook.
    # Full-sentence topics (facts/education seeds) already read as titles.
    if (language == "hi" and len(words) <= 7 and "?" not in topic
            and topic == topic.lower()):
        hook = ("पूरी जानकारी" if any(a in topic.lower() for a in ADMIN_WORDS)
                else "आखिर मामला क्या है?")
        return f"{pretty} — {hook} 😲{tag}"[:100]
    return f"{pretty} 😲{tag}"[:100]

def make_seo(title, summary="", language="hi", niche="", fmt="short"):
    topic = title.replace("Trending now: ", "").replace(" - what happened?", "").strip()
    kw = keywords(topic, summary, niche)
    seo_title = _seo_title(topic, language, fmt)
    hashtags = ["#shorts", "#viral", "#facts", "#hindi"] if language == "hi" else \
               ["#shorts", "#viral", "#facts", "#learnontiktok"]
    hashtags += ["#" + k.replace(" ", "") for k in kw[:4]]
    if language == "hi":
        desc = (f"{topic} — is video me aasan bhasha me samjhaya gaya hai.\n\n"
                f"{summary[:300]}\n\n"
                "Roz aisi hi interesting videos ke liye channel ko subscribe karo 🔔\n"
                "Comment me batao, agla topic kya ho?\n\n" + " ".join(hashtags))
    else:
        desc = (f"{topic} — explained simply in this video.\n\n{summary[:300]}\n\n"
                "Subscribe for daily interesting videos 🔔\n"
                "Comment what topic we should cover next!\n\n" + " ".join(hashtags))
    tags = kw + (["hindi facts", "interesting facts", "shorts", "viral shorts"]
                 if language == "hi" else ["interesting facts", "shorts", "viral shorts"])
    # YouTube tags limit ~500 chars total
    clean, total = [], 0
    for t in tags:
        if total + len(t) + 1 > 480: break
        clean.append(t); total += len(t) + 1
    return {"title": seo_title, "description": desc[:4900], "tags": clean,
            "hashtags": hashtags, "keywords": kw}
