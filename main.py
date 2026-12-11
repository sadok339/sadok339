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

import requests
import aiohttp
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from login_engine import do_login

try:
    from xC4 import *
    from xP import JoinSq, OpenCh, MsqSq, ExitSq
    from Pb2 import DEcwHisPErMsG_pb2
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
            logger.debug(f"[FRIEND] status={r.status} len={len(data)} target={target_uid}")
            return r.status == 200 and len(data) > 0
    except Exception as e:
        logger.warning(f"[FRIEND] err: {e}")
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
def _api_login(uid, password):
    for attempt in range(FRIEND_API_RETRIES + 1):
        try:
            R = requests.post(
                f"{FRIEND_API_BASE}/login",
                json={"uid": int(uid), "password": password},
                timeout=FRIEND_API_TIMEOUT, verify=False
            )
            if R.status_code != 200:
                logger.warning(f"[API_LOGIN] {uid}: HTTP {R.status_code} — {R.text[:100]}")
                if attempt < FRIEND_API_RETRIES:
                    time.sleep(2); continue
                return None
            J = R.json()
            jwt = J.get("jwt") or J.get("token") or (J.get("data") or {}).get("jwt")
            if not jwt:
                logger.warning(f"[API_LOGIN] {uid}: no jwt — {str(J)[:120]}")
                return None
            return jwt
        except Exception as e:
            logger.warning(f"[API_LOGIN] {uid} attempt {attempt+1}: {e}")
            if attempt < FRIEND_API_RETRIES:
                time.sleep(2); continue
            return None
    return None

async def _api_login_async(uid, password):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _api_login, uid, password)

def _api_send_friend(uid, password, target):
    for attempt in range(FRIEND_API_RETRIES + 1):
        try:
            R = requests.post(
                f"{FRIEND_API_BASE}/friend/send",
                json={"uid": int(uid), "password": password, "target": int(target)},
                timeout=FRIEND_API_TIMEOUT, verify=False
            )
            if R.status_code == 200 and R.content:
                return True
            if attempt < FRIEND_API_RETRIES:
                time.sleep(1); continue
            return False
        except Exception as e:
            logger.warning(f"[API_FRIEND] {uid}->{target} attempt {attempt+1}: {e}")
            if attempt < FRIEND_API_RETRIES:
                time.sleep(1); continue
            return False
    return False

async def _api_send_friend_async(uid, password, target):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _api_send_friend, uid, password, target)

def _api_remove_friend(uid, password, target):
    try:
        R = requests.post(
            f"{FRIEND_API_BASE}/friend/remove",
            json={"uid": int(uid), "password": password, "target": int(target)},
            timeout=FRIEND_API_TIMEOUT, verify=False
        )
        return R.status_code == 200 and R.content
    except Exception as e:
        logger.warning(f"[API_REMOVE] {uid}->{target}: {e}")
        return False

async def _api_remove_friend_async(uid, password, target):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _api_remove_friend, uid, password, target)

# ===============================================================
# OAuth + JWT (Internal fallback)
# ===============================================================
def _oauth(uid, pwd):
    url = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    H = {
        "User-Agent": "GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)",
        "Content-Type": "application/json; charset=utf-8",
    }
    payload = {
        "client_id": 100067,
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_type": 2,
        "device_id": "",
        "password": pwd,
        "response_type": "token",
        "uid": int(uid),
    }
    try:
        R = requests.post(url, headers=H, json=payload, verify=False, timeout=20)
    except Exception as e:
        logger.warning(f"[OAUTH] {uid}: {e}")
        return None
    if R.status_code not in (200, 201):
        logger.warning(f"[OAUTH] {uid}: HTTP {R.status_code} — {R.text[:120]}")
        return None
    try:
        J = R.json()
    except Exception:
        logger.warning(f"[OAUTH] {uid}: invalid JSON")
        return None
    if J.get("code") != 0:
        logger.warning(f"[OAUTH] {uid}: code={J.get('code')} msg={J.get('message')}")
        return None
    d = J.get("data", {})
    at = d.get("access_token")
    oi = d.get("open_id")
    if not at or not oi:
        logger.warning(f"[OAUTH] {uid}: missing token/open_id")
        return None
    return {"access_token": at, "open_id": oi}

def _major_login(at, oi):
    P = {}
    P[3] = time.strftime("%Y-%m-%d %H:%M:%S"); P[4] = "free fire"; P[5] = 1; P[7] = "1.132.9"
    P[8] = "Android OS 14 / API-34 (UP1A.231005.007/V816.0.15.0.UNQMIXM)"
    P[9] = "Handheld"; P[10] = "Grameenphone"; P[11] = "CarrierDataNetwork"
    P[12] = 1666; P[13] = 750; P[14] = "352"; P[15] = "ARM64 FP ASIMD AES | 2400 | 8"
    P[16] = 5563; P[17] = "Mali-G57 MC2"
    P[18] = "OpenGL ES 3.2 v1.r32p1-01eac0.0a0b917d9265b4c01be9925306306139"
    P[19] = "Google|9cc73f7a-91f6-40f6-87ec-5b67e597eb8c"; P[20] = "59.152.5.188"
    P[21] = "en"; P[22] = oi; P[23] = "8"; P[24] = "Handheld"
    P[25] = "Xiaomi 2312DRAABI"; P[26] = "BD"; P[29] = at; P[30] = 1
    P[41] = "Grameenphone"; P[42] = "Cellular"
    P[57] = "7428b253defc164018c604a1ebbfebdf"
    P[60] = 109685; P[61] = 58294; P[62] = 797; P[63] = 18000; P[64] = 58818; P[65] = 109685
    P[66] = 58818; P[67] = 109685; P[73] = 2
    P[74] = "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/lib/arm64"
    P[76] = 1
    P[77] = "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/base.apk"
    P[78] = 3; P[79] = 2; P[81] = "64"; P[83] = "2019121229"; P[85] = 3; P[86] = "OpenGLES2"
    P[87] = 4095; P[88] = 8
    P[89] = b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg=="
    P[90] = "Dhaka"; P[91] = "C"; P[92] = 8043; P[93] = "android"
    P[94] = "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62zQU2tZFJN91kBUICAlZ5yujshLKvjlk/KiShfKfis8EeB1PMhFHIodWPncZC4fCHYF3TcTwNj95aWY/S3"
    P[95] = 111207; P[96] = '{"cur_rate":[60,90,120],"support_etc2":false}'
    P[97] = 1; P[98] = 1; P[99] = "4"; P[100] = "4"; P[102] = "GQ]        e"; P[103] = 1
    P[104] = 45174; P[105] = 1
    P[106] = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|a4332cb1c1a84e51dd77441e4856ed5a"
    P[107] = "1.9393e7b8e53e8aeb"
    H = {"User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
         "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
         "X-GA-SV": str(int(time.time())), "Authorization": "Bearer ",
         "X-GA": "v1 1", "ReleaseVersion": "OB55",
         "Content-Type": "application/x-www-form-urlencoded",
         "X-Unity-Version": "2018.4.12f1"}
    try:
        R = requests.post("https://loginbp.ppmainecoonghj.com/MajorLogin",
                          headers=H, data=_pb_enc(_pb(P)), verify=False, timeout=20)
    except Exception as e:
        logger.warning(f"[JWT] major_login err: {e}"); return None
    if R.status_code not in (200, 201) or not R.content:
        logger.warning(f"[JWT] major_login HTTP {R.status_code}"); return None
    f = _pb_parse(_strip_prefix(R.content))
    j = f.get(8, [None])[0]
    if isinstance(j, bytes):
        try: return j.decode()
        except: pass
    logger.warning("[JWT] major_login: field 8 (jwt) missing")
    return None

def get_jwt(uid, password):
    try:
        o = _oauth(uid, password)
        if not o: return None
        return _major_login(o["access_token"], o["open_id"])
    except Exception as e:
        logger.error(f"[JWT] {uid}: {e}")
        return None

# ===============================================================
# جلب اسم اللاعب
# ===============================================================
def _smart_decode(raw_bytes):
    try:
        f = _pb_parse(raw_bytes)
        if 1 in f: return f
    except: pass
    for skip in (0, 16, 32, 64):
        try:
            body = raw_bytes[skip:]
            if len(body) % 16 != 0: continue
            f = _pb_parse(_pb_dec(body))
            if 1 in f: return f
        except: pass
    for skip in (16, 32, 64):
        try:
            f = _pb_parse(raw_bytes[skip:])
            if 1 in f: return f
        except: pass
    return None

def fetch_player_name(uid, jwt, server="https://clientbp.ppmainecoonghj.com"):
    try:
        body = _pb_enc(_pb({1: int(uid), 2: 7}))
        H = {"Authorization": f"Bearer {jwt}",
             "X-Unity-Version": "2018.4.12f1",
             "X-GA": "v1 1", "ReleaseVersion": "OB55",
             "X-GA-SV": str(int(time.time())),
             "Content-Type": "application/x-www-form-urlencoded",
             "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"}
        R = requests.post(server + "/GetPlayerPersonalShow",
                          data=body, headers=H, timeout=20, verify=False)
        if R.status_code != 200 or not R.content:
            logger.warning(f"[FETCH_NAME] {uid}: HTTP {R.status_code}")
            return None
        f = _smart_decode(R.content)
        if not f:
            logger.warning(f"[FETCH_NAME] {uid}: decode failed (len={len(R.content)})")
            return None
        bi_list = f.get(1)
        if not bi_list or not isinstance(bi_list[0], bytes):
            return None
        bi_f = _pb_parse(bi_list[0])
        def gv(d, k):
            v = d.get(k)
            if isinstance(v, list): v = v[0] if v else None
            if isinstance(v, bytes):
                try: return v.decode()
                except: return None
            return v
        name = gv(bi_f, 3)
        region = gv(bi_f, 5)
        level = gv(bi_f, 6)
        if not name:
            return None
        return {"name": name, "region": region or "?", "level": level or "?", "uid": str(uid)}
    except Exception as e:
        logger.warning(f"[FETCH_NAME] {uid}: {e}")
        return None

async def fetch_player_name_async(uid, jwt):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, fetch_player_name, uid, jwt)

# ===============================================================
# GLOBAL STATE
# ===============================================================
loaded_accounts = []
bot_started = False

join_loops   = {}
visit_loops  = {}
friend_loops = {}

spam_graveyard = {}
active_groups  = {}
login_progress = {"total": 0, "done": 0, "success": 0, "failed": 0, "current": [], "started_at": 0}
_shared_session = None

# ===============================================================
# AUTH / CRYPTO (Join)
# ===============================================================
def build_ob55_online_auth(account_uid, token, kts, key, iv):
    try:
        if isinstance(key, str):
            key = bytes.fromhex(key) if all(c in '0123456789abcdefABCDEF' for c in key) else key.encode()
        if isinstance(iv, str):
            iv = bytes.fromhex(iv) if all(c in '0123456789abcdefABCDEF' for c in iv) else iv.encode()
        token_bytes = token.encode("utf-8")
        enc_token = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token_bytes, 16))
        opcode = bytes.fromhex("830c")
        uid_bytes = int(account_uid).to_bytes(8, byteorder="big")
        kts_bytes = int(kts).to_bytes(4, byteorder="big")
        len_bytes = len(enc_token).to_bytes(8, byteorder="big")
        return opcode + uid_bytes + kts_bytes + len_bytes + enc_token
    except Exception as e:
        logger.error(f"build_ob55_online_auth: {e}")
        return None

def encrypt_packet(packet_hex, key, iv):
    if isinstance(key, str): key = bytes.fromhex(key)
    if isinstance(iv, str): iv = bytes.fromhex(iv)
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(bytes.fromhex(packet_hex), AES.block_size)).hex()

def make_header(packet_enc_hex, ptype="0515"):
    pl = len(packet_enc_hex) // 2
    hl = f"{pl:04x}"
    pad_map = {2: "000000", 3: "00000", 4: "0000", 5: "000"}
    prefix = f"{ptype}{pad_map.get(len(hl), '000000')}"
    return bytes.fromhex(prefix + hl + packet_enc_hex)

# ===============================================================
# LOAD ACCOUNTS
# ===============================================================
def load_accounts_from_file():
    accounts = []
    if not os.path.exists(ACC_FILE):
        logger.warning(f"[ACC] file not found: {ACC_FILE}")
        return accounts
    with open(ACC_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"): continue
            if ":" in line:
                parts = line.split(":", 1)
                uid = parts[0].strip(); pwd = parts[1].strip()
                if uid.isdigit() and pwd:
                    accounts.append({"uid": uid, "password": pwd})
    logger.info(f"[ACC] loaded {len(accounts)} from acc.txt")
    return accounts

# ===============================================================
# JOIN PACKET
# ===============================================================
async def build_join_request_packet(uid, key, iv):
    same_value = random.choice([4096, 16384, 8192])
    fields = {
        1: 33,
        2: {
            1: int(uid), 2: "ME", 3: 1, 4: 1,
            5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]),
            6: "iG:[C][B][FF0000]AGS COMMUNITY",
            7: 330, 8: 1000, 10: "ME",
            11: bytes([49,97,99,52,98,56,48,101,99,102,48,52,55,56,97,52,52,50,48,51,98,102,56,102,97,99,54,49,50,48,102,53]),
            12: 1, 13: int(uid),
            14: {1: 2203434355, 2: 8,
                 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
            16: 1, 17: 1, 18: 312, 19: 46,
            23: bytes([16, 1, 24, 1]),
            24: await xBunnEr(),
            26: "", 28: "",
            31: {1: 1, 2: same_value},
            32: same_value,
            34: {1: int(uid), 2: 8,
                 3: bytes([15,6,21,8,10,11,19,12,17,4,14,20,7,2,1,5,16,3,13,18])}
        },
        10: "en",
        13: {2: 1, 3: 1}
    }
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    enc = encrypt_packet(packet_hex, key, iv)
    return make_header(enc, "0515")

# ===============================================================
# CONNECTORS
# ===============================================================
async def online_connector(acc):
    ip = acc["online_ip"]; port = int(acc["online_port"])
    while True:
        try:
            auth = build_ob55_online_auth(acc["bot_uid"], acc["token"], acc["timestamp"], acc["key"], acc["iv"])
            if not auth:
                await asyncio.sleep(RECONNECT_DELAY); continue
            reader, writer = await asyncio.open_connection(ip, port)
            acc["online_writer"] = writer
            writer.write(auth); await writer.drain()
            logger.info(f"✅ [ONLINE] {acc['uid']} → {ip}:{port}")
            while True:
                data = await reader.read(65536)
                if not data: break
                hex_data = data.hex()
                if not hex_data.startswith("0500"): continue
                try: packet_json = json.loads(await DeCode_PackEt(hex_data[10:]))
                except Exception: continue
                try:
                    if ('5' in packet_json and 'data' in packet_json['5']
                        and '1' in packet_json['5']['data']
                        and '8' in packet_json['5']['data']):
                        owner = packet_json['5']['data']['1']['data']
                        code = packet_json['5']['data']['8']['data']
                        join_pkt = await MahirAccepted(owner, code, acc["key"], acc["iv"], acc["region"])
                        if join_pkt and acc.get("online_writer"):
                            acc["online_writer"].write(join_pkt)
                            await acc["online_writer"].drain()
                except Exception: pass
            writer.close()
            try: await writer.wait_closed()
            except Exception: pass
            acc["online_writer"] = None
        except Exception as e:
            logger.warning(f"⚠️ [ONLINE] {acc['uid']} reconnect: {e}")
            acc["online_writer"] = None
        await asyncio.sleep(RECONNECT_DELAY)

async def chat_connector(acc):
    ip = acc["chat_ip"]; port = int(acc["chat_port"])
    while True:
        try:
            auth = build_ob55_online_auth(acc["bot_uid"], acc["token"], acc["timestamp"], acc["key"], acc["iv"])
            if not auth:
                await asyncio.sleep(RECONNECT_DELAY); continue
            reader, writer = await asyncio.open_connection(ip, port)
            acc["chat_writer"] = writer
            writer.write(auth); await writer.drain()
            logger.info(f"✅ [CHAT] {acc['uid']} → {ip}:{port}")
            while True:
                data = await reader.read(65536)
                if not data: break
            writer.close()
            try: await writer.wait_closed()
            except Exception: pass
            acc["chat_writer"] = None
        except Exception as e:
            logger.warning(f"⚠️ [CHAT] {acc['uid']} reconnect: {e}")
            acc["chat_writer"] = None
        await asyncio.sleep(RECONNECT_DELAY)

# ===============================================================
# LOGIN
# ===============================================================
async def login_one_account(acc, idx, region_pref="IND"):
    try:
        logger.info(f"[LOGIN] acc#{idx} {acc['uid']} — جاري...")
        result = await do_login(acc["uid"], acc["password"], region_pref)
        if not result:
            logger.warning(f"❌ [LOGIN] acc#{idx} {acc['uid']} — فشل")
            return False

        acc.update({
            "idx": idx, "bot_uid": result["bot_uid"], "token": result["token"],
            "region": result["region"], "key": result["key"], "iv": result["iv"],
            "timestamp": result["timestamp"], "online_ip": result["online_ip"],
            "online_port": result["online_port"], "chat_ip": result["chat_ip"],
            "chat_port": result["chat_port"],
            "account_name": result.get("account_name", "Unknown"),
            "online_writer": None, "chat_writer": None,
            "cooldown_until": 0.0, "jwt": None,
        })

        jwt = await _api_login_async(acc["uid"], acc["password"])
        if not jwt:
            logger.info(f"⚠️ [API_JWT] {acc['uid']} — فشل، محاولة داخلية...")
            try:
                loop = asyncio.get_event_loop()
                jwt = await loop.run_in_executor(None, get_jwt, acc["uid"], acc["password"])
            except Exception as e:
                logger.warning(f"⚠️ [JWT] {acc['uid']}: {e}")
        acc["jwt"] = jwt
        if jwt:
            logger.info(f"🔑 [JWT] {acc['uid']} — OK")
        else:
            logger.warning(f"⚠️ [JWT] {acc['uid']} — فشل (Friend عبر API / Visit معطّل)")

        acc["online_task"] = asyncio.create_task(online_connector(acc))
        acc["chat_task"]   = asyncio.create_task(chat_connector(acc))
        waited = 0.0
        while waited < CONNECT_TIMEOUT:
            await asyncio.sleep(0.2); waited += 0.2
            if acc.get("online_writer"):
                logger.info(f"✅ [LOGIN] acc#{idx} {acc['uid']} → {result['account_name']} | JWT: {'✓' if acc['jwt'] else '✗'}")
                return True
        return True
    except Exception as e:
        logger.error(f"❌ [LOGIN] acc#{idx} {acc['uid']} — {e}")
        return False

async def _login_worker(sem, acc, idx, results, lock):
    async with sem:
        login_progress["current"].append(acc["uid"])
        ok = await login_one_account(acc, idx)
        async with lock:
            login_progress["done"] += 1
            try: login_progress["current"].remove(acc["uid"])
            except ValueError: pass
            if ok:
                login_progress["success"] += 1
                results["success"].append(acc)
            else:
                login_progress["failed"] += 1
                results["failed"].append(acc["uid"])

async def start_all_accounts(progress_cb=None):
    global loaded_accounts, bot_started
    if bot_started:
        return False, "⚠️ البوت يعمل بالفعل!"
    accounts = load_accounts_from_file()
    if not accounts:
        return False, f"❌ ملف acc.txt فارغ أو غير موجود!\n📁 {ACC_FILE}"

    total = len(accounts)
    login_progress.update({"total": total, "done": 0, "success": 0, "failed": 0,
                            "current": [], "started_at": time.time()})
    logger.info(f"⚡ بدء {total} حساب — {MAX_CONCURRENT_LOGINS}x متوازي")

    sem = asyncio.Semaphore(MAX_CONCURRENT_LOGINS)
    lock = asyncio.Lock()
    results = {"success": [], "failed": []}

    async def progress_reporter():
        last_msg_time = 0
        while login_progress["done"] < login_progress["total"]:
            now = time.time()
            if progress_cb and now - last_msg_time >= 3:
                last_msg_time = now
                elapsed = now - login_progress["started_at"]
                speed = login_progress["done"] / elapsed if elapsed > 0 else 0
                try:
                    await progress_cb(
                        f"⚡ تحميل متوازي ({MAX_CONCURRENT_LOGINS}x)\n\n"
                        f"📊 {login_progress['done']}/{login_progress['total']}\n"
                        f"✅ نجح: {login_progress['success']} | ❌ فشل: {login_progress['failed']}\n"
                        f"⚡ {speed:.1f} حساب/ث | ⏱️ {int(elapsed)}s"
                    )
                except Exception: pass
            await asyncio.sleep(2)

    reporter_task = asyncio.create_task(progress_reporter())
    workers = [_login_worker(sem, acc, i, results, lock) for i, acc in enumerate(accounts)]
    await asyncio.gather(*workers, return_exceptions=True)
    reporter_task.cancel()
    try: await reporter_task
    except asyncio.CancelledError: pass

    loaded_accounts = results["success"]
    bot_started = len(loaded_accounts) > 0
    elapsed = time.time() - login_progress["started_at"]
    withjwt = sum(1 for a in loaded_accounts if a.get("jwt"))
    online  = sum(1 for a in loaded_accounts if a.get("online_writer"))
    msg = (
        f"📊 النتيجة النهائية:\n\n"
        f"✅ نجح: {len(loaded_accounts)}/{total}\n"
        f"❌ فشل: {len(results['failed'])}\n"
        f"🟢 Online: {online}\n"
        f"🔑 JWT جاهز: {withjwt}\n"
        f"⏱️ {elapsed:.1f}s | ⚡ {total/elapsed:.1f} حساب/ث"
    )
    return True, msg

async def stop_all_accounts():
    global loaded_accounts, bot_started, _shared_session
    for uid in list(join_loops.keys()): await _stop_join_loop(uid)
    for uid in list(friend_loops.keys()): await _stop_friend_loop(uid)
    for uid in list(visit_loops.keys()): await _stop_visit_loop(uid)
    if _shared_session and not _shared_session.closed:
        await _shared_session.close(); _shared_session = None
    for acc in loaded_accounts:
        for t in ("online_task", "chat_task"):
            task = acc.get(t)
            if task and not task.done():
                task.cancel()
                try: await task
                except Exception: pass
        acc["online_writer"] = None; acc["chat_writer"] = None
    loaded_accounts = []; bot_started = False
    logger.info("🛑 كل الحسابات توقفت")

# ===============================================================
# JOIN SPAM LOOP
# ===============================================================
async def join_spam_loop(target_uid, interval=SEND_INTERVAL):
    info = join_loops[target_uid]
    logger.info(f"🔥 [JOIN:{target_uid}] بدأ — {len(loaded_accounts)} حساب")
    acc_idx = 0; sent = 0; last_warn = 0
    while info.get("running", True):
        if time.time() > info["expires"]:
            logger.info(f"⏰ [JOIN:{target_uid}] انتهت"); break
        now = time.time()
        good = [a for a in loaded_accounts
                if a.get("online_writer") is not None
                and a.get("cooldown_until", 0) <= now]
        info["live_accounts"] = len(good)
        if not good:
            if now - last_warn >= 10:
                last_warn = now
                logger.warning(f"⚠️ [JOIN:{target_uid}] لا حسابات متصلة")
            await asyncio.sleep(1); continue
        acc = good[acc_idx % len(good)]; acc_idx += 1
        try:
            packet = await build_join_request_packet(target_uid, acc["key"], acc["iv"])
            writer = acc.get("online_writer")
            if writer is None:
                acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
                await asyncio.sleep(interval); continue
            writer.write(packet); await writer.drain()
            sent += 1; info["count"] = sent
            info["per_account"][acc["uid"]] = info["per_account"].get(acc["uid"], 0) + 1
            t = time.time()
            if t - info["last_time"] >= 5:
                delta = sent - info["last_count"]
                info["speed"] = delta / (t - info["last_time"])
                info["last_count"] = sent; info["last_time"] = t
        except Exception as e:
            logger.warning(f"⚠️ [JOIN:{target_uid}] {acc['uid']}: {e}")
            acc["online_writer"] = None
            acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        await asyncio.sleep(interval)
    join_loops.pop(target_uid, None)
    logger.info(f"🛑 [JOIN:{target_uid}] توقف — {sent}")

# ===============================================================
# FRIEND SPAM LOOP — يستخدم API الخارجي أولاً
# ===============================================================
async def friend_spam_loop(target_uid, interval=FRIEND_INTERVAL):
    global _shared_session
    info = friend_loops[target_uid]
    logger.info(f"🔥 [FRIEND:{target_uid}] بدأ")
    if _shared_session is None or _shared_session.closed:
        connector = aiohttp.TCPConnector(limit=500, ssl=False)
        _shared_session = aiohttp.ClientSession(connector=connector)
    acc_idx = 0; sent = 0; last_warn = 0; last_log = 0
    while info.get("running", True):
        if time.time() > info["expires"]:
            logger.info(f"⏰ [FRIEND:{target_uid}] انتهت"); break
        good = [a for a in loaded_accounts
                if a.get("password") and a.get("cooldown_until", 0) <= time.time()]
        info["live_accounts"] = len(good)
        if not good:
            if time.time() - last_warn >= 10:
                last_warn = time.time()
                logger.warning(f"⚠️ [FRIEND:{target_uid}] لا حسابات صالحة")
            await asyncio.sleep(1); continue
        acc = good[acc_idx % len(good)]; acc_idx += 1
        try:
            ok = await _api_send_friend_async(acc["uid"], acc["password"], target_uid)
            if not ok and acc.get("jwt"):
                ok = await send_friend_async(_shared_session, target_uid, acc["jwt"])
            if ok:
                sent += 1; info["count"] = sent
                info["per_account"][acc["uid"]] = info["per_account"].get(acc["uid"], 0) + 1
                t = time.time()
                if t - info["last_time"] >= 5:
                    delta = sent - info["last_count"]
                    info["speed"] = delta / (t - info["last_time"])
                    info["last_count"] = sent; info["last_time"] = t
                if t - last_log >= 30:
                    last_log = t
                    logger.info(f"📨 [FRIEND:{target_uid}] أُرسل {sent} طلب")
            else:
                acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        except Exception as e:
            logger.warning(f"⚠️ [FRIEND:{target_uid}] {acc['uid']}: {e}")
            acc["cooldown_until"] = time.time() + ACCOUNT_COOLDOWN
        await asyncio.sleep(interval)
    friend_loops.pop(target_uid, None)
    logger.info(f"🛑 [FRIEND:{target_uid}] توقف — {sent}")

# ===============================================================
# VISIT SPAM LOOP
# ===============================================================
async def visit_spam_loop(target_uid, interval=VISIT_INTERVAL):
    global _shared_session
    info = visit_loops[target_uid]
    logger.info(f"🔥 [VISIT:{target_uid}] بدأ")
    if _shared_session is None or _shared_session.closed:
        connector = aiohttp.TCPConnector(limit=500, ssl=False)
        _shared_session = aiohttp.ClientSession(connector=connector)
    acc_idx = 0; sent = 0; last_warn = 0; last_log = 0
    while info.get("running", True):
        if time.time() > info["expires"]:
            logger.info(f"⏰ [VISIT:{target_uid}] انتهت"); break
        good = [a for a in loaded_accounts
                if a.get("jwt") and a.get("cooldown_until", 0) <= time.time()]
        info["live_accounts"] = len(good)
        if not good:
            if time.time() - last_warn >= 10:
                last_warn = time.time()
                logger.warning(f"⚠️ [VISIT:{target_uid}] لا حسابات JWT")
            await asyncio.sleep(1); continue
        acc = good[acc_idx % len(good)]; acc_idx += 1
        try:
            ok = await send_visit_async(_shared_session, target_uid, acc["jwt"])
            if ok:
                sent += 1; info["count"] = sent
                t = time.time()
                if t - info["last_time"] >= 5:
                    delta = sent - info["last_count"]
                    info["speed"] = delta / (t - info["last_time"])
                    info["last_count"] = sent; info["last_time"] = t
                if t - last_log >= 30:
                    last_log = t
                    logger.info(f"👁️ [VISIT:{target_uid}] أُرسل {sent} زيارة")
        except Exception as e:
            logger.warning(f"⚠️ [VISIT:{target_uid}] {acc['uid']}: {e}")
        await asyncio.sleep(interval)
    visit_loops.pop(target_uid, None)
    logger.info(f"🛑 [VISIT:{target_uid}] توقف — {sent}")

# ===============================================================
# START/STOP HELPERS
# ===============================================================
async def _start_join_loop(target_uid, expires_at):
    if target_uid in join_loops: return "already_running"
    if not any(a.get("online_writer") for a in loaded_accounts):
        return "no_accounts"
    join_loops[target_uid] = {
        "running": True, "count": 0, "started": time.time(),
        "expires": expires_at, "per_account": {},
        "speed": 0.0, "last_count": 0, "last_time": time.time(),
        "live_accounts": 0,
    }
    join_loops[target_uid]["task"] = asyncio.create_task(join_spam_loop(target_uid, SEND_INTERVAL))
    return "started"

async def _start_friend_loop(target_uid, expires_at):
    if target_uid in friend_loops: return "already_running"
    if not any(a.get("password") or a.get("jwt") for a in loaded_accounts):
        return "no_jwt"
    friend_loops[target_uid] = {
        "running": True, "count": 0, "started": time.time(),
        "expires": expires_at, "per_account": {},
        "speed": 0.0, "last_count": 0, "last_time": time.time(),
        "live_accounts": 0,
    }
    friend_loops[target_uid]["task"] = asyncio.create_task(friend_spam_loop(target_uid, FRIEND_INTERVAL))
    return "started"

async def _start_visit_loop(target_uid, expires_at):
    if target_uid in visit_loops: return "already_running"
    if not any(a.get("jwt") for a in loaded_accounts):
        return "no_jwt"
    visit_loops[target_uid] = {
        "running": True, "count": 0, "started": time.time(),
        "expires": expires_at, "per_account": {},
        "speed": 0.0, "last_count": 0, "last_time": time.time(),
        "live_accounts": 0,
    }
    visit_loops[target_uid]["task"] = asyncio.create_task(visit_spam_loop(target_uid, VISIT_INTERVAL))
    return "started"

async def _stop_join_loop(target_uid):
    info = join_loops.get(target_uid)
    if not info: return False
    info["running"] = False
    task = info.get("task")
    if task and not task.done():
        task.cancel()
        try: await task
        except Exception: pass
    join_loops.pop(target_uid, None)
    return True

async def _stop_friend_loop(target_uid):
    info = friend_loops.get(target_uid)
    if not info: return False
    info["running"] = False
    task = info.get("task")
    if task and not task.done():
        task.cancel()
        try: await task
        except Exception: pass
    friend_loops.pop(target_uid, None)
    return True

async def _stop_visit_loop(target_uid):
    info = visit_loops.get(target_uid)
    if not info: return False
    info["running"] = False
    task = info.get("task")
    if task and not task.done():
        task.cancel()
        try: await task
        except Exception: pass
    visit_loops.pop(target_uid, None)
    return True

# ===============================================================
# PERMISSIONS
# ===============================================================
def is_admin(update): return bool(update.effective_user) and update.effective_user.id == ADMIN_ID
def is_group_active(update):
    chat = update.effective_chat
    return bool(chat) and str(chat.id) in active_groups
def is_authorized(update): return is_admin(update) or is_group_active(update)

def format_remaining(expires_at):
    if not expires_at: return "غير محدد"
    remaining = int(expires_at - time.time())
    if remaining <= 0: return "انتهت ❌"
    d = remaining // 86400
    h = (remaining % 86400) // 3600
    m = (remaining % 3600) // 60
    return f"{d}ي {h}س {m}د"

async def send_disabled_msg(update):
    try: await update.message.reply_text("🥹🥹🥹 اسف انا معطل 🫤🫤🫤")
    except Exception: pass

def guard_disabled(update):
    if is_admin(update): return False
    chat = update.effective_chat
    if chat and chat.type in ("group", "supergroup"):
        return str(chat.id) not in active_groups
    return True

# ===============================================================
# رسائل النجاح / الإيقاف
# ===============================================================
def format_spam_success(target_uid, target_name, expires_at, extra="", show_stats=False):
    exp_str = datetime.fromtimestamp(expires_at).strftime("%Y-%m-%d %H:%M")
    name_display = target_name if target_name else "الحساب"
    base = (
        f"✅ تم تشغيل الخدمة بنجاح\n\n"
        f"┌ {name_display}\n"
        f"├─ ايدي الحساب: {target_uid}\n"
        f"├─ الحالة: running\n"
        f"├─\n"
        f"└─ ينتهي في: {exp_str}"
    )
    if show_stats and extra:
        base += f"\n\n{extra}"
    return base

async def _update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, show_stats):
    try:
        pinfo = await fetch_player_name_async(target_uid, jwt_token)
        if pinfo and pinfo.get("name"):
            new_text = format_spam_success(target_uid, pinfo["name"], expires_at, extra, show_stats)
            await msg.edit_text(new_text)
    except Exception as e:
        logger.warning(f"Failed to update name in background: {e}")

# ===============================================================
# HANDLERS
# ===============================================================
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if is_admin(update):
        await cmd_help(update, ctx)
        if bot_started: return
        msg = await update.message.reply_text("⚡ بدء التحميل المتوازي...")
        async def progress(text):
            try: await msg.edit_text(text)
            except Exception: pass
        ok, result = await start_all_accounts(progress_cb=progress)
        try: await msg.edit_text(result)
        except Exception: pass
        return
    if guard_disabled(update):
        await send_disabled_msg(update); return
    await update.message.reply_text("👋 أهلاً!\n\n📖 /help")

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    text = (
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
    await update.message.reply_text(text)

async def cmd_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    chat = update.effective_chat; user = update.effective_user
    await update.message.reply_text(f"🆔 User: {user.id}\n💬 Chat: {chat.id}\n📝 Type: {chat.type}")

# ===============================================================
# /spam
# ===============================================================
async def cmd_spam(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    if not is_authorized(update):
        await update.message.reply_text("🚫 صلاحية مرفوضة"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /spam <uid>"); return

    if not loaded_accounts:
        await update.message.reply_text(
            "❌ لا توجد حسابات محمّلة!\n\n"
            "أرسل /start كأدمن لتحميل acc.txt أولاً."
        ); return

    online_join = sum(1 for a in loaded_accounts if a.get("online_writer"))
    online_jwt  = sum(1 for a in loaded_accounts if a.get("jwt"))
    online_api  = sum(1 for a in loaded_accounts if a.get("password"))

    if online_join == 0 and online_api == 0:
        await update.message.reply_text(
            "❌ لا يمكن تشغيل السبام!\n\n"
            f"👥 الحسابات المحمّلة: {len(loaded_accounts)}\n"
            f"🟢 متصل (Join): {online_join}\n"
            f"🔑 JWT (Visit): {online_jwt}\n"
            f"🌐 API (Friend): {online_api}\n\n"
            "🔧 الحل:\n"
            "1️⃣ تأكد من صحة acc.txt\n"
            "2️⃣ أرسل /start كأدمن لإعادة التحميل\n"
            "3️⃣ راقب السجلات لأسباب فشل الاتصال/JWT"
        ); return

    target_uid = ctx.args[0]
    expires_at = time.time() + SERVICE_DAYS * 86400
    spam_graveyard[target_uid] = {
        "added_at": time.time(), "expires_at": expires_at,
        "added_by": update.effective_user.id, "mode": "all"
    }

    # 1. نشغلو السبام في الخلفية فوراً
    r_join   = await _start_join_loop(target_uid, expires_at)
    r_friend = await _start_friend_loop(target_uid, expires_at)
    r_visit  = await _start_visit_loop(target_uid, expires_at)

    def icon(r):
        return {"started": "✅ بدأ", "already_running": "⚠️ يعمل مسبقاً",
                "no_accounts": "❌ لا متصل", "no_jwt": "❌ لا JWT"}.get(r, "❌")

    if not any(r in ("started", "already_running") for r in (r_join, r_friend, r_visit)):
        spam_graveyard.pop(target_uid, None)
        await update.message.reply_text(
            "❌ فشل تشغيل السبام!\n\n"
            f"📨 Join: {icon(r_join)}\n"
            f"👥 Friend: {icon(r_friend)}\n"
            f"👁️ Visit: {icon(r_visit)}\n\n"
            f"📊 متصل: {online_join} | 🔑 JWT: {online_jwt} | 🌐 API: {online_api}\n\n"
            "🔧 تحقق من /status والسجلات"
        ); return

    extra = (
        f"📨 Join: {icon(r_join)}\n"
        f"👥 Friend: {icon(r_friend)}\n"
        f"👁️ Visit: {icon(r_visit)}\n"
        f"📊 متصل: {online_join} | 🔑 JWT: {online_jwt} | 🌐 API: {online_api}"
    )
    
    # 2. نبعثو الرد الفوري هنا (بلا ما نسنّاو الاسم) - الحساب كاسم افتراضي
    msg = await update.message.reply_text(
        format_spam_success(target_uid, "الحساب", expires_at, extra, show_stats=is_admin(update))
    )
    
    # 3. نطلقو جلب الاسم في الخلفية (باش يعدل الرسالة كي يلقاه)
    jwt_token = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
    if jwt_token:
        asyncio.create_task(_update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, is_admin(update)))

async def cmd_join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    if not is_authorized(update):
        await update.message.reply_text("🚫 صلاحية مرفوضة"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /join <uid>"); return
    if not loaded_accounts:
        await update.message.reply_text("❌ لا حسابات. أرسل /start أولاً."); return
    target_uid = ctx.args[0]
    expires_at = time.time() + SERVICE_DAYS * 86400
    spam_graveyard[target_uid] = {"added_at": time.time(), "expires_at": expires_at,
                                   "added_by": update.effective_user.id, "mode": "join"}
    
    r = await _start_join_loop(target_uid, expires_at)
    if r == "no_accounts":
        await update.message.reply_text("❌ لا حسابات Online. تحقق من /start."); return
    
    extra = "✅ Join بدأ" if r == "started" else "⚠️ يعمل مسبقاً"
    msg = await update.message.reply_text(
        format_spam_success(target_uid, "الحساب", expires_at, extra, show_stats=is_admin(update))
    )
    
    jwt_token = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
    if jwt_token:
        asyncio.create_task(_update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, is_admin(update)))

async def cmd_friend(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    if not is_authorized(update):
        await update.message.reply_text("🚫 صلاحية مرفوضة"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /friend <uid>"); return
    if not loaded_accounts:
        await update.message.reply_text("❌ لا حسابات. أرسل /start أولاً."); return
    target_uid = ctx.args[0]
    expires_at = time.time() + SERVICE_DAYS * 86400
    spam_graveyard[target_uid] = {"added_at": time.time(), "expires_at": expires_at,
                                   "added_by": update.effective_user.id, "mode": "friend"}
    
    r = await _start_friend_loop(target_uid, expires_at)
    if r == "no_jwt":
        await update.message.reply_text("❌ لا حسابات صالحة. تحقق من acc.txt وأعد /start."); return
    
    extra = "✅ Friend بدأ (API)" if r == "started" else "⚠️ يعمل مسبقاً"
    msg = await update.message.reply_text(
        format_spam_success(target_uid, "الحساب", expires_at, extra, show_stats=is_admin(update))
    )
    
    jwt_token = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
    if jwt_token:
        asyncio.create_task(_update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, is_admin(update)))

async def cmd_visit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if guard_disabled(update):
        await send_disabled_msg(update); return
    if not is_authorized(update):
        await update.message.reply_text("🚫 صلاحية مرفوضة"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /visit <uid>"); return
    if not loaded_accounts:
        await update.message.reply_text("❌ لا حسابات. أرسل /start أولاً."); return
    target_uid = ctx.args[0]
    expires_at = time.time() + SERVICE_DAYS * 86400
    spam_graveyard[target_uid] = {"added_at": time.time(), "expires_at": expires_at,
                                   "added_by": update.effective_user.id, "mode": "visit"}
    
    r = await _start_visit_loop(target_uid, expires_at)
    if r == "no_jwt":
        await update.message.reply_text("❌ لا حسابات JWT. تحقق من acc.txt وأعد /start."); return
    
    extra = "✅ Visit بدأ" if r == "started" else "⚠️ يعمل مسبقاً"
    msg = await update.message.reply_text(
        format_spam_success(target_uid, "الحساب", expires_at, extra, show_stats=is_admin(update))
    )
    
    jwt_token = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
    if jwt_token:
        asyncio.create_task(_update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, is_admin(update)))

async def _update_msg_with_name(msg, target_uid, jwt_token, expires_at, extra, show_stats):
    try:
        pinfo = await fetch_player_name_async(target_uid, jwt_token)
        if pinfo and pinfo.get("name"):
            new_text = format_spam_success(target_uid, pinfo["name"], expires_at, extra, show_stats)
            await msg.edit_text(new_text)
    except Exception as e:
        logger.warning(f"Failed to update name in background: {e}")

# ===============================================================
# /rmfriend
# ===============================================================
async def cmd_rmfriend(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /rmfriend <uid>"); return
    if not loaded_accounts:
        await update.message.reply_text("❌ لا حسابات. أرسل /start أولاً."); return
    target_uid = ctx.args[0]
    msg = await update.message.reply_text(
        f"🔄 جاري حذف الصداقة مع {target_uid} من جميع الحسابات..."
    )
    ok_count = 0
    tasks = [_api_remove_friend_async(acc["uid"], acc["password"], target_uid)
             for acc in loaded_accounts]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for r in results:
        if r is True: ok_count += 1
    await msg.edit_text(
        f"✅ اكتمل حذف الصداقة\n\n"
        f"┌ الهدف: {target_uid}\n"
        f"├─ نجح: {ok_count}/{len(loaded_accounts)}\n"
        f"└─ فشل: {len(loaded_accounts) - ok_count}"
    )

# ===============================================================
# /stop
# ===============================================================
async def cmd_stop_uid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("📖 /stop <uid>"); return

    uid = ctx.args[0]
    j = await _stop_join_loop(uid)
    f = await _stop_friend_loop(uid)
    v = await _stop_visit_loop(uid)
    spam_graveyard.pop(uid, None)

    if j or f or v:
        stopped_services = []
        if j: stopped_services.append("📨 Join")
        if f: stopped_services.append("👥 Friend")
        if v: stopped_services.append("👁️ Visit")

        msg = await update.message.reply_text(
            f"🛑 تم إيقاف السبام على هذا الايدي\n\n"
            f"┌ ايدي الحساب: {uid}\n"
            f"├─ الخدمات الموقوفة: {' | '.join(stopped_services)}\n"
            f"├─ الحالة: stopped ⛔\n"
            f"└─ ✅ تم إيقاف جميع العمليات بنجاح\n\n"
            f"💡 لإعادة التشغيل: /spam {uid}"
        )
        jwt_token = next((a["jwt"] for a in loaded_accounts if a.get("jwt")), None)
        if jwt_token:
            asyncio.create_task(_update_stop_msg_with_name(msg, uid, jwt_token, stopped_services))
    else:
        await update.message.reply_text(
            f"⚠️ السبام غير نشط على هذا الايدي\n\n"
            f"┌ ايدي الحساب: {uid}\n"
            f"└─ الحالة: already stopped 💤\n\n"
            f"💡 للتشغيل: /spam {uid}"
        )

async def _update_stop_msg_with_name(msg, uid, jwt_token, stopped_services):
    try:
        pinfo = await fetch_player_name_async(uid, jwt_token)
        if pinfo and pinfo.get("name"):
            await msg.edit_text(
                f"🛑 تم إيقاف السبام على هذا الايدي\n\n"
                f"┌ الهدف: {pinfo['name']}\n"
                f"├─ ايدي الحساب: {uid}\n"
                f"├─ الخدمات الموقوفة: {' | '.join(stopped_services)}\n"
                f"├─ الحالة: stopped ⛔\n"
                f"└─ ✅ تم إيقاف جميع العمليات بنجاح\n\n"
                f"💡 لإعادة التشغيل: /spam {uid}"
            )
    except Exception:
        pass

async def cmd_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    if not spam_graveyard:
        await update.message.reply_text("📭 فارغة"); return
    lines = ["💀 الأهداف:\n"]
    for i, (uid, info) in enumerate(spam_graveyard.items(), 1):
        j = f"🔥{join_loops.get(uid, {}).get('count', 0)}" if uid in join_loops else "💤"
        f = f"🔥{friend_loops.get(uid, {}).get('count', 0)}" if uid in friend_loops else "💤"
        v = f"🔥{visit_loops.get(uid, {}).get('count', 0)}" if uid in visit_loops else "💤"
        lines.append(f"{i}. {uid} — J:{j} F:{f} V:{v} — {format_remaining(info['expires_at'])}")
    await update.message.reply_text("\n".join(lines))

async def cmd_ON(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    chat = update.effective_chat
    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text("⚠️ داخل مجموعة فقط"); return
    active_groups[str(chat.id)] = {"title": chat.title or str(chat.id), "activated_at": time.time()}
    await update.message.reply_text(f"✅ تم التفعيل\n💬 {chat.id}")

async def cmd_OFF(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    chat = update.effective_chat
    if str(chat.id) in active_groups:
        del active_groups[str(chat.id)]
        await update.message.reply_text("❌ تم الإلغاء")
    else:
        await update.message.reply_text("⚠️ غير مفعّلة")

async def cmd_groups(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    if not active_groups:
        await update.message.reply_text("📭 لا مجموعات"); return
    lines = ["📋 المجموعات:"] + [f"• {cid} — {i['title']}" for cid, i in active_groups.items()]
    await update.message.reply_text("\n".join(lines))

async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    lines = ["📊 الحالة\n"]
    lines.append(f"👥 حسابات: {len(loaded_accounts)}")
    lines.append(f"🟢 متصل: {sum(1 for a in loaded_accounts if a.get('online_writer'))}")
    lines.append(f"🔑 JWT: {sum(1 for a in loaded_accounts if a.get('jwt'))}")
    lines.append(f"🌐 API: {sum(1 for a in loaded_accounts if a.get('password'))}\n")
    lines.append(f"📨 Join نشطة: {len(join_loops)}")
    for uid, info in join_loops.items():
        elapsed = int(time.time() - info["started"])
        lines.append(f"  • {uid}: {info['count']} | ⚡{info['speed']:.1f}/s | ⏱️{elapsed}s")
    lines.append(f"\n👥 Friend نشطة: {len(friend_loops)}")
    for uid, info in friend_loops.items():
        elapsed = int(time.time() - info["started"])
        lines.append(f"  • {uid}: {info['count']} | ⚡{info['speed']:.1f}/s | ⏱️{elapsed}s")
    lines.append(f"\n👁️ Visit نشطة: {len(visit_loops)}")
    for uid, info in visit_loops.items():
        elapsed = int(time.time() - info["started"])
        lines.append(f"  • {uid}: {info['count']} | ⚡{info['speed']:.1f}/s | ⏱️{elapsed}s")
    await update.message.reply_text("\n".join(lines))

async def cmd_stopall(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("🤣 ليس لديك صلاحية"); return
    tj = sum(i["count"] for i in join_loops.values())
    tf = sum(i["count"] for i in friend_loops.values())
    tv = sum(i["count"] for i in visit_loops.values())
    for uid in list(join_loops.keys()): await _stop_join_loop(uid)
    for uid in list(friend_loops.keys()): await _stop_friend_loop(uid)
    for uid in list(visit_loops.keys()): await _stop_visit_loop(uid)
    spam_graveyard.clear()
    await update.message.reply_text(
        f"🛑 توقف الكل\n📨 Join: {tj}\n👥 Friend: {tf}\n👁️ Visit: {tv}"
    )

# ===============================================================
# GUARDS
# ===============================================================
async def on_any_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    if update.message.text.strip().startswith("/"): return
    if is_admin(update): return
    chat = update.effective_chat
    if not chat or chat.type not in ("group", "supergroup"): return
    if update.effective_user and update.effective_user.is_bot: return
    if str(chat.id) not in active_groups:
        await send_disabled_msg(update)

async def error_handler(update, ctx):
    logger.error(f"⚠️ {ctx.error}", exc_info=ctx.error)

# ===============================================================
# MAIN
# ===============================================================
def main():
    logger.info("🤖 بدء (Triple Spam + External API)...")
    app = Application.builder().token(TELEGRAM_TOKEN).concurrent_updates(True).build()

    app.add_handler(CommandHandler("start",    cmd_start))
    app.add_handler(CommandHandler("help",     cmd_help))
    app.add_handler(CommandHandler("id",       cmd_id))
    app.add_handler(CommandHandler("spam",     cmd_spam))
    app.add_handler(CommandHandler("join",     cmd_join))
    app.add_handler(CommandHandler("friend",   cmd_friend))
    app.add_handler(CommandHandler("visit",    cmd_visit))
    app.add_handler(CommandHandler("rmfriend", cmd_rmfriend))
    app.add_handler(CommandHandler("ON",       cmd_ON))
    app.add_handler(CommandHandler("OFF",      cmd_OFF))
    app.add_handler(CommandHandler("groups",   cmd_groups))
    app.add_handler(CommandHandler("stop",     cmd_stop_uid))
    app.add_handler(CommandHandler("list",     cmd_list))
    app.add_handler(CommandHandler("status",   cmd_status))
    app.add_handler(CommandHandler("stopall",  cmd_stopall))
    app.add_error_handler(error_handler)

    logger.info("✅ يعمل")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()
