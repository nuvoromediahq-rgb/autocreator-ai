"""Google AI Video Studio status + guarded Veo adapter.

Honesty rules:
- Gemini: real check = GEMINI_API_KEY env present (+ model name).
- Veo: paid video generation. Adapter code exists for the official Gemini
  API long-running video endpoint, but it is NEVER called unless BOTH
  veo_enabled setting == "1" (explicit user authorization for paid use)
  AND a key (VEO_API_KEY or GOOGLE_API_KEY) is present in env.
  Default veo_enabled=0, so no paid call can happen silently.
- Antigravity: Google's desktop IDE/agent dev tool. Not a video API,
  cannot be embedded in this website -> status "not connected (dev tool)".
- Google AI Pro: subscription entitlement cannot be verified from this
  server and does not itself grant API access -> "unverifiable".
- Subtitles: user rule - English voice => subtitles OFF by default.
"""
import json
import os

from . import db, gemini, crypto_util


def _usage():
    try:
        u = json.loads(db.kv_get("documentary_usage") or "{}")
    except Exception:
        u = {}
    return u


def veo_key_present():
    return bool(os.environ.get("VEO_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def veo_authorized():
    return db.get_setting("veo_enabled", "0") == "1"


def veo_available():
    """True only when paid use is explicitly authorized AND a key exists."""
    return veo_authorized() and veo_key_present()


KEY_FIELDS = {"meta_video": "META_VIDEO_API_KEY", "veo": "VEO_API_KEY",
              "gemini": "GEMINI_API_KEY", "gemini_omni": "GEMINI_OMNI_API_KEY"}


def _stored_key(field):
    try:
        cfg = json.loads(db.kv_get("provider_keys") or "{}")
        enc = cfg.get(field)
        return crypto_util.decrypt(enc) if enc else None
    except Exception:
        return None


def key_for(field):
    return os.environ.get(KEY_FIELDS[field]) or _stored_key(field)


def save_keys(data):
    """Save provider keys Fernet-encrypted in kv. Never returned."""
    try:
        cfg = json.loads(db.kv_get("provider_keys") or "{}")
    except Exception:
        cfg = {}
    for field in KEY_FIELDS:
        val = (data or {}).get(field)
        if val:
            cfg[field] = crypto_util.encrypt(str(val).strip())
    db.kv_set("provider_keys", json.dumps(cfg))
    return keys_status()


def keys_status():
    return {f: {"env": bool(os.environ.get(env)),
                "stored": bool(_stored_key(f)),
                "configured": bool(key_for(f)),
                "masked": "••••••••" if key_for(f) else None}
            for f, env in KEY_FIELDS.items()}


def _guarded(field, setting):
    return db.get_setting(setting, "0") == "1" and bool(key_for(field))


def providers_detail():
    return {
        "meta_muse_video": {
            "configured": bool(key_for("meta_video")),
            "available": _guarded("meta_video", "meta_video_enabled"),
            "note": "META_VIDEO_API_KEY env ya secure settings se. Default band; "
                    "meta_video_enabled=1 permission ke bina paid call nahi. "
                    + ("Key hai." if key_for("meta_video") else "Key nahi hai - not connected.")},
        "veo": {"configured": veo_key_present() or bool(key_for("veo")),
                "available": veo_available() or _guarded("veo", "veo_enabled"),
                "note": "Paid, guarded adapter; permission+key dono chahiye."},
        "gemini_omni": {
            "configured": bool(key_for("gemini_omni")),
            "available": _guarded("gemini_omni", "gemini_omni_enabled"),
            "note": "GEMINI_OMNI_API_KEY env/secure settings. Default band; "
                    + ("key hai." if key_for("gemini_omni") else "key nahi hai - not connected.")},
        "remotion_worker": {
            "configured": bool(os.environ.get("RENDER_WORKER_URL", "").strip()),
            "available": bool(os.environ.get("RENDER_WORKER_URL", "").strip()),
            "note": "Remotion free Render par install nahi (RAM/license). "
                    "Windows PC worker (repo worker/ folder, install.bat) chalakar "
                    "RENDER_WORKER_URL set karo."},
        "programmatic": {"configured": True, "available": True,
                         "note": "PIL+FFmpeg local engine, free fallback hamesha."},
    }


async def guarded_generate(provider, prompt):
    """All external video providers guarded: no key/permission = no call."""
    conf = providers_detail().get(provider)
    if not conf:
        return {"ok": False, "error": "Unknown provider"}
    if not conf["available"]:
        return {"ok": False, "error": f"{provider} available nahi hai "
                                      "(key/permission nahi) - paid call nahi hui, "
                                      "programmatic fallback chalega"}
    if provider == "veo":
        return await veo_generate(prompt)
    return {"ok": False, "error": f"{provider} adapter key ke saath configured hai "
                                  "lekin endpoint integration pending hai - "
                                  "fake success nahi, programmatic fallback chalega"}


def status():
    usage = _usage()
    zero = db.get_setting("zero_token_mode", "0") == "1"
    return {
        "gemini": {
            "configured": gemini.configured(),
            "model": gemini.MODEL,
            "fallbacks": gemini.FALLBACKS,
            "active_in_pipeline": gemini.configured() and not zero,
            "note": ("GEMINI_API_KEY env me hai" if gemini.configured()
                     else "GEMINI_API_KEY env me nahi hai")
                    + ("; Zero Token Mode ON hai isliye pipeline me use nahi ho raha"
                       if zero and gemini.configured() else "")
                    + ". Free-tier quota Google AI Studio account par depend karta hai; "
                      "server se exact quota verify nahi hota.",
        },
        "veo": {
            "key_present": veo_key_present(),
            "authorized": veo_authorized(),
            "available": veo_available(),
            "model": os.environ.get("VEO_MODEL", "veo-3.0-generate-preview"),
            "note": ("Veo paid service hai. Adapter taiyaar hai lekin tabhi chalega jab "
                     "veo_enabled=1 karke paid use ki explicit permission di jaye aur "
                     "VEO_API_KEY/GOOGLE_API_KEY env me ho. Abhi "
                     + ("permission ON hai" if veo_authorized() else "permission OFF hai (default)")
                     + (", key hai." if veo_key_present() else ", key nahi hai.")
                     + " Bina permission koi paid call kabhi nahi hogi."),
        },
        "antigravity": {
            "connected": False,
            "note": "Google Antigravity ek desktop IDE/coding-agent tool hai, "
                    "video-generation API nahi. Website ke andar embed/connect nahi "
                    "hota. Code sudharne ke liye apne PC par use kar sakte ho; "
                    "website ka render engine yahin chalta hai.",
        },
        "google_ai_pro": {
            "verifiable": False,
            "note": "Google AI Pro subscription is server se verify nahi ho sakti, "
                    "aur subscription se API access apne aap nahi milta. Veo/Gemini "
                    "API ke liye alag API key + billing/quota lagta hai.",
        },
        "usage": usage,
        "quota_note": "Documentary usage upar hai (aaj/total). Gemini free-tier "
                      "quota account-specific hai; Veo usage 0 hai kyunki paid "
                      "call kabhi hui hi nahi.",
        "estimated_cost_inr": 0,
        "cost_note": "Abhi ka kharcha ₹0: server rendering + edge-tts free, "
                     "Gemini free-tier/template, Veo band hai.",
        "subtitles_default": "off (English voice ke saath subtitle nahi - user rule)",
        "providers": provider_router(),
        "providers_detail": providers_detail(),
        "keys": keys_status(),
        "logs": _logs(),
    }


def _logs():
    try:
        return json.loads(db.kv_get("provider_logs") or "[]")[:20]
    except Exception:
        return []


def log_provider(msg):
    logs = _logs()
    logs.insert(0, {"at": db.now(), "msg": str(msg)[:300]})
    db.kv_set("provider_logs", json.dumps(logs[:50]))


def provider_router():
    """Ordered provider selection per task with fallback. First available wins;
    paid providers are never selected without explicit authorization."""
    zero = db.get_setting("zero_token_mode", "0") == "1"
    gem = gemini.configured() and not zero
    return {
        "script_research": [
            {"name": "Gemini", "available": gem, "cost": "free-tier"},
            {"name": "Wikipedia + template", "available": True, "cost": "free"},
        ],
        "video_visuals": [
            {"name": "Veo (paid)", "available": veo_available(),
             "cost": "paid - sirf veo_enabled=1 + key par"},
            {"name": "Meta Muse Video (guarded)",
             "available": providers_detail()["meta_muse_video"]["available"],
             "cost": "paid/key - default band"},
            {"name": "Gemini Omni (guarded)",
             "available": providers_detail()["gemini_omni"]["available"],
             "cost": "key - default band"},
            {"name": "Remotion PC worker",
             "available": providers_detail()["remotion_worker"]["available"],
             "cost": "apna PC, RENDER_WORKER_URL"},
            {"name": "Stock footage", "available": False,
             "cost": "koi stock API key configured nahi"},
            {"name": "Programmatic animation (PIL+FFmpeg)", "available": True,
             "cost": "free"},
        ],
        "voice": [
            {"name": "edge-tts neural", "available": True, "cost": "free"},
            {"name": "gTTS fallback", "available": True, "cost": "free"},
        ],
        "active": {
            "script_research": "Gemini" if gem else "Wikipedia + template",
            "video_visuals": "Veo (paid)" if veo_available()
                             else "Programmatic animation (PIL+FFmpeg)",
            "voice": "edge-tts neural",
        },
    }


async def veo_generate(prompt, aspect_ratio="9:16"):
    """Official Gemini API Veo long-running generation. GUARDED: refuses
    unless paid use explicitly authorized + key present. Not called by the
    default pipeline."""
    if not veo_authorized():
        return {"ok": False, "error": "Veo paid hai aur veo_enabled=0 hai - "
                                      "explicit permission ke bina call nahi hogi"}
    key = os.environ.get("VEO_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return {"ok": False, "error": "VEO_API_KEY/GOOGLE_API_KEY env me nahi hai"}
    import httpx
    model = os.environ.get("VEO_MODEL", "veo-3.0-generate-preview")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:predictLongRunning")
    body = {"instances": [{"prompt": prompt[:2000]}],
            "parameters": {"aspectRatio": aspect_ratio}}
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(url, params={"key": key}, json=body)
    if r.status_code != 200:
        return {"ok": False, "error": f"Veo error {r.status_code}: {r.text[:300]}"}
    return {"ok": True, "operation": r.json().get("name"),
            "note": "Async operation shuru; poll karke file verify karna hoga"}
