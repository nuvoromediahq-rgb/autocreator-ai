import os
from cryptography.fernet import Fernet
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _fernet():
    key = os.environ.get("FERNET_KEY", "").strip()
    if not key:
        # Local-dev fallback: generate a key file (gitignored). In production set FERNET_KEY env.
        p = os.path.join(ROOT, "data", ".fernet_key")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p): key = open(p).read().strip()
        else:
            key = Fernet.generate_key().decode()
            open(p, "w").write(key); os.chmod(p, 0o600)
            print("WARNING: FERNET_KEY env not set; generated local data/.fernet_key (dev only)")
    return Fernet(key.encode())

def encrypt(s): return _fernet().encrypt(s.encode()).decode() if s else None
def decrypt(s): return _fernet().decrypt(s.encode()).decode() if s else None
