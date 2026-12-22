"""Fresh OAuth for BRAND-NEW accounts only. Account picker is forced every time;
old tokens are never reused - disconnect deletes them, reconnect starts clean."""
import os, urllib.parse, secrets, datetime
import httpx
from . import db
from .crypto_util import encrypt, decrypt

BASE = lambda: os.environ.get("APP_BASE_URL", "http://localhost:8000").rstrip("/")

SLOTS = ("youtube", "youtube2", "instagram", "instagram2", "drive")
def slot_key(platform, slot=1):
    return platform if str(slot) in ("1", "") else f"{platform}2"
def _state(slot): return f"slot{2 if str(slot)=='2' else 1}." + secrets.token_urlsafe(12)
def slot_from_state(state): return 2 if str(state or "").startswith("slot2.") else 1

def youtube_auth_url(slot=1):
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not cid: raise RuntimeError("GOOGLE_CLIENT_ID not set - create your own Google Cloud OAuth app (README) and set env vars")
    if not os.environ.get("GOOGLE_CLIENT_SECRET", ""):
        raise RuntimeError("GOOGLE_CLIENT_SECRET not set - paste the Client secret into the hosting Environment settings (never in chat), save, wait for restart, then connect again")
    q = {"client_id": cid, "redirect_uri": f"{BASE()}/api/oauth/youtube/callback",
         "response_type": "code", "access_type": "offline",
         "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl",
         # Force fresh account selection + consent: never silently reuse an old account
         "prompt": "select_account consent", "state": _state(slot)}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)

async def youtube_callback(code, slot=1):
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "code": code, "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "redirect_uri": f"{BASE()}/api/oauth/youtube/callback", "grant_type": "authorization_code"})
        r.raise_for_status(); tok = r.json()
        ch = await c.get("https://www.googleapis.com/youtube/v3/channels",
                         params={"part": "snippet", "mine": "true"},
                         headers={"Authorization": f"Bearer {tok['access_token']}"})
        ch.raise_for_status(); items = ch.json().get("items", [])
        name = items[0]["snippet"]["title"] if items else "YouTube channel"
        cid = items[0]["id"] if items else ""
    _save(slot_key("youtube", slot), name, cid, tok["access_token"], tok.get("refresh_token"), tok.get("expires_in", 3600))
    return {"platform": slot_key("youtube", slot), "account_name": name, "account_id": cid, "status": "connected"}

def drive_auth_url():
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not cid or not os.environ.get("GOOGLE_CLIENT_SECRET", ""):
        raise RuntimeError("GOOGLE_CLIENT_ID/SECRET not set in hosting Environment")
    q = {"client_id": cid, "redirect_uri": f"{BASE()}/api/oauth/drive/callback",
         "response_type": "code", "access_type": "offline",
         "scope": "https://www.googleapis.com/auth/drive.readonly openid email",
         "prompt": "select_account consent", "state": secrets.token_urlsafe(16)}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)

async def drive_callback(code):
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "code": code, "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "redirect_uri": f"{BASE()}/api/oauth/drive/callback",
            "grant_type": "authorization_code"})
        r.raise_for_status(); tok = r.json()
        me = await c.get("https://openidconnect.googleapis.com/v1/userinfo",
                         headers={"Authorization": f"Bearer {tok['access_token']}"})
        email = me.json().get("email", "Google Drive") if me.status_code == 200 else "Google Drive"
    _save("drive", email, email, tok["access_token"],
          tok.get("refresh_token"), tok.get("expires_in", 3600))
    return {"platform": "drive", "account_name": email, "status": "connected"}

def instagram_auth_url(slot=1):
    """Instagram API with Unified Login (new Meta apps): Facebook Login for
    Business dialog with config_id. INSTAGRAM_CLIENT_ID = Meta App ID,
    INSTAGRAM_CLIENT_SECRET = Meta App Secret, INSTAGRAM_CONFIG_ID =
    configuration ID from API setup with Unified login."""
    cid = os.environ.get("INSTAGRAM_CLIENT_ID", "")
    cfg = os.environ.get("INSTAGRAM_CONFIG_ID", "")
    if not cid:
        raise RuntimeError("INSTAGRAM_CLIENT_ID not set - Meta app ka App ID "
                           "Render Environment me dalo")
    if not os.environ.get("INSTAGRAM_CLIENT_SECRET", ""):
        raise RuntimeError("INSTAGRAM_CLIENT_SECRET not set - Meta app ka App "
                           "Secret Render Environment me dalo (chat me kabhi nahi)")
    if not cfg:
        raise RuntimeError("INSTAGRAM_CONFIG_ID not set - Unified login "
                           "configuration ID Render Environment me dalo")
    # instagram_manage_contents = Meta delete-media permission (Dec 2025+).
    # auth_type=rerequest forces re-asking declined/new permissions on reconnect.
    # NOTE: with Unified Login the Meta app configuration (config_id) must also
    # include instagram_manage_contents in the Meta app dashboard, otherwise
    # Meta ignores it here.
    q = {"client_id": cid, "config_id": cfg,
         "redirect_uri": f"{BASE()}/api/oauth/instagram/callback",
         "response_type": "code", "prompt": "login",
         "auth_type": "rerequest",
         "scope": ("instagram_basic,instagram_content_publish,"
                   "instagram_manage_contents,pages_show_list,"
                   "pages_read_engagement,business_management"),
         "state": _state(slot)}
    return "https://www.facebook.com/dialog/oauth?" + urllib.parse.urlencode(q)

async def instagram_callback(code, slot=1):
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get("https://graph.facebook.com/v27.0/oauth/access_token",
                        params={"client_id": os.environ["INSTAGRAM_CLIENT_ID"],
                                "client_secret": os.environ["INSTAGRAM_CLIENT_SECRET"],
                                "redirect_uri": f"{BASE()}/api/oauth/instagram/callback",
                                "code": code})
        if r.status_code != 200:
            raise RuntimeError(f"Instagram token exchange failed: {r.text[:300]}")
        access = r.json()["access_token"]
        # Find the shared Instagram professional account
        ig_id, username = "", ""
        me = await c.get("https://graph.facebook.com/v27.0/me",
                         params={"fields": "client_business_id",
                                 "access_token": access})
        biz = me.json().get("client_business_id") if me.status_code == 200 else None
        # Unified login: shared IG accounts live on the system user
        urls = ["https://graph.facebook.com/v27.0/me/assigned_instagram_accounts"]
        if biz:
            urls.append(f"https://graph.facebook.com/v27.0/{biz}/owned_instagram_accounts")
        urls.append("https://graph.facebook.com/v27.0/me/accounts")
        for u in urls:
            rr = await c.get(u, params={"fields": "id,username,instagram_business_account{id,username}",
                                        "access_token": access})
            if rr.status_code != 200:
                db.log("warn", "oauth", f"IG lookup {u} -> {rr.status_code} {rr.text[:200]}")
                continue
            for item in rr.json().get("data", []):
                iba = item.get("instagram_business_account") or item
                if iba.get("id"):
                    ig_id, username = str(iba["id"]), iba.get("username", "")
                    break
            if ig_id:
                break
        if ig_id and not username:
            rr = await c.get(f"https://graph.facebook.com/v27.0/{ig_id}",
                             params={"fields": "username", "access_token": access})
            if rr.status_code == 200:
                username = rr.json().get("username", "")
    if not ig_id:
        raise RuntimeError("Instagram account nahi mila - login ke time apna "
                           "Professional Instagram account select karke share karo")
    # Unified-login system-user tokens do not expire
    _save(slot_key("instagram", slot), "@" + (username or "instagram"), ig_id, access, None,
          3650 * 24 * 3600)
    return {"platform": slot_key("instagram", slot), "account_name": "@" + username,
            "account_id": ig_id, "status": "connected"}

def _save(platform, name, aid, access, refresh, expires_in=3600):
    expires_at = (datetime.datetime.now(datetime.timezone.utc)
                  + datetime.timedelta(seconds=int(expires_in or 3600))).isoformat()
    db.execute("""INSERT INTO accounts(platform,account_name,account_id,access_token_enc,refresh_token_enc,expires_at,status,connected_at)
      VALUES(?,?,?,?,?,?,'connected',?) ON CONFLICT(platform) DO UPDATE SET
      account_name=excluded.account_name,account_id=excluded.account_id,
      access_token_enc=excluded.access_token_enc,refresh_token_enc=excluded.refresh_token_enc,
      expires_at=excluded.expires_at,status='connected',connected_at=excluded.connected_at""",
      (platform, name, aid, encrypt(access), encrypt(refresh) if refresh else None, expires_at, db.now()))
    m = db.mongo()
    if m is not None:
        try:
            m.accounts.update_one({"_id": platform}, {"$set": {
                "platform": platform, "account_name": name, "account_id": aid,
                "access_token_enc": encrypt(access),
                "refresh_token_enc": encrypt(refresh) if refresh else None,
                "expires_at": expires_at, "status": "connected",
                "connected_at": db.now()}}, upsert=True)
        except Exception as e:
            db.log("error", "oauth", f"Mongo account save failed: {e}")
    db.log("info", "oauth", f"{platform} connected: {name}")

def _account(platform):
    m = db.mongo()
    if m is not None:
        try:
            d = m.accounts.find_one({"_id": platform})
            if d: return d
        except Exception: pass
    return db.one("SELECT * FROM accounts WHERE platform=?", (platform,))

def get_token(platform):
    a = _account(platform)
    if a and a.get("status") == "connected" and a.get("access_token_enc"):
        return decrypt(a["access_token_enc"])
    return None

async def fresh_token(platform):
    """Access token, refreshed via the stored refresh token when expired."""
    a = _account(platform)
    if not a or a.get("status") != "connected": return None
    exp = a.get("expires_at") or ""
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        expired = datetime.datetime.fromisoformat(exp) <= now + datetime.timedelta(minutes=2)
    except Exception:
        expired = False
    if not expired or platform not in ("youtube", "youtube2", "drive") or not a.get("refresh_token_enc"):
        return decrypt(a["access_token_enc"]) if a.get("access_token_enc") else None
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "client_id": os.environ.get("GOOGLE_CLIENT_ID", ""),
            "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET", ""),
            "refresh_token": decrypt(a["refresh_token_enc"]),
            "grant_type": "refresh_token"})
        r.raise_for_status(); tok = r.json()
    _save(platform, a["account_name"], a["account_id"], tok["access_token"],
          decrypt(a["refresh_token_enc"]), tok.get("expires_in", 3600))
    db.log("info", "oauth", f"{platform} access token refreshed")
    return tok["access_token"]

async def disconnect(platform):
    token = get_token(platform)
    if platform in ("youtube", "youtube2") and token:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                await c.post("https://oauth2.googleapis.com/revoke", data={"token": token})
        except Exception as e: db.log("warn", "oauth", f"YouTube revoke call failed: {e}")
    db.execute("DELETE FROM accounts WHERE platform=?", (platform,))
    m = db.mongo()
    if m is not None:
        try: m.accounts.delete_one({"_id": platform})
        except Exception: pass
    db.log("info", "oauth", f"{platform} disconnected; stored tokens deleted")
    return {"platform": platform, "status": "disconnected"}

def accounts_status():
    out = []
    for p in SLOTS:
        raw = _account(p)
        a = ({k: raw.get(k) for k in ("platform", "account_name", "account_id", "status", "connected_at")}
             if raw else None)
        prefix = "GOOGLE" if p in ("youtube", "youtube2", "drive") else "INSTAGRAM"
        configured = bool(os.environ.get(f"{prefix}_CLIENT_ID") and os.environ.get(f"{prefix}_CLIENT_SECRET"))
        out.append(a or {"platform": p, "account_name": None, "status": "disconnected",
                         "oauth_app_configured": configured})
    return out

import time as _time
_name_cache = {"at": 0}

def _update_name(platform, name):
    a = _account(platform)
    if not a or not name or a.get("account_name") == name:
        return
    db.execute("UPDATE accounts SET account_name=? WHERE platform=?", (name, platform))
    m = db.mongo()
    if m is not None:
        try: m.accounts.update_one({"_id": platform}, {"$set": {"account_name": name}}, upsert=False)
        except Exception: pass
    db.log("info", "oauth", f"{platform} naam live refresh: {name}")

async def refresh_account_names(force=False):
    """Live naam platform API se lo (rename ke baad stale naam theek ho).
    10 minute cache, dashboard slow nahi hoga."""
    if not force and _time.time() - _name_cache["at"] < 600:
        return accounts_status()
    _name_cache["at"] = _time.time()
    for slot in ("instagram", "instagram2"):
        try:
            token = await fresh_token(slot)
            acct = _account(slot) or {}
            if token and acct.get("account_id"):
                async with httpx.AsyncClient(timeout=15) as c:
                    r = await c.get(f"https://graph.facebook.com/v27.0/{acct['account_id']}",
                                    params={"fields": "username", "access_token": token})
                    if r.status_code == 200 and r.json().get("username"):
                        _update_name(slot, "@" + r.json()["username"])
        except Exception as e:
            db.log("warn", "oauth", f"{slot} naam refresh fail: {e}")
    for slot in ("youtube", "youtube2"):
        try:
            token = await fresh_token(slot)
            if token:
                async with httpx.AsyncClient(timeout=15) as c:
                    r = await c.get("https://www.googleapis.com/youtube/v3/channels",
                                    params={"part": "snippet", "mine": "true"},
                                    headers={"Authorization": f"Bearer {token}"})
                    items = r.json().get("items", []) if r.status_code == 200 else []
                    if items:
                        _update_name(slot, (items[0].get("snippet") or {}).get("title", ""))
        except Exception as e:
            db.log("warn", "oauth", f"{slot} naam refresh fail: {e}")
    return accounts_status()
