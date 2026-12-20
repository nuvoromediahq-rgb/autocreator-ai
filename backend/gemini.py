"""Gemini chat via Google AI Studio API key (GEMINI_API_KEY env only).
Note: a Gemini app subscription is separate from an API key; the key is
created free at aistudio.google.com/apikey and stored only in hosting env."""
import os
import httpx

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACKS = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-2.0-flash"]

def configured():
    return bool(os.environ.get("GEMINI_API_KEY"))

async def chat(message, history=None):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return {"configured": False,
                "reply": "Gemini abhi connected nahi hai. aistudio.google.com/apikey "
                         "se API key banao aur Render Environment me GEMINI_API_KEY "
                         "naam se daal do (chat me kabhi mat bhejna)."}
    contents = []
    for h in (history or [])[-10:]:
        contents.append({"role": "user" if h.get("role") == "user" else "model",
                         "parts": [{"text": str(h.get("text", ""))[:4000]}]})
    contents.append({"role": "user", "parts": [{"text": message[:8000]}]})
    async with httpx.AsyncClient(timeout=90) as c:
        last = None
        for model in [MODEL] + [m for m in FALLBACKS if m != MODEL]:
            url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
                   f"{model}:generateContent")
            r = await c.post(url, params={"key": key},
                             json={"contents": contents,
                                   "systemInstruction": {"parts": [{"text":
                                       "Tum AutoCreator AI ke andar Gemini assistant ho. "
                                       "User Hindi/Hinglish me baat karta hai, usi me jawab do. "
                                       "Video ideas, scripts, SEO, captions me madad karo."}]}})
            if r.status_code == 200:
                data = r.json()
                try:
                    text = "".join(p.get("text", "") for p in
                                   data["candidates"][0]["content"]["parts"])
                except Exception:
                    text = "Gemini ne khaali jawab diya, dobara try karo."
                return {"configured": True, "reply": text, "model": model}
            last = r
            if r.status_code != 404:
                break
    return {"configured": True,
            "reply": f"Gemini error {last.status_code}: {last.text[:300]}"}


async def generate(prompt, system="You are a documentary script writer. Reply only as asked."):
    """Raw text generation for documentary scripts/translation. Returns
    text or None (no key / error). Key only from env."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    body = {"contents": [{"role": "user", "parts": [{"text": prompt[:12000]}]}],
            "systemInstruction": {"parts": [{"text": system}]},
            "generationConfig": {"temperature": 0.8, "maxOutputTokens": 4096}}
    try:
        async with httpx.AsyncClient(timeout=90) as c:
            for model in [MODEL] + [m for m in FALLBACKS if m != MODEL]:
                r = await c.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    params={"key": key}, json=body)
                if r.status_code == 200:
                    data = r.json()
                    return "".join(pt.get("text", "") for pt in
                                   data["candidates"][0]["content"]["parts"]).strip()
                if r.status_code != 404:
                    return None
    except Exception:
        return None
    return None
