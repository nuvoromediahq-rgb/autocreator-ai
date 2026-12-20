"""Alternative storage for >50MB videos: Google Drive upload attempt
(current scope drive.readonly may fail - honest status; reconnect with
drive.file scope needed) and optional S3-compatible config (keys Fernet
encrypted, SigV4 PUT via stdlib, no boto3). Storage dashboard + restore."""
import os, json, hashlib, hmac, datetime, urllib.request, urllib.error, shutil, asyncio
from . import db, crypto_util

def _s3_config():
    try: return json.loads(db.kv_get("s3_config") or "{}")
    except Exception: return {}

def save_s3(endpoint="", bucket="", access_key="", secret_key="", region="auto"):
    cfg = _s3_config()
    if endpoint: cfg["endpoint"] = endpoint.strip().rstrip("/")
    if bucket: cfg["bucket"] = bucket.strip()
    if region: cfg["region"] = region.strip()
    if access_key: cfg["access_enc"] = crypto_util.encrypt(access_key.strip())
    if secret_key: cfg["secret_enc"] = crypto_util.encrypt(secret_key.strip())
    db.kv_set("s3_config", json.dumps(cfg))
    return s3_status()

def s3_status():
    cfg = _s3_config()
    return {"configured": bool(cfg.get("endpoint") and cfg.get("bucket")
                               and cfg.get("access_enc") and cfg.get("secret_enc")),
            "endpoint": cfg.get("endpoint") or "", "bucket": cfg.get("bucket") or "",
            "keys_masked": "••••••••" if cfg.get("access_enc") else None}

def _sign(key, msg):
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()

def s3_upload(path, title):
    cfg = _s3_config()
    if not s3_status()["configured"]:
        return {"ok": False, "error": "S3 config nahi hai"}
    try:
        access = crypto_util.decrypt(cfg["access_enc"])
        secret = crypto_util.decrypt(cfg["secret_enc"])
    except Exception:
        return {"ok": False, "error": "S3 keys decrypt fail"}
    region = cfg.get("region") or "auto"
    key = "documentary/" + os.path.basename(path)
    host = cfg["endpoint"].split("://", 1)[-1]
    url = f"{cfg['endpoint']}/{cfg['bucket']}/{key}"
    with open(path, "rb") as f:
        data = f.read()
    now = datetime.datetime.now(datetime.timezone.utc)
    amzdate = now.strftime("%Y%m%dT%H%M%SZ"); datestamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(data).hexdigest()
    headers = {"host": host, "x-amz-content-sha256": payload_hash,
               "x-amz-date": amzdate, "content-type": "video/mp4"}
    signed = ";".join(sorted(headers))
    canon = "\n".join(["PUT", f"/{cfg['bucket']}/{key}", "",
                       "".join(f"{k}:{headers[k]}\n" for k in sorted(headers)),
                       signed, payload_hash])
    scope = f"{datestamp}/{region}/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amzdate, scope,
                         hashlib.sha256(canon.encode()).hexdigest()])
    k = _sign(("AWS4" + secret).encode(), datestamp)
    k = _sign(k, region); k = _sign(k, "s3"); k = _sign(k, "aws4_request")
    sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    headers["Authorization"] = (f"AWS4-HMAC-SHA256 Credential={access}/{scope}, "
                                f"SignedHeaders={signed}, Signature={sig}")
    req = urllib.request.Request(url, data=data, headers=headers, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return {"ok": r.status in (200, 201), "url": url, "key": key}
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"S3 HTTP {e.code}: {e.read().decode(errors='ignore')[:200]}"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}

async def drive_upload(path, title):
    """Attempt Drive upload. Current OAuth scope is drive.readonly, so this
    will likely 403 until user reconnects Drive with drive.file scope."""
    from . import oauth
    try:
        token = await oauth.fresh_token("drive")
    except Exception as e:
        return {"ok": False, "error": f"Drive token nahi mila: {str(e)[:200]}"}
    if not token:
        return {"ok": False, "error": "Google Drive connected nahi hai"}
    boundary = "----acdrive"
    meta = json.dumps({"name": os.path.basename(path),
                       "description": title or ""}).encode()
    with open(path, "rb") as f:
        data = f.read()
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()
            + meta + f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()
            + data + f"\r\n--{boundary}--".encode())
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,webViewLink",
        data=body, headers={"Authorization": f"Bearer {token}",
                            "Content-Type": f"multipart/related; boundary={boundary}"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            res = json.loads(r.read().decode() or "{}")
        return {"ok": True, "file_id": res.get("id"), "url": res.get("webViewLink")}
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:300]
        return {"ok": False, "error": f"Drive upload HTTP {e.code}: {detail} "
                "(scope drive.readonly hai - Drive dobara connect karke drive.file "
                "permission deni hogi)"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}

def fallback_archive(path, title):
    """For >50MB: try Drive, then S3. Returns dict with ok/provider/url/error."""
    errors = []
    try:
        res = asyncio.run(drive_upload(path, title))
    except RuntimeError:
        # already in event loop (called via to_thread normally, but be safe)
        res = {"ok": False, "error": "Drive upload event-loop conflict"}
    if res.get("ok"):
        return {"ok": True, "provider": "drive", "url": res.get("url"),
                "file_id": res.get("file_id")}
    errors.append("Drive: " + str(res.get("error"))[:250])
    res2 = s3_upload(path, title)
    if res2.get("ok"):
        return {"ok": True, "provider": "s3", "url": res2.get("url"),
                "file_id": res2.get("key")}
    errors.append("S3: " + str(res2.get("error"))[:250])
    return {"ok": False, "error": " | ".join(errors)}

def dashboard(out_dir):
    from . import telegram_archive as tg
    led = tg._ledger()
    archived = [e for e in led if e.get("status", "").startswith("archived")]
    failed = [e for e in led if e.get("status") == "failed"]
    temp_size = 0; temp_files = 0
    try:
        for name in os.listdir(out_dir):
            p = os.path.join(out_dir, name)
            if os.path.isfile(p):
                temp_size += os.path.getsize(p); temp_files += 1
    except Exception:
        pass
    try:
        usage = shutil.disk_usage(out_dir if os.path.exists(out_dir) else "/")
        disk = {"total_gb": round(usage.total / 1e9, 1),
                "free_gb": round(usage.free / 1e9, 1),
                "used_gb": round(usage.used / 1e9, 1)}
    except Exception:
        disk = {}
    return {"archived_count": len(archived),
            "archived_size_mb": round(sum(e.get("size_bytes", 0) for e in archived) / 1048576, 1),
            "failed_count": len(failed),
            "temp_files": temp_files, "temp_size_mb": round(temp_size / 1048576, 1),
            "disk": disk, "s3": s3_status(),
            "note": "Telegram Bot API: upload 50MB, download (getFile) 20MB limit. "
                    "Badi file Drive/S3 fallback par jati hai."}
