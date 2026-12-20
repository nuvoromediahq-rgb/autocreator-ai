"""Telegram archive: bot token Fernet-encrypted in Mongo kv (never returned
to frontend, masked status only). After render, sendVideo to channel
(Bot API 50MB limit checked first). Ledger kv telegram_archive.
Never auto-delete Telegram copy; manual delete only. Temp cleanup guarded:
only after verified Telegram archive + publish success."""
import os, json, urllib.request, urllib.error, mimetypes, uuid
from . import db, crypto_util

API = "https://api.telegram.org/bot{token}/{method}"
MAX_BYTES = 50 * 1024 * 1024

def _config():
    try: return json.loads(db.kv_get("telegram_config") or "{}")
    except Exception: return {}

def save_config(token="", chat_id=""):
    cfg = _config()
    if token:
        cfg["token_enc"] = crypto_util.encrypt(token.strip())
    if chat_id:
        cfg["chat_id"] = str(chat_id).strip()
    db.kv_set("telegram_config", json.dumps(cfg))
    return status()

def disconnect():
    db.kv_set("telegram_config", json.dumps({}))
    return status()

def _token():
    cfg = _config()
    if not cfg.get("token_enc"):
        return ""
    try: return crypto_util.decrypt(cfg["token_enc"]) or ""
    except Exception: return ""

def status():
    cfg = _config()
    return {"configured": bool(cfg.get("token_enc") and cfg.get("chat_id")),
            "token_set": bool(cfg.get("token_enc")),
            "token_masked": "••••••••" if cfg.get("token_enc") else None,
            "chat_id": cfg.get("chat_id") or "",
            "note": "Token website me hi dalo, chat me kabhi mat bhejo. "
                    "Bot ko channel me admin banao."}

def _call(method, params=None, timeout=30):
    token = _token()
    if not token:
        return {"ok": False, "error": "Telegram bot token set nahi hai"}
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(API.format(token=token, method=method), data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read().decode() or "{}")
        except Exception: return {"ok": False, "error": f"HTTP {e.code}"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}

def test_connection():
    st = status()
    if not st["configured"]:
        return {"ok": False, "configured": False,
                "error": "Pehle bot token + channel/chat ID save karo"}
    me = _call("getMe")
    if not me.get("ok"):
        return {"ok": False, "error": "getMe fail: " + str(me.get("description") or me.get("error"))}
    chat = _call("getChat", {"chat_id": st["chat_id"]})
    if not chat.get("ok"):
        return {"ok": False, "bot": (me.get("result") or {}).get("username"),
                "error": "getChat fail: " + str(chat.get("description") or chat.get("error")) +
                         " (bot ko channel me admin banao)"}
    return {"ok": True, "bot": (me.get("result") or {}).get("username"),
            "chat_title": (chat.get("result") or {}).get("title")}

def _ledger():
    try: return json.loads(db.kv_get("telegram_archive") or "[]")
    except Exception: return []

def _ledger_save(led):
    db.kv_set("telegram_archive", json.dumps(led[-200:]))

def archive_video(path, title, video_id=None, video_uuid=""):
    """Send to Telegram if configured. Returns ledger entry or None if not
    configured. >50MB: keep temp file, ledger error, no split/quality loss."""
    st = status()
    if not st["configured"]:
        return None
    size = os.path.getsize(path) if os.path.exists(path) else 0
    entry = {"id": str(uuid.uuid4())[:8], "title": title, "size_bytes": size,
             "video_id": video_id, "video_uuid": video_uuid, "at": db.now(),
             "status": "pending", "message_id": None, "file_id": None,
             "file_path": path, "log": []}
    led = _ledger()
    if size > MAX_BYTES:
        entry["log"].append(f"File {size//1048576}MB > Bot API 50MB limit - "
                            "Drive/S3 fallback try ho raha hai, split/quality loss nahi")
        from . import storage
        fb = storage.fallback_archive(path, title)
        if fb.get("ok"):
            entry["status"] = "archived_" + fb["provider"]
            entry["file_id"] = fb.get("file_id"); entry["restore_url"] = fb.get("url")
            entry["log"].append(f"{fb['provider']} archive verified: {fb.get('url')}")
        else:
            entry["status"] = "failed"
            entry["log"].append("Fallback fail: " + str(fb.get("error"))[:400] +
                                " - temp file rakhi hai")
        led.append(entry); _ledger_save(led)
        db.log("info" if entry["status"].startswith("archived") else "warn",
               "telegram", entry["log"][-1][:300])
        return entry
    if not os.path.exists(path):
        entry["status"] = "failed"; entry["log"].append("File nahi mili")
        led.append(entry); _ledger_save(led); return entry
    token = _token()
    boundary = "----ac" + uuid.uuid4().hex
    body = b""
    def field(name, value):
        return (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
                f"{value}\r\n").encode()
    body += field("chat_id", st["chat_id"])
    body += field("caption", (title or "Documentary")[:1000])
    body += field("supports_streaming", "true")
    with open(path, "rb") as f:
        data = f.read()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; "
             f"filename=\"{os.path.basename(path)}\"\r\n"
             f"Content-Type: video/mp4\r\n\r\n").encode() + data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(API.format(token=token, method="sendVideo"), data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try: res = json.loads(e.read().decode() or "{}")
        except Exception: res = {"ok": False, "error": f"HTTP {e.code}"}
    except Exception as e:
        res = {"ok": False, "error": str(e)[:300]}
    if res.get("ok"):
        msg = res.get("result") or {}
        entry["status"] = "archived"
        entry["message_id"] = msg.get("message_id")
        entry["file_id"] = (msg.get("video") or {}).get("file_id")
        entry["log"].append("Telegram archive verified")
    else:
        entry["status"] = "failed"
        entry["log"].append("sendVideo fail: " +
                            str(res.get("description") or res.get("error"))[:300])
    led.append(entry); _ledger_save(led)
    db.log("info" if entry["status"] == "archived" else "warn",
           "telegram", f"{title}: {entry['status']}")
    return entry

def list_archive():
    return {"status": status(), "items": list(reversed(_ledger()))}

def delete_archived(entry_id):
    """Manual delete only (user button). Never called automatically."""
    led = _ledger()
    entry = next((e for e in led if e.get("id") == entry_id), None)
    if not entry:
        return {"ok": False, "error": "Entry nahi mili"}
    if not entry.get("message_id"):
        return {"ok": False, "error": "Is entry ka Telegram message nahi hai"}
    res = _call("deleteMessage", {"chat_id": status()["chat_id"],
                                  "message_id": entry["message_id"]})
    if res.get("ok"):
        entry["status"] = "deleted"
        entry["log"].append("User ne manually Telegram se delete kiya")
        _ledger_save(led)
        return {"ok": True}
    return {"ok": False, "error": str(res.get("description") or res.get("error"))[:300]}

def retry_archived(entry_id):
    led = _ledger()
    entry = next((e for e in led if e.get("id") == entry_id), None)
    if not entry:
        return {"ok": False, "error": "Entry nahi mili"}
    path = entry.get("file_path") or ""
    if not os.path.exists(path):
        return {"ok": False, "error": "Temp file server par nahi rahi (redeploy wipe) - "
                                      "video dobara generate karke archive hoga"}
    new = archive_video(path, entry.get("title", ""), entry.get("video_id"),
                        entry.get("video_uuid", ""))
    return {"ok": bool(new and new["status"] == "archived"), "entry": new}

def restore_link(entry_id):
    led = _ledger()
    entry = next((e for e in led if e.get("id") == entry_id), None)
    if not entry:
        return {"ok": False, "error": "Entry nahi mili"}
    if entry.get("restore_url"):
        return {"ok": True, "url": entry["restore_url"], "provider": entry["status"]}
    if not entry.get("file_id"):
        return {"ok": False, "error": "Is entry ka file_id nahi hai"}
    if entry.get("size_bytes", 0) > 20 * 1024 * 1024:
        return {"ok": False, "error": "Telegram getFile download limit 20MB hai - "
                                      "ye file usse badi hai, Drive/S3 copy use karo"}
    res = _call("getFile", {"file_id": entry["file_id"]})
    if not res.get("ok"):
        return {"ok": False, "error": str(res.get("description") or res.get("error"))[:300]}
    fp = (res.get("result") or {}).get("file_path")
    return {"ok": True, "provider": "telegram",
            "url": f"https://api.telegram.org/file/bot<TOKEN>/{fp}",
            "note": "URL me <TOKEN> ki jagah apna bot token lagao (token website se "
                    "bahar nahi bheja jata). Link ~1 ghante valid rehta hai."}

def guarded_cleanup(path, telegram_entry, publish_ok):
    """Delete temp server file ONLY after verified Telegram archive +
    publish success. Never delete the only copy on failure."""
    if telegram_entry and str(telegram_entry.get("status","")).startswith("archived") and publish_ok:
        try:
            if os.path.exists(path):
                os.remove(path)
            return {"cleaned": True}
        except Exception as e:
            return {"cleaned": False, "error": str(e)[:200]}
    return {"cleaned": False,
            "reason": "Telegram archive + publish dono verified nahi - temp file rakhi hai"}
