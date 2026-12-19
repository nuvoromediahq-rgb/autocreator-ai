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

def make_seo(title, summary="", language="hi", niche="", fmt="short"):
    topic = title.replace("Trending now: ", "").replace(" - what happened?", "").strip()
    kw = keywords(topic, summary, niche)
    tag = " #Shorts" if fmt in ("short", "reel") else ""
    seo_title = (f"{topic} 😲{tag}" if language == "hi" else f"{topic} 😲{tag}")[:100]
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
