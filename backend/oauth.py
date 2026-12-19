"""Fresh OAuth for BRAND-NEW accounts only. Account picker is forced every time;
old tokens are never reused - disconnect deletes them, reconnect starts clean."""
import os, urllib.parse, secrets
import httpx
from . import db
from .crypto_util import encrypt, decrypt

BASE = lambda: os.environ.get("APP_BASE_URL", "http://localhost:8000").rstrip("/")

def youtube_auth_url():
    cid = os.environ.get("GOOGLE_CLIENT_ID", "")
    if not cid: raise RuntimeError("GOOGLE_CLIENT_ID not set - create your own Google Cloud OAuth app (README) and set env vars")
    q = {"client_id": cid, "redirect_uri": f"{BASE()}/api/oauth/youtube/callback",
         "response_type": "code", "access_type": "offline",
         "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly",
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
    _save("youtube", name, cid, tok["access_token"], tok.get("refresh_token"))
    return {"platform": "youtube", "account_name": name, "account_id": cid, "status": "connected"}

def instagram_auth_url():
    cid = os.environ.get("INSTAGRAM_CLIENT_ID", "")
    if not cid: raise RuntimeError("INSTAGRAM_CLIENT_ID not set - create your own Meta app (README) and set env vars")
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
    _save("instagram", "@" + me.get("username", "instagram"), str(me.get("user_id", "")), access, None)
    return {"platform": "instagram", "account_name": "@" + me.get("username", ""),
            "account_id": str(me.get("user_id", "")), "status": "connected"}

def _save(platform, name, aid, access, refresh):
    db.execute("""INSERT INTO accounts(platform,account_name,account_id,access_token_enc,refresh_token_enc,status,connected_at)
      VALUES(?,?,?,?,?,'connected',?) ON CONFLICT(platform) DO UPDATE SET
      account_name=excluded.account_name,account_id=excluded.account_id,
      access_token_enc=excluded.access_token_enc,refresh_token_enc=excluded.refresh_token_enc,
      status='connected',connected_at=excluded.connected_at""",
      (platform, name, aid, encrypt(access), encrypt(refresh) if refresh else None, db.now()))
    db.log("info", "oauth", f"{platform} connected: {name}")

def get_token(platform):
    a = db.one("SELECT * FROM accounts WHERE platform=? AND status='connected'", (platform,))
    return decrypt(a["access_token_enc"]) if a and a["access_token_enc"] else None

async def disconnect(platform):
    token = get_token(platform)
    if platform == "youtube" and token:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                await c.post("https://oauth2.googleapis.com/revoke", data={"token": token})
        except Exception as e: db.log("warn", "oauth", f"YouTube revoke call failed: {e}")
    db.execute("DELETE FROM accounts WHERE platform=?", (platform,))
    db.log("info", "oauth", f"{platform} disconnected; stored tokens deleted")
    return {"platform": platform, "status": "disconnected"}

def accounts_status():
    out = []
    for p in ("youtube", "instagram"):
        a = db.one("SELECT platform,account_name,account_id,status,connected_at FROM accounts WHERE platform=?", (p,))
        prefix = "GOOGLE" if p == "youtube" else "INSTAGRAM"
        configured = bool(os.environ.get(f"{prefix}_CLIENT_ID") and os.environ.get(f"{prefix}_CLIENT_SECRET"))
        out.append(a or {"platform": p, "account_name": None, "status": "disconnected",
                         "oauth_app_configured": configured})
    return out
