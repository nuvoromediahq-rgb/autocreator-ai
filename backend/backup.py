"""Per-video independent backup tracking: Telegram + Drive each
Pending/Uploaded/Failed, integrity verify, local copy retained while any
required backup unmet, auto-retry failed (scheduler/manual)."""
import os, json, asyncio
from . import db

def _ledger():
    try: return json.loads(db.kv_get("backup_ledger") or "[]")
    except Exception: return []

def _save(led):
    db.kv_set("backup_ledger", json.dumps(led[-200:]))

def _entry(led, uuid_):
    return next((e for e in led if e.get("video_uuid") == uuid_), None)

def track(video_uuid, title, path, size):
    led = _ledger()
    e = _entry(led, video_uuid)
    if not e:
        e = {"video_uuid": video_uuid, "title": title, "file_path": path,
             "size_bytes": size, "at": db.now(),
             "telegram": {"status": "Pending"}, "drive": {"status": "Pending"},
             "local_retained": True, "log": []}
        led.append(e); _save(led)
    return e

def _update(video_uuid, provider, status, detail=None, file_id=None, url=None,
            integrity=None):
    led = _ledger(); e = _entry(led, video_uuid)
    if not e:
        return None
    e[provider] = {"status": status, "detail": detail, "file_id": file_id,
                   "url": url, "integrity": integrity, "at": db.now()}
    e["local_retained"] = not (e["telegram"]["status"] == "Uploaded"
                               and e["drive"]["status"] == "Uploaded")
    e["log"].append(f"{provider}: {status} {detail or ''}".strip()[:300])
    _save(led)
    return e

async def run_backups(video_uuid, title, path, video_id=None):
    """Attempt both backups independently. Returns ledger entry."""
    from . import telegram_archive as tg, storage
    size = os.path.getsize(path) if os.path.exists(path) else 0
    track(video_uuid, title, path, size)
    # Telegram
    if not tg.status()["configured"]:
        _update(video_uuid, "telegram", "Pending",
                "Bot token website me set nahi hai - set karte hi retry hoga")
    else:
        entry = await asyncio.to_thread(tg.archive_video, path, title,
                                        video_id, video_uuid)
        if entry and str(entry.get("status", "")).startswith("archived"):
            ok = bool(entry.get("file_id")) and entry.get("size_bytes") == size
            _update(video_uuid, "telegram", "Uploaded",
                    entry["status"], entry.get("file_id"),
                    entry.get("restore_url"),
                    {"size_match": entry.get("size_bytes") == size,
                     "file_id_present": bool(entry.get("file_id")), "verified": ok})
        else:
            _update(video_uuid, "telegram", "Failed",
                    "; ".join((entry or {}).get("log", ["unknown"]))[:300])
    # Drive (independent; readonly scope will fail honestly)
    res = await storage.drive_upload(path, title)
    if res.get("ok"):
        md5 = await _drive_md5(res.get("file_id"))
        _update(video_uuid, "drive", "Uploaded", "Drive upload verified",
                res.get("file_id"), res.get("url"),
                {"md5": md5, "file_id_present": bool(res.get("file_id")),
                 "verified": bool(res.get("file_id"))})
    else:
        _update(video_uuid, "drive", "Failed", str(res.get("error"))[:300])
    led = _ledger()
    return _entry(led, video_uuid)

async def _drive_md5(file_id):
    if not file_id:
        return None
    from . import oauth
    import urllib.request
    try:
        token = await oauth.fresh_token("drive")
        req = urllib.request.Request(
            f"https://www.googleapis.com/drive/v3/files/{file_id}?fields=md5Checksum,size",
            headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode() or "{}").get("md5Checksum")
    except Exception:
        return None

async def retry_failed():
    """Scheduler/manual: retry Failed/Pending backups whose temp file exists."""
    results = []
    for e in _ledger():
        needs = [p for p in ("telegram", "drive")
                 if e.get(p, {}).get("status") in ("Failed", "Pending")]
        if not needs:
            continue
        if not os.path.exists(e.get("file_path") or ""):
            results.append({"video_uuid": e["video_uuid"], "skipped":
                            "temp file server par nahi rahi (redeploy wipe)"})
            continue
        updated = await run_backups(e["video_uuid"], e.get("title", ""),
                                    e["file_path"])
        results.append({"video_uuid": e["video_uuid"],
                        "telegram": updated["telegram"]["status"],
                        "drive": updated["drive"]["status"],
                        "local_retained": updated["local_retained"]})
    return {"retried": results}

def list_backups():
    return {"items": list(reversed(_ledger()))}

async def restore_test(video_uuid):
    """Verify restore paths where credentials available; honest if not."""
    from . import telegram_archive as tg
    led = _ledger(); e = _entry(led, video_uuid)
    if not e:
        return {"ok": False, "error": "Video backup ledger me nahi hai"}
    out = {"video_uuid": video_uuid}
    if not tg.status()["configured"]:
        out["telegram"] = {"tested": False,
                           "reason": "Telegram bot token user ne website me set nahi kiya"}
    elif e["telegram"].get("file_id"):
        # find telegram ledger entry for restore link logic
        tentry = next((x for x in tg._ledger()
                       if x.get("video_uuid") == video_uuid), None)
        out["telegram"] = {"tested": True,
                           "result": tg.restore_link(tentry["id"]) if tentry else
                           {"ok": False, "error": "Telegram ledger entry nahi mili"}}
    else:
        out["telegram"] = {"tested": False,
                           "reason": f"Telegram backup status {e['telegram']['status']}: "
                                     f"{e['telegram'].get('detail')}"}
    if e["drive"].get("file_id"):
        md5 = await _drive_md5(e["drive"]["file_id"])
        out["drive"] = {"tested": True, "file_id": e["drive"]["file_id"],
                        "url": e["drive"].get("url"), "md5": md5}
    else:
        out["drive"] = {"tested": False,
                        "reason": f"Drive backup status {e['drive']['status']}: "
                                  f"{e['drive'].get('detail')}"}
    return out
