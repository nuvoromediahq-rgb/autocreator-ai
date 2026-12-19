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
"""

def init():
    with conn() as c: c.executescript(SCHEMA)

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
    r = one("SELECT value FROM settings WHERE key=?", (k,))
    return r["value"] if r else default

def set_setting(k, v):
    execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, str(v)))
