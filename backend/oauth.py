"""Fresh OAuth for BRAND-NEW accounts only. Account picker is forced every time;
old tokens are never reused - disconnect deletes them, reconnect starts clean."""
import os, urllib.parse, secrets, datetime
import httpx
from . import db
from .crypto_util import encrypt, decrypt

BASE = lambda: os.environ.get("APP_BASE_URL", "http://localhost:8000").rstrip("/")

def youtube_auth_url():
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not cid: raise RuntimeError("GOOGLE_CLIENT_ID not set - create your own Google Cloud OAuth app (README) and set env vars")
    if not os.environ.get("GOOGLE_CLIENT_SECRET", ""):
        raise RuntimeError("GOOGLE_CLIENT_SECRET not set - paste the Client secret into the hosting Environment settings (never in chat), save, wait for restart, then connect again")
    q = {"client_id": cid, "redirect_uri": f"{BASE()}/api/oauth/youtube/callback",
         "response_type": "code", "access_type": "offline",
         "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl",
         # Force fresh account selection + consent: never silently reuse an old account
         "prompt": "select_account consent", "state": secrets.token_urlsafe(16)}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)

async def youtube_callback(code):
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
    _save("youtube", name, cid, tok["access_token"], tok.get("refresh_token"), tok.get("expires_in", 3600))
    return {"platform": "youtube", "account_name": name, "account_id": cid, "status": "connected"}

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

def instagram_auth_url():
    cid = os.environ.get("INSTAGRAM_CLIENT_ID", "")
    if not cid: raise RuntimeError("INSTAGRAM_CLIENT_ID not set - create your own Meta app (README) and set env vars")
    if not os.environ.get("INSTAGRAM_CLIENT_SECRET", ""):
        raise RuntimeError("INSTAGRAM_CLIENT_SECRET not set - paste the app secret into the hosting Environment settings (never in chat), save, wait for restart, then connect again")
    q = {"client_id": cid, "redirect_uri": f"{BASE()}/api/oauth/instagram/callback",
         "response_type": "code",
         "scope": "instagram_business_basic,instagram_business_content_publish",
         # Force re-authentication so a brand-new account can be chosen
         "auth_type": "reauthenticate", "state": secrets.token_urlsafe(16)}
    return "https://www.instagram.com/oauth/authorize?" + urllib.parse.urlencode(q)

async def instagram_callback(code):
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post("https://api.instagram.com/oauth/access_token", data={
            "client_id": os.environ["INSTAGRAM_CLIENT_ID"],
            "client_secret": os.environ["INSTAGRAM_CLIENT_SECRET"],
            "grant_type": "authorization_code",
            "redirect_uri": f"{BASE()}/api/oauth/instagram/callback", "code": code})
        r.raise_for_status(); tok = r.json()
        # Exchange for long-lived token (60 days)
        lr = await c.get("https://graph.instagram.com/access_token", params={
            "grant_type": "ig_exchange_token", "client_secret": os.environ["INSTAGRAM_CLIENT_SECRET"],
            "access_token": tok["access_token"]})
        access = lr.json().get("access_token", tok["access_token"]) if lr.status_code == 200 else tok["access_token"]
        me = await c.get("https://graph.instagram.com/me",
                         params={"fields": "user_id,username", "access_token": access})
        me.raise_for_status(); me = me.json()
    _save("instagram", "@" + me.get("username", "instagram"), str(me.get("user_id", "")), access, None, 60*24*3600)
    return {"platform": "instagram", "account_name": "@" + me.get("username", ""),
            "account_id": str(me.get("user_id", "")), "status": "connected"}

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
    if not expired or platform not in ("youtube", "drive") or not a.get("refresh_token_enc"):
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
    if platform == "youtube" and token:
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
    for p in ("youtube", "instagram", "drive"):
        raw = _account(p)
        a = ({k: raw.get(k) for k in ("platform", "account_name", "account_id", "status", "connected_at")}
             if raw else None)
        prefix = "GOOGLE" if p in ("youtube", "drive") else "INSTAGRAM"
        configured = bool(os.environ.get(f"{prefix}_CLIENT_ID") and os.environ.get(f"{prefix}_CLIENT_SECRET"))
        out.append(a or {"platform": p, "account_name": None, "status": "disconnected",
                         "oauth_app_configured": configured})
    return out
