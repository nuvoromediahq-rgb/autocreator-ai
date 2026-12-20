"""Logical documentary pipeline modules (research/script/voice/scene/asset/
timeline/render/qc) with provider fallback + usage reporting.

The actual rendering stays in documentary.py / studio_core.py (PIL+FFmpeg);
this module is the provider-routing + stage contract layer so each stage
has a named provider, an honest fallback, and a usage/cost note. No fake
providers: a provider is listed only if it can really run here, or is
explicitly marked as needing an external worker/key.
"""
import os
from . import db


def _veo():
    try:
        from . import google_ai
        return google_ai.veo_available()
    except Exception:
        return False


def _zero_token():
    return db.get_setting("zero_token_mode", "0") == "1"


def providers():
    gemini = bool(os.environ.get("GEMINI_API_KEY")) and not _zero_token()
    worker = bool(os.environ.get("RENDER_WORKER_URL", "").strip())
    return {
        "research": [
            {"name": "Wikipedia REST summary", "available": True, "cost": "free"},
            {"name": "Gemini", "available": gemini,
             "cost": "free-tier" if gemini else "off (Zero Token / no key)"},
            {"name": "Built-in topic library", "available": True, "cost": "free"},
        ],
        "script": [
            {"name": "Gemini script", "available": gemini, "cost": "free-tier"},
            {"name": "Template story beats", "available": True, "cost": "free"},
        ],
        "voice": [
            {"name": "edge-tts neural (Aria etc.)", "available": True, "cost": "free"},
            {"name": "gTTS fallback", "available": True, "cost": "free"},
            {"name": "Kokoro (animated-shorts kit)", "available": False,
             "cost": "needs Windows PC / worker model download"},
        ],
        "scene": [
            {"name": "Keyword scene planner + storyboard", "available": True, "cost": "free"},
        ],
        "asset": [
            {"name": "Veo (paid, guarded)", "available": _veo(),
             "cost": "paid - sirf veo_enabled=1 + key par, warna kabhi call nahi"},
            {"name": "Stock footage", "available": False,
             "cost": "koi stock API key configured nahi"},
            {"name": "Programmatic PIL environments/rig/globe/city3d",
             "available": True, "cost": "free"},
            {"name": "Blender/Remotion/Motion Canvas", "available": worker,
             "cost": "external worker only (RENDER_WORKER_URL)"},
            {"name": "Antigravity (Google IDE/agent)", "available": False,
             "cost": "desktop tool, website me embed nahi hota"},
        ],
        "timeline": [
            {"name": "Scene timeline editor (kv storyboard)", "available": True, "cost": "free"},
        ],
        "render": [
            {"name": "FFmpeg local encode", "available": True, "cost": "free"},
            {"name": "External render worker", "available": worker,
             "cost": "RENDER_WORKER_URL set karne par"},
        ],
        "qc": [
            {"name": "Audio/duration/subtitle/variety/duplicate checks",
             "available": True, "cost": "free"},
        ],
    }


STAGES = ["research", "script", "voice", "scene", "asset", "timeline",
          "render", "qc"]


def pipeline_status(usage=None):
    prov = providers()
    return {
        "stages": STAGES,
        "providers": prov,
        "active": {stage: next((p["name"] for p in prov[stage]
                                if p["available"]), "none")
                   for stage in STAGES},
        "usage": usage or {},
        "subtitles_default": "off (English voice ke saath subtitle nahi; "
                             "setting on karne par word-sync captions)",
        "note": "Provider fail ho to agla available provider chalta hai; "
                "paid provider kabhi khud on nahi hota.",
    }
