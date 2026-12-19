"""Free research: public RSS + Wikipedia REST. No API keys. Fails gracefully offline."""
import urllib.request, xml.etree.ElementTree as ET, json
from . import db

UA = {"User-Agent": "AutoCreatorAI/1.0 (open-source research bot)"}
SEED = [
 ("Why the sky is blue - explained in 60 seconds","education"),
 ("5 facts about the human brain you never knew","facts"),
 ("How money actually works - a tiny documentary","documentary"),
 ("The story of the first computer programmer","storytelling"),
 ("Why do we dream? Science answers","education"),
 ("10-second history of the internet","documentary"),
]

def _get(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

def google_trends(geo="IN"):
    out = []
    data = _get(f"https://trends.google.com/trending/rss?geo={geo}")
    root = ET.fromstring(data)
    for item in root.iter("item"):
        t = item.findtext("title"); link = item.findtext("link") or "https://trends.google.com"
        if t: out.append((f"Trending now: {t} - what happened?", "trending", f"People are searching for '{t}' right now.", link, "Google Trends RSS"))
    return out[:10]

def wikipedia_random():
    out = []
    for _ in range(6):
        d = json.loads(_get("https://en.wikipedia.org/api/rest_v1/page/random/summary"))
        title = d.get("title"); extract = (d.get("extract") or "")[:300]
        url = d.get("content_urls", {}).get("desktop", {}).get("page", "")
        if title: out.append((f"The untold story of {title}", "documentary", extract, url, "Wikipedia"))
    return out

def run_research():
    db.init(); added = 0; sources_ok = []
    found = []
    for name, fn in [("Google Trends", google_trends), ("Wikipedia", wikipedia_random)]:
        try:
            items = fn(); found += items; sources_ok.append(name)
            db.log("info", "research", f"{name}: {len(items)} topics fetched")
        except Exception as e:
            db.log("error", "research", f"{name} fetch failed (offline?): {e}")
    if not found:
        db.log("warn", "research", "No network sources reachable; adding clearly-labelled local seed ideas")
        found = [(t, c, "Local seed idea (no network). Verify facts before publishing.", "", "local-seed") for t, c in SEED]
    for title, cat, summary, url, src in found:
        for platform in ("youtube", "instagram"):
            if db.add_idea(title, platform, cat, summary, url, src, score=1.0): added += 1
    db.log("info", "research", f"Research done: {added} new ideas stored (duplicates skipped), sources ok: {sources_ok or 'none'}")
    return {"added": added, "sources_ok": sources_ok, "fetched": len(found)}

if __name__ == "__main__":
    print(run_research())
