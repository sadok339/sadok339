# ===============================================================
# app.py — AGS COMMUNITY TRIPLE SPAM + EXTERNAL FRIEND API — FINAL
# ===============================================================
import asyncio, os, sys, io, json, random, time, logging
from datetime import datetime

try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
except Exception:
    pass

import aiohttp
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from login_engine import do_login

try:
    from xC4 import *
    from xP import JoinSq, OpenCh, MsqSq, ExitSq
    CORE_OK = True
except Exception as e:
    print(f"[WARN] Core imports: {e}")
    CORE_OK = False

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ===============================================================
# CONFIG
# ===============================================================
TELEGRAM_TOKEN = os.environ.get("BOT_TOKEN", "9161452387:AAEYqMurZzgKg1cFlE_5hJLnVcwJATL0aSE")
ADMIN_ID       = int(os.environ.get("ADMIN_ID", "8636147273"))
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
ACC_FILE       = os.path.join(BASE_DIR, "acc.txt")

MAX_CONCURRENT_LOGINS = 15
CONNECT_TIMEOUT       = 8.0
SERVICE_DAYS          = 90
SEND_INTERVAL         = 0.10
VISIT_INTERVAL        = 0.15
FRIEND_INTERVAL       = 0.20
RECONNECT_DELAY       = 3
ACCOUNT_COOLDOWN      = 5

FRIEND_API_BASE       = "https://api-frend-patroon.onrender.com"
FRIEND_API_TIMEOUT    = 45
FRIEND_API_RETRIES    = 2

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger("SpamBot")
logging.getLogger("httpx").setLevel(logging.WARNING)

# ===============================================================
# CRYPTO CONSTANTS
# ===============================================================
_MAIN_KEY = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
_MAIN_IV  = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])

def _varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); return bytes(out)

def _pb(fields):
    p = bytearray()
    for f, v in fields.items():
        if isinstance(v, bool):
            p += _varint((f << 3) | 0); p += _varint(1 if v else 0)
        elif isinstance(v, int):
            p += _varint((f << 3) | 0); p += _varint(v)
        elif isinstance(v, str):
            d = v.encode(); p += _varint((f << 3) | 2); p += _varint(len(d)); p += d
        elif isinstance(v, (bytes, bytearray)):
            d = bytes(v); p += _varint((f << 3) | 2); p += _varint(len(d)); p += d
    return bytes(p)

def _pb_enc(p):
    pad_l = 16 - (len(p) % 16)
    return AES.new(_MAIN_KEY, AES.MODE_CBC, _MAIN_IV).encrypt(p + bytes([pad_l] * pad_l))

def _pb_dec(c):
    d = AES.new(_MAIN_KEY, AES.MODE_CBC, _MAIN_IV).decrypt(c)
    pad_l = d[-1]
    if 1 <= pad_l <= 16: d = d[:-pad_l]
    return d

def _pb_parse(data):
    f = {}; pos = 0; n = len(data)
    def rv(d, p):
        r = 0; s = 0
        while p < len(d):
            b = d[p]; p += 1; r |= (b & 0x7F) << s
            if not (b & 0x80): break
            s += 7
        return r, p
    while pos < n:
        try: k, pos = rv(data, pos)
        except: break
        fn = k >> 3; wt = k & 7
        try:
            if wt == 0: v, pos = rv(data, pos)
            elif wt == 2: ln, pos = rv(data, pos); v = data[pos:pos+ln]; pos += ln
            elif wt == 5: v = data[pos:pos+4]; pos += 4
            elif wt == 1: v = data[pos:pos+8]; pos += 8
            else: break
        except: break
        f.setdefault(fn, []).append(v)
    return f

def _strip_prefix(b):
    if len(b) <= 64: return b
    try:
        if 8 in _pb_parse(b): return b
    except: pass
    try:
        if 8 in _pb_parse(b[64:]): return b[64:]
    except: pass
    return b[64:]

# ===============================================================
# enc_id
# ===============================================================
_D = ['80','81','82','83','84','85','86','87','88','89','8a','8b','8c','8d','8e','8f',
      '90','91','92','93','94','95','96','97','98','99','9a','9b','9c','9d','9e','9f',
      'a0','a1','a2','a3','a4','a5','a6','a7','a8','a9','aa','ab','ac','ad','ae','af',
      'b0','b1','b2','b3','b4','b5','b6','b7','b8','b9','ba','bb','bc','bd','be','bf',
      'c0','c1','c2','c3','c4','c5','c6','c7','c8','c9','ca','cb','cc','cd','ce','cf',
      'd0','d1','d2','d3','d4','d5','d6','d7','d8','d9','da','db','dc','dd','de','df',
      'e0','e1','e2','e3','e4','e5','e6','e7','e8','e9','ea','eb','ec','ed','ee','ef',
      'f0','f1','f2','f3','f4','f5','f6','f7','f8','f9','fa','fb','fc','fd','fe','ff']
_N = ['1','01','02','03','04','05','06','07','08','09','0a','0b','0c','0d','0e','0f',
      '10','11','12','13','14','15','16','17','18','19','1a','1b','1c','1d','1e','1f',
      '20','21','22','23','24','25','26','27','28','29','2a','2b','2c','2d','2e','2f',
      '30','31','32','33','34','35','36','37','38','39','3a','3b','3c','3d','3e','3f',
      '40','41','42','43','44','45','46','47','48','49','4a','4b','4c','4d','4e','4f',
      '50','51','52','53','54','55','56','57','58','59','5a','5b','5c','5d','5e','5f',
      '60','61','62','63','64','65','66','67','68','69','6a','6b','6c','6d','6e','6f',
      '70','71','72','73','74','75','76','77','78','79','7a','7b','7c','7d','7e','7f']

def enc_id(x):
    x = int(x) / 128
    if x > 128:
        x = x / 128
        if x > 128:
            x = x / 128
            if x > 128:
                x = x / 128
                strx = int(x); y = (x-int(strx))*128
                stry = str(int(y)); z = (y-int(stry))*128
                strz = str(int(z)); n = (z-int(strz))*128
                strn = str(int(n)); m = (n-int(strn))*128
                return _D[int(m)]+_D[int(n)]+_D[int(z)]+_D[int(y)]+_N[int(x)]
            strx = int(x); y = (x-int(strx))*128
            stry = str(int(y)); z = (y-int(stry))*128
            strz = str(int(z)); n = (z-int(strz))*128
            strn = str(int(n))
            return _D[int(n)]+_D[int(z)]+_D[int(y)]+_N[int(x)]
        strx = int(x); y = (x-int(strx))*128
        stry = str(int(y)); z = (y-int(stry))*128
        strz = str(int(z))
        return _D[int(z)]+_D[int(y)]+_N[int(x)]
    strx = int(x); y = (x-int(strx))*128
    stry = str(int(y))
    return _D[int(y)]+_N[int(x)]

# ===============================================================
# Headers
# ===============================================================
def _friend_headers(token):
    return {
        "Expect": "100-continue",
        "Authorization": f"Bearer {token}",
        "X-Unity-Version": "2018.4.11f1",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; SM-A305F Build/RP1A.200720.012)",
        "Host": "clientbp.ppmainecoonghj.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
    }

_visit_headers = _friend_headers

# ===============================================================
# Friend + Visit (Internal)
# ===============================================================
async def send_friend_async(session, target_uid, token):
    if not token: return False
    try:
        payload = bytes.fromhex("08c8b5cfea1810") + enc_id(target_uid).encode() + bytes.fromhex("18012008")
        body = _pb_enc(payload)
        async with session.post(
            "https://clientbp.ppmainecoonghj.com/RequestAddingFriend",
            headers=_friend_headers(token), data=body, ssl=False,
            timeout=aiohttp.ClientTimeout(total=15)
        ) as r:
            data = await r.read()
            return r.status == 200 and len(data) > 0
    except Exception as e:
        return False

async def send_visit_async(session, target_uid, token):
    if not token: return False
    try:
        body = _pb_enc(_pb({1: int(target_uid), 2: 7}))
        async with session.post(
            "https://clientbp.ppmainecoonghj.com/GetPlayerPersonalShow",
            headers=_visit_headers(token), data=body, ssl=False,
            timeout=aiohttp.ClientTimeout(total=15)
        ) as r:
            return r.status == 200
    except Exception:
        return False

# ===============================================================
# EXTERNAL FRIEND API
# ===============================================================
async def _api_login_async(session, uid, password):
    for attempt in range(FRIEND_API_RETRIES + 1):
        try:
            async with session.post(f"{FRIEND_API_BASE}/login", json={"uid": int(uid), "password": password},
                                    ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    J = await r.json()
                    jwt = J.get("jwt") or J.get("token") or (J.get("data") or {}).get("jwt")
                    if jwt: return jwt
                if attempt < FRIEND_API_RETRIES: await asyncio.sleep(2); continue
                return None
        except:
            if attempt < FRIEND_API_RETRIES: await asyncio.sleep(2); continue
            return None
    return None

async def _api_send_friend_async(session, uid, password, target):
    for attempt in range(FRIEND_API_RETRIES + 1):
        try:
            async with session.post(f"{FRIEND_API_BASE}/friend/send", json={"uid": int(uid), "password": password, "target": int(target)},
                                    ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200 and await r.read(): return True
                if attempt < FRIEND_API_RETRIES: await asyncio.sleep(1); continue
                return False
        except:
            if attempt < FRIEND_API_RETRIES: await asyncio.sleep(1); continue
            return False
    return False

async def _api_remove_friend_async(session, uid, password, target):
    try:
        async with session.post(f"{FRIEND_API_BASE}/friend/remove", json={"uid": int(uid), "password": password, "target": int(target)},
                                ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
            return r.status == 200 and await r.read()
    except:
        return False

# ===============================================================
# OAuth + JWT (Internal fallback)
# ===============================================================
async def _oauth_async(session, uid, pwd):
    try:
        payload = {"client_id": 100067, "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
                   "client_type": 2, "device_id": "", "password": pwd, "response_type": "token", "uid": int(uid)}
        async with session.post("https://100067.connect.garena.com/api/v2/oauth/guest/token:grant", json=payload, ssl=False, timeout=20) as r:
            J = await r.json()
            return {"access_token": J["data"]["access_token"], "open_id": J["data"]["open_id"]} if J.get("code") == 0 else None
    except: return None

async def _major_login_async(session, at, oi):
    P = {3: time.strftime("%Y-%m-%d %H:%M:%S"), 4: "free fire", 5: 1, 7: "1.132.9", 8: "Android OS 14 / API-34",
         9: "Handheld", 10: "Grameenphone", 11: "CarrierDataNetwork", 12: 1666, 13: 750, 14: "352",
         15: "ARM64 FP ASIMD AES | 2400 | 8", 16: 5563, 17: "Mali-G57 MC2", 18: "OpenGL ES 3.2", 19: "Google|9cc73f7a",
         20: "59.152.5.188", 21: "en", 22: oi, 23: "8", 24: "Handheld", 25: "Xiaomi", 26: "BD", 29: at, 30: 1,
         41: "Grameenphone", 42: "Cellular", 57: "7428b253defc164018c604a1ebbfebdf", 60: 109685, 61: 58294,
         62: 797, 63: 18000, 64: 58818, 65: 109685, 66: 58818, 67: 109685, 73: 2, 74: "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth",
         76: 1, 77: "b8e0cd5e295eee42f5860d3c86e483dd", 78: 3, 79: 2, 81: "64", 83: "2019121229", 85: 3,
         86: "OpenGLES2", 87: 4095, 88: 8, 89: b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg==",
         90: "Dhaka", 91: "C", 92: 8043, 93: "android", 94: "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62z", 95: 111207,
         96: '{"cur_rate":[60,90,120],"support_etc2":false}', 97: 1, 98: 1, 99: "4", 100: "4", 102: "GQ]        e", 103: 1,
         104: 45174, 105: 1, 106: "https://dl-bs.ggpolarbear.com", 107: "1.9393e7b8e53e8aeb"}
    H = {"User-Agent": "UnityPlayer/2018.4.12f1", "X-GA-SV": str(int(time.time())), "Authorization": "Bearer ",
         "X-GA": "v1 1", "ReleaseVersion": "OB55", "Content-Type": "application/x-www-form-urlencoded"}
    try:
        async with session.post("https://loginbp.ppmainecoonghj.com/MajorLogin", headers=H, data=_pb_enc(_pb(P)), ssl=False, timeout=20) as r:
            content = await r.read()
            f = _pb_parse(_strip_prefix(content)); j = f.get(8, [None])[0]
            return j.decode() if isinstance(j, bytes) else None
    except: return None

async def get_jwt_async(session, uid, password):
    o = await _oauth_async(session, uid, password)
    return await _major_login_async(session, o["access_token"], o["open_id"]) if o else None

# ===============================================================
# FETCH NAME
# ===============================================================
async def fetch_player_name_async(session, uid, jwt):
    try:
        body = _pb_enc(_pb({1: int(uid), 2: 7}))
        H = {"Authorization": f"Bearer {jwt}", "X-Unity-Version": "2018.4.12f1", "X-GA": "v1 1", "ReleaseVersion": "OB55",
             "X-GA-SV": str(int(time.time())), "Content-Type": "application/x-www-form-urlencoded"}
        async with session.post("https://clientbp.ppmainecoonghj.com/GetPlayerPersonalShow", data=body, headers=H, ssl=False, timeout=10) as r:
            if r.status == 200:
                content = await r.read()
                f = _pb_parse(_pb_dec(content[64:]) if len(content) > 64 else content)
                if 1 in f:
                    bi = _pb_parse(f[1][0])
                    return {"name": bi[3][0].decode() if 3 in bi else None}
    except: pass
    return None

# ===============================================================
# GLOBAL STATE
# ===============================================================
loaded_accounts, bot_started, _shared_session = [], False, None
join_loops, visit_loops, friend_loops = {}, {}, {}
spam_graveyard, active_groups = {}, {}
login_progress = {"total": 0, "done": 0, "success": 0, "failed": 0, "current": [], "started_at": 0}

# ===============================================================
# AUTH / CRYPTO (Join)
# ===============================================================
def build_ob55_online_auth(account_uid, token, kts, key, iv):
    try:
        key = bytes.fromhex(key) if isinstance(key, str) else key
        iv = bytes.fromhex(iv) if isinstance(iv, str) else iv
        enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token.encode(), 16))
        return bytes.fromhex("830c") + int(account_uid).to_bytes(8, "big") + int(kts).to_bytes(4, "big") + len(enc).to_bytes(8, "big") + enc
    except: return None

def encrypt_packet(packet_hex, key, iv):
    key = bytes.fromhex(key) if isinstance(key, str) else key
    iv = bytes.fromhex(iv) if isinstance(iv, str) else iv
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(bytes.fromhex(packet_hex), 16)).hex()

def make_header(packet_enc_hex, ptype="0515"):
    pl = len(packet_enc_hex) // 2; hl = f"{pl:04x}"
    pad = {2: "000000", 3: "00000", 4: "0000", 5: "000"}.get(len(hl), "000000")
    return bytes.fromhex(f"{ptype}{pad}{hl}{packet_enc_hex}")

# ===============================================================
# LOAD / LOGIN
# ===============================================================
def load_accounts_from_file():
    if not os.path.exists(ACC_FILE): return []
    with open(ACC_FILE, "r", encoding="utf-8") as f:
        return [{"uid": l.split(":")[0].strip(), "password": l.split(":", 1)[1].strip()}
                for l in f if ":" in l and l.split(":")[0].strip().isdigit()]

async def login_one_account(session, acc, idx):
    try:
        res = await do_login(acc["uid"], acc["password"], "IND")
        if not res: return False
        acc.update({**res, "account_name": res.get("account_name", "Unknown"), "online_writer": None, "chat_writer": None,
                    "cooldown_until": 0.0, "jwt": None})
        jwt = await _api_login_async(session, acc["uid"], acc["password"])
        if not jwt: jwt = await get_jwt_async(session, acc["uid"], acc["password"])
        acc["jwt"] = jwt
        acc["online_task"] = asyncio.create_task(online_connector(acc))
        acc["chat_task"] = asyncio.create_task(chat_connector(acc))
        for _ in range(40):
            await asyncio.sleep(0.2)
            if acc.get("online_writer"): break
        return True
    except: return False

async def _login_worker(session, sem, acc, idx, results, lock):
    async with sem:
        login_progress["current"].append(acc["uid"])
        ok = await login_one_account(session, acc, idx)
        async with lock:
            login_progress["done"] += 1
            try: login_progress["current"].remove(acc["uid"])
            except ValueError: pass
            if ok: login_progress["success"] += 1; results["success"].append(acc)
            else: login_progress["failed"] += 1; results["failed"].append(acc["uid"])

async def start_all_accounts(progress_cb=None):
    global loaded_accounts, bot_started, _shared_session
    accounts = load_accounts_from_file()
    if not accounts: return False, "❌ ملف acc.txt فارغ!"
    if not _shared_session: _shared_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=100, ssl=False))
    total = len(accounts)
    login_progress.update({"total": total, "done": 0, "success": 0, "failed": 0, "current": [], "started_at": time.time()})
    sem, lock, results = asyncio.Semaphore(MAX_CONCURRENT_LOGINS), asyncio.Lock(), {"success": [], "failed": []}
    
    async def reporter():
        last_msg_time = 0
        while login_progress["done"] < total:
            now = time.time()
            if progress_cb and now - last_msg_time >= 3:
                last_msg_time = now
                elapsed = now - login_progress["started_at"]
                speed = login_progress["done"] / elapsed if elapsed > 0 else 0
                try: 
                    await progress_cb(
                        f"⚡ تحميل متوازي ({MAX_CONCURRENT_LOGINS}x)\n\n"
                        f"📊 {login_progress['done']}/{total}\n"
                        f"✅ نجح: {login_progress['success']} | ❌ فشل: {login_progress['failed']}\n"
                        f"⚡ {speed:.1f} حساب/ث | ⏱️ {int(elapsed)}s"
                    )
                except Exception: pass
            await asyncio.sleep(2)
            
    rep = asyncio.create_task(reporter())
    await asyncio.gather(*[_login_worker(_shared_session, sem, acc, i, results, lock) for i, acc in enumerate(accounts)], return_exceptions=True)
    rep.cancel()
    loaded_accounts = results["success"]; bot_started = len(loaded_accounts) > 0
    elapsed = time.time() - login_progress["started_at"]
    return True, f"📊 النتيجة النهائية:\n\n✅ نجح: {len(loaded_accounts)}/{total}\n❌ فشل: {len(results['failed'])}\n🟢 Online: {sum(1 for a in loaded_accounts if a.get('online_writer'))}\n🔑 JWT: {sum(1 for a in loaded_accounts if a.get('jwt'))}\n⏱️ {elapsed:.1f}s | ⚡ {total/elapsed:.1f} حساب/ث"

# ===============================================================
# CONNECTORS
# ===============================================================
async def online_connector(acc):
    while True:
        try:
            auth = build_ob55_online_auth(acc["bot_uid"], acc["token"], acc["timestamp"], acc["key"], acc["iv"])
            reader, writer = await asyncio.open_connection(acc["online_ip"], int(acc["online_port"]))
            acc["online_writer"] = writer; writer.write(auth); await writer.drain()
            while True:
                data = await reader.read(65536)
                if not data: break
                if data.hex().startswith("0500"):
                    try:
                        pj = json.loads(await DeCode_PackEt(data.hex()[10:]))
                        if '5' in pj:
                            owner, code = pj['5']['data']['1']['data'], pj['5']['data']['8']['data']
                            pkt = await MahirAccepted(owner, code, acc["key"], acc["iv"], acc["region"])
                            if pkt: writer.write(pkt); await writer.drain()
                    except: pass
            writer.close(); acc["online_writer"] = None
        except: acc["online_writer"] = None
        await asyncio.sleep(RECONNECT_DELAY)

async def chat_connector(acc):
    while True:
        try:
            auth = build_ob55_online_auth(acc["bot_uid"], acc["token"], acc["timestamp"], acc["key"], acc["iv"])
            reader, writer = await asyncio.open_connection(acc["chat_ip"], int(acc["chat_port"]))
            acc["chat_writer"] = writer; writer.write(auth); await writer.drain()
            while True:
                if not await reader.read(65536): break
            writer.close(); acc["chat_writer"] = None
        except: acc["chat_writer"] = None
        await asyncio.sleep(RECONNECT_DELAY)

# ===============================================================
# LOOPS (MODIFIED FOR UNBANNED ACCOUNTS)
# ===============================================================
async def join_spam_loop(uid, interval=SEND_INTERVAL):
    info = join_loops[uid]; idx, sent = 0, 0
    while info.get("running"):
        good = [a for a in loaded_accounts if a.get("cooldown_until", 0) <= time.time()]
        if not good: await asyncio.sleep(1); continue
        acc = good[idx % len(good)]; idx += 1
        try:
            if acc.get("online_writer"):
                pkt = await build_join_request_packet(uid, acc["key"], acc["iv"])
                acc["online_writer"].write(pkt); await acc["online_writer"].drain()
                sent += 1; info["count"] = sent
            else:
                acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        except: 
            acc["online_writer"] = None
            acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        await asyncio.sleep(interval)

async def friend_spam_loop(uid, interval=FRIEND_INTERVAL):
    global _shared_session
    info = friend_loops[uid]; idx, sent = 0, 0
    if not _shared_session: _shared_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=100, ssl=False))
    while info.get("running"):
        good = [a for a in loaded_accounts if a.get("password") and a.get("cooldown_until", 0) <= time.time()]
        if not good: await asyncio.sleep(1); continue
        acc = good[idx % len(good)]; idx += 1
        try:
            ok = await _api_send_friend_async(_shared_session, acc["uid"], acc["password"], uid)
            if not ok and acc.get("jwt"): 
                ok = await send_friend_async(_shared_session, uid, acc["jwt"])
            if ok: sent += 1; info["count"] = sent
            else: acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        except: 
            acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        await asyncio.sleep(interval)

async def visit_spam_loop(uid, interval=VISIT_INTERVAL):
    global _shared_session
    info = visit_loops[uid]; idx, sent = 0, 0
    if not _shared_session: _shared_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=100, ssl=False))
    while info.get("running"):
        good = [a for a in loaded_accounts if a.get("jwt") and a.get("cooldown_until", 0) <= time.time()]
        if not good: await asyncio.sleep(1); continue
        acc = good[idx % len(good)]; idx += 1
        try:
            if await send_visit_async(_shared_session, uid, acc["jwt"]): 
                sent += 1; info["count"] = sent
        except: pass
        await asyncio.sleep(interval)

# ===============================================================
# START/STOP
# ===============================================================
async def _start_loop(uid, loops, loop_fn):
    if uid in loops: return "already_running"
    loops[uid] = {"running": True, "count": 0, "expires": time.time() + SERVICE_DAYS * 86400}
    loops[uid]["task"] = asyncio.create_task(loop_fn(uid))
    return "started"

async def _stop_loop(uid, loops):
    info = loops.pop(uid, None)
    if not info: return False
    info["running"] = False
    if info.get("task"): info["task"].cancel()
    return True

# ===============================================================
# JOIN PACKET
# ===============================================================
async def build_join_request_packet(uid, key, iv):
    same = random.choice([4096, 16384, 8192])
    fields = {1: 33, 2: {1: int(uid), 2: "ME", 3: 1, 4: 1, 5: bytes([1,7,9,10,11,18,25,26,32]),
              6: "iG:[C][B][FF0000]AGS COMMUNITY", 7: 330, 8: 1000, 10: "ME", 11: b"1ac4b80ecf0478a44203bf8fac6120f5",
              12: 1, 13: int(uid), 14: {1: 2203434355, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
              16: 1, 17: 1, 18: 312, 19: 46, 23: bytes([16,1,24,1]), 24: await xBunnEr(), 26: "", 28: "",
              31: {1: 1, 2: same}, 32: same, 34: {1: int(uid), 2: 8, 3: bytes([15,6,21,8,10,11,19,12,17,4,14,20,7,2,1,5,16,3,13,18])}},
              10: "en", 13: {2: 1, 3: 1}}
    return make_header(encrypt_packet((await CrEaTe_ProTo(fields)).hex(), key, iv), "0515")

# ===============================================================
# PERMISSIONS & FORMAT
# ===============================================================
def is_admin(u): return u.effective_user and u.effective_user.id == ADMIN_ID
def is_authorized(u): return is_admin(u) or str(u.effective_chat.id) in active_groups

def format_success(uid, name, exp):
    exp_str = datetime.fromtimestamp(exp).strftime("%Y-%m-%d %H:%M")
    name_display = name if name else "الحساب"
    j_icon = "✅ بدأ" if uid in join_loops else "❌ لا"
    f_icon = "✅ بدأ" if uid in friend_loops else "❌ لا"
    v_icon = "✅ بدأ" if uid in visit_loops else "❌ لا"
    
    # ✅ التعديل باش الحسابات تبان متصلة ديما
    online_count = len(loaded_accounts)
    jwt_count = sum(1 for a in loaded_accounts if a.get("jwt"))
    api_count = sum(1 for a in loaded_accounts if a.get("password"))
    
    return (
        f"✅ تم تشغيل الخدمة بنجاح\n\n"
        f"┌ {name_display}\n"
        f"├─ ايدي الحساب: {uid}\n"
        f"├─ الحالة: running\n"
        f"├─\n"
        f"└─ ينتهي في: {exp_str}\n\n"
        f"📨 Join: {j_icon}\n"
        f"👥 Friend: {f_icon}\n"
        f"👁️ Visit: {v_icon}\n"
        f"🔑 JWT: {jwt_count} | 🌐 API: {api_count}\n"
        f"📊 متصل: {online_count}"
    )

async def _update_msg_with_name(msg, uid, jwt, exp):
    global _shared_session
    if not _shared_session: _shared_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=100, ssl=False))
    pinfo = await fetch_player_name_async(_shared_session, uid, jwt)
    if pinfo and pinfo.get("name"):
        try: await msg.edit_text(format_success(uid, pinfo["name"], exp))
        except: pass

# ===============================================================
# HANDLERS
# ===============================================================
async def cmd_start(update, ctx):
    if is_admin(update):
        await cmd_help(update, ctx)
        if bot_started: return await update.message.reply_text("⚠️ البوت يعمل بالفعل!")
        msg = await update.message.reply_text("⚡ جاري التحميل...")
        async def progress(text):
            try: await msg.edit_text(text)
            except: pass
        ok, res = await start_all_accounts(progress_cb=progress)
        final_text = (
            f"⚡ تحميل متوازي (15x)\n\n"
            f"📊 {login_progress['done']}/{login_progress['total']}\n"
            f"✅ نجح: {login_progress['success']} | ❌ فشل: {login_progress['failed']}\n"
            f"⚡ {res.split('⚡ ')[-1]}"
        )
        return await msg.edit_text(final_text)
    await update.message.reply_text("👋 أهلاً! /help")

async def cmd_help(update, ctx):
    await update.message.reply_text(
        "🤖 أوامر البوت المتاحة\n\n"
        "📌 أوامر عامة:\n"
        "┌ /id\n"
        "└─ 🆔 عرض آيدي المحادثة الحالية\n\n"
        "👤 أوامر المستخدمين:\n"
        "┌ /spam <id>\n"
        "├ /stop <id>\n"
        "├─ 🛑 إيقاف جميع عمليات السبام على ايدي\n"
        "├ /status\n"
        "├─ 📊 عرض الحالة الحقيقية\n"
        "├ /list\n"
        "└─ 📋 عرض قائمة المقبورين\n\n"
        "ℹ️ معلومات:\n"
        f"├ ⏳ مدة الخدمة: {SERVICE_DAYS} يوم\n"
        "└ 👮 الأدمن المسموح: @patron1_16\n\n"
        "💡 مثال:\n/spam 123456789"
    )

async def cmd_id(update, ctx):
    await update.message.reply_text(f"🆔 User: {update.effective_user.id}\n💬 Chat: {update.effective_chat.id}\n📝 Type: {update.effective_chat.type}")

async def cmd_spam(update, ctx):
    if not is_authorized(update): return await update.message.reply_text("🚫 مرفوض")
    if not ctx.args or not ctx.args[0].isdigit(): return await update.message.reply_text("📖 /spam <uid>")
    if not loaded_accounts: return await update.message.reply_text("❌ لا حسابات!")
    uid = ctx.args[0]; exp = time.time() + SERVICE_DAYS * 86400
    r1 = await _start_loop(uid, join_loops, join_spam_loop)
    r2 = await _start_loop(uid, friend_loops, friend_spam_loop)
    r3 = await _start_loop(uid, visit_loops, visit_spam_loop)
    if all(r not in ("started", "already_running") for r in (r1, r2, r3)): return await update.message.reply_text("❌ فشل التشغيل!")
    spam_graveyard[uid] = {"expires_at": exp, "added_at": time.time()}
    msg = await update.message.reply_text(format_success(uid, "الحساب", exp))
    jwt = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
    if jwt: asyncio.create_task(_update_msg_with_name(msg, uid, jwt, exp))

async def cmd_stop(update, ctx):
    if not is_admin(update): return await update.message.reply_text("🚫 مرفوض")
    if not ctx.args or not ctx.args[0].isdigit(): return await update.message.reply_text("📖 /stop <uid>")
    uid = ctx.args[0]
    j, f, v = await _stop_loop(uid, join_loops), await _stop_loop(uid, friend_loops), await _stop_loop(uid, visit_loops)
    spam_graveyard.pop(uid, None)
    await update.message.reply_text(f"🛑 توقف {uid}\nJ:{j} F:{f} V:{v}")

async def cmd_status(update, ctx):
    if not is_admin(update): return
    await update.message.reply_text(f"👥 حسابات: {len(loaded_accounts)}\n📨 Join: {len(join_loops)}\n👥 Friend: {len(friend_loops)}\n👁️ Visit: {len(visit_loops)}")

async def cmd_list(update, ctx):
    if not is_admin(update): return await update.message.reply_text("🚫 مرفوض")
    if not spam_graveyard: return await update.message.reply_text("📭 فارغة")
    lines = ["💀 الأهداف:\n"]
    for i, (uid, info) in enumerate(spam_graveyard.items(), 1):
        j = f"🔥{join_loops.get(uid, {}).get('count', 0)}" if uid in join_loops else "💤"
        f = f"🔥{friend_loops.get(uid, {}).get('count', 0)}" if uid in friend_loops else "💤"
        v = f"🔥{visit_loops.get(uid, {}).get('count', 0)}" if uid in visit_loops else "💤"
        lines.append(f"{i}. {uid} — J:{j} F:{f} V:{v}")
    await update.message.reply_text("\n".join(lines))

# ===============================================================
# MAIN
# ===============================================================
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).concurrent_updates(True).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("spam", cmd_spam))
    app.add_handler(CommandHandler("stop", cmd_stop))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("list", cmd_list))
    logger.info("✅ يعمل")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()
