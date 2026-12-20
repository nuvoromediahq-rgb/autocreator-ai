"""Render job management (lightweight, in-app).

Inspired by the job-queue pattern audited in make-ware/video-ware
(BullMQ + Redis + NestJS worker), re-implemented natively for this
FastAPI app on free hosting: no Redis/PocketBase/Node stack, no AGPL
code copied. Jobs persist in Mongo kv (survive redeploy); the render
itself runs in-process (single concurrency, free-tier RAM).

Each documentary run gets a job: unique id, stage progress %, cancel
flag (checked at stage boundaries - a running FFmpeg render cannot be
killed safely mid-encode, so cancel takes effect before publish),
retry with stored params, attempts, error, timestamps.
"""
import json, os, shutil, uuid
from . import db

KEY = "render_jobs"
MAX_JOBS = 60
STAGE_PROGRESS = {"queued": 0, "research": 8, "script": 16,
                  "storyboard": 24, "animation": 32, "voice": 40,
                  "render": 55, "quality_check": 82, "backup": 90,
                  "publish": 95, "done": 100}


def _load():
    try:
        return json.loads(db.kv_get(KEY) or "[]")
    except Exception:
        return []


def _save(jobs):
    db.kv_set(KEY, json.dumps(jobs[-MAX_JOBS:]))


def create(params, topic=""):
    job = {"id": uuid.uuid4().hex[:12], "kind": "documentary_render",
           "status": "queued", "stage": "queued", "progress": 0,
           "topic": topic, "params": params, "attempts": params.pop("_attempts", 1) if isinstance(params, dict) else 1,
           "parent_id": params.pop("parent_id", None) if isinstance(params, dict) else None,
           "cancel_requested": False, "error": None, "result": None,
           "created_at": db.now(), "updated_at": db.now(),
           "started_at": None, "finished_at": None}
    jobs = _load(); jobs.append(job); _save(jobs)
    return job


def update(job_id, **kw):
    jobs = _load()
    for j in jobs:
        if j["id"] == job_id:
            j.update(kw); j["updated_at"] = db.now()
            if "stage" in kw:
                j["progress"] = STAGE_PROGRESS.get(kw["stage"], j.get("progress", 0))
            _save(jobs)
            return j
    return None


def get(job_id):
    return next((j for j in _load() if j["id"] == job_id), None)


def list_jobs(limit=30):
    return list(reversed(_load()))[:limit]


def cancel(job_id):
    j = get(job_id)
    if not j:
        return {"ok": False, "error": "Job nahi mila"}
    if j["status"] in ("done", "failed", "cancelled"):
        return {"ok": False, "error": f"Job pehle se {j['status']} hai"}
    update(job_id, cancel_requested=True)
    return {"ok": True, "job_id": job_id,
            "note": "Cancel flag lag gaya. Render chal raha ho to encode "
                    "beech me nahi rukega, lekin publish/backup nahi hoga "
                    "aur job cancelled mark hoga."}


def cancel_requested(job_id):
    j = get(job_id)
    return bool(j and j.get("cancel_requested"))


def worker_health(running=False, topic=None):
    total, used, free = shutil.disk_usage(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    mem_mb = None
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    mem_mb = int(line.split()[1]) // 1024
                    break
    except Exception:
        pass
    ext = os.environ.get("RENDER_WORKER_URL", "").strip()
    jobs = _load()
    return {"ok": True, "engine": "in-app PIL code animation + FFmpeg",
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "cpu_cores": os.cpu_count() or 1, "ram_mb": mem_mb, "gpu": "none",
            "disk_free_mb": free // (1024 * 1024),
            "disk_total_mb": total // (1024 * 1024),
            "running": running, "running_topic": topic,
            "concurrency": 1,
            "queue": {"total": len(jobs),
                      "running": sum(1 for j in jobs if j["status"] == "running"),
                      "done": sum(1 for j in jobs if j["status"] == "done"),
                      "failed": sum(1 for j in jobs if j["status"] == "failed"),
                      "cancelled": sum(1 for j in jobs if j["status"] == "cancelled")},
            "external_worker": (ext or "not set - RENDER_WORKER_URL env se "
                                "alag worker (Windows PC / bada server) jod sakte ho"),
            "note": "Free Render: server idle par sota hai, disk ephemeral hai. "
                    "Job records Mongo me safe rehte hain, preview file redeploy par ud sakti hai."}


def recover_pending(max_attempts=2):
    """Restart recovery: jobs left 'running'/'queued' by a previous
    process (deploy/restart killed the render) are returned for one
    automatic retry; beyond max_attempts they are marked failed.
    Returns list of params dicts to re-run (with parent_id)."""
    jobs = _load(); retry = []; changed = False
    for j in jobs:
        if j["status"] in ("running", "queued"):
            if j.get("cancel_requested"):
                j.update(status="cancelled", error="Restart par cancel flag mila")
            elif j.get("attempts", 1) < max_attempts:
                j.update(status="failed",
                         error="Server restart/deploy se render ruka - auto retry")
                prm = dict(j.get("params") or {})
                prm["parent_id"] = j["id"]
                prm["_attempts"] = j.get("attempts", 1) + 1
                retry.append(prm)
            else:
                j.update(status="failed",
                         error="Server restart se ruka, retry limit khatam")
            j["finished_at"] = db.now(); j["updated_at"] = db.now()
            changed = True
    if changed:
        _save(jobs)
    return retry
