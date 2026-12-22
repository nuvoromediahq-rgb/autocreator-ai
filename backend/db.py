import sqlite3, os, hashlib, re, json, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(ROOT, "data", "autocreator.db"))
if not os.path.isabs(DB_PATH): DB_PATH = os.path.join(ROOT, DB_PATH)

def conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); return c

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def title_hash(t): return hashlib.sha256(re.sub(r"\W+"," ",t.lower()).strip().encode()).hexdigest()

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas(id INTEGER PRIMARY KEY, title TEXT, title_hash TEXT,
 platform TEXT, category TEXT, summary TEXT, source_url TEXT, source_name TEXT, score REAL DEFAULT 0,
 status TEXT DEFAULT 'new', created_at TEXT, UNIQUE(title_hash, platform));
CREATE TABLE IF NOT EXISTS scripts(id INTEGER PRIMARY KEY, idea_id INTEGER, title TEXT, language TEXT,
 format TEXT, hook TEXT, scenes_json TEXT, full_text TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS videos(id INTEGER PRIMARY KEY, script_id INTEGER, title TEXT, format TEXT,
 status TEXT DEFAULT 'queued', file_path TEXT, thumbnail_path TEXT, subtitle_path TEXT,
 duration_sec REAL, error TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS scheduled_posts(id INTEGER PRIMARY KEY, video_id INTEGER, platform TEXT,
 title TEXT, description TEXT, scheduled_at TEXT, status TEXT DEFAULT 'queued',
 idempotency_key TEXT UNIQUE, attempts INTEGER DEFAULT 0, last_error TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS published(id INTEGER PRIMARY KEY, scheduled_id INTEGER, platform TEXT,
 external_id TEXT, url TEXT, published_at TEXT);
CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, platform TEXT UNIQUE, account_name TEXT,
 account_id TEXT, access_token_enc TEXT, refresh_token_enc TEXT, expires_at TEXT,
 status TEXT DEFAULT 'disconnected', connected_at TEXT);
CREATE TABLE IF NOT EXISTS automation_logs(id INTEGER PRIMARY KEY, level TEXT, task TEXT,
 message TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS publish_ledger(key TEXT PRIMARY KEY, platform TEXT, title TEXT,
 status TEXT, external_id TEXT, url TEXT, error TEXT, created_at TEXT, updated_at TEXT);
"""

_mongo_db = None
_mongo_tried = False
def mongo():
    """Optional persistent store. Free hosts wipe the disk on restart/redeploy,
    so accounts/settings/state live in MongoDB when MONGODB_URI is set."""
    global _mongo_db, _mongo_tried
    if _mongo_tried: return _mongo_db
    _mongo_tried = True
    uri = os.environ.get("MONGODB_URI", "").strip()
    if not uri: return None
    try:
        from pymongo import MongoClient
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        _mongo_db = client[os.environ.get("MONGODB_DB", "autocreator")]
        print("[info] db: MongoDB persistence ON")
    except Exception as e:
        print(f"[error] db: MongoDB connect failed, using ephemeral SQLite: {e}")
        _mongo_db = None
    return _mongo_db

def persistence():
    return "mongodb" if mongo() is not None else "sqlite-ephemeral"

def kv_get(key, default=None):
    m = mongo()
    if m is not None:
        try:
            d = m.kv.find_one({"_id": key})
            if d: return d.get("value", default)
        except Exception: pass
    return get_setting("kv:" + key, default)

def kv_set(key, value):
    m = mongo()
    if m is not None:
        try: m.kv.update_one({"_id": key}, {"$set": {"value": value}}, upsert=True)
        except Exception: pass
    set_setting("kv:" + key, value if isinstance(value, str) else json.dumps(value))

def init():
    with conn() as c:
        c.executescript(SCHEMA)
        cols = [r[1] for r in c.execute("PRAGMA table_info(scheduled_posts)")]
        for col in ("tags", "privacy", "file_hash", "account"):
            if col not in cols: c.execute(f"ALTER TABLE scheduled_posts ADD COLUMN {col} TEXT")
        vcols = [r[1] for r in c.execute("PRAGMA table_info(videos)")]
        if "file_hash" not in vcols: c.execute("ALTER TABLE videos ADD COLUMN file_hash TEXT")

def log(level, task, message):
    try:
        with conn() as c:
            c.execute("INSERT INTO automation_logs(level,task,message,created_at) VALUES(?,?,?,?)",
                      (level, task, str(message)[:2000], now()))
    except Exception: pass
    print(f"[{level}] {task}: {message}")

def rows(sql, args=()):
    with conn() as c: return [dict(r) for r in c.execute(sql, args).fetchall()]

def one(sql, args=()):
    r = rows(sql, args); return r[0] if r else None

def execute(sql, args=()):
    with conn() as c:
        cur = c.execute(sql, args); return cur.lastrowid

def add_idea(title, platform, category, summary, source_url, source_name, score=0):
    try:
        return execute("INSERT INTO ideas(title,title_hash,platform,category,summary,source_url,source_name,score,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                       (title, title_hash(title+"|"+platform), platform, category, summary, source_url, source_name, score, now()))
    except sqlite3.IntegrityError:
        return None  # duplicate - dedupe working as intended

def get_setting(k, default=None):
    m = mongo()
    if m is not None:
        try:
            d = m.settings.find_one({"_id": k})
            if d: return d.get("value", default)
        except Exception: pass
    r = one("SELECT value FROM settings WHERE key=?", (k,))
    return r["value"] if r else default

def set_setting(k, v):
    execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, str(v)))
    m = mongo()
    if m is not None:
        try: m.settings.update_one({"_id": k}, {"$set": {"value": str(v)}}, upsert=True)
        except Exception: pass

def all_settings():
    out = {r["key"]: r["value"] for r in rows("SELECT * FROM settings")}
    m = mongo()
    if m is not None:
        try:
            for d in m.settings.find(): out[d["_id"]] = d.get("value")
        except Exception: pass
    return {k: v for k, v in out.items() if not k.startswith("kv:")}
