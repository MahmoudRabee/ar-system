"""فك/تشفير صيغة enc2 (AES-256-GCM + PBKDF2-SHA256 600k) — أداة اختبار للبيانات الوهمية بس."""
import base64, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
ITER = {"enc1": 100000, "enc2": 600000}
_cache = {}
def key(pw, salt, it):
    k = (pw, salt, it)
    if k not in _cache:
        _cache[k] = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=base64.b64decode(salt), iterations=it).derive(pw.encode())
    return _cache[k]
def dec(s, pw):
    p = s.strip().split(".")
    if p[0] == "plain": return json.loads(base64.b64decode(p[1]).decode())
    k = key(pw, p[1], ITER[p[0]])
    return json.loads(AESGCM(k).decrypt(base64.b64decode(p[2]), base64.b64decode(p[3]), None).decode())
def enc(obj, pw, salt=None):
    salt = salt or base64.b64encode(os.urandom(16)).decode()
    iv = os.urandom(12)
    ct = AESGCM(key(pw, salt, 600000)).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), None)
    return "enc2." + salt + "." + base64.b64encode(iv).decode() + "." + base64.b64encode(ct).decode()
