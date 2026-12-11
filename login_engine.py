# ═══════════════════════════════════════════════════════════════
# login_engine.py — WORKING LOGIN ENGINE (UPDATED FIELDS)
# ═══════════════════════════════════════════════════════════════

import asyncio, random, uuid, time, json
import httpx
from datetime import datetime
from google_play_scraper import app as play_scraper
from protobuf_decoder.protobuf_decoder import Parser
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from Pb2 import MajoRLoGinrEs_pb2, PorTs_pb2

AES_KEY = b'Yg&tc%DEuh6%Zc^8'
AES_IV  = b'6oyZDr22E3ychjM%'

REGION_LANG = {
    "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
    "ME": "ar", "VN": "vi", "TW": "zh", "CIS": "ru", "TH": "th",
    "EU": "en", "US": "en", "SAC": "es", "LK": "en", "BR": "pt",
}

DEFAULT_HEADERS = {
    'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
    'Connection': 'Keep-Alive', 'Accept-Encoding': 'gzip',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Expect': '100-continue', 'X-Unity-Version': '2018.4.12f1',
    'X-GA-SV': '1789535859', 'X-GA': 'v1 1', 'ReleaseVersion': 'OB55'
}


def _pb_varint(n):
    if n < 0: n = (1 << 64) + n
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)


def _pb_tag(f, w): return _pb_varint((f << 3) | w)


def _pb_field(f, v):
    if isinstance(v, bool): v = int(v)
    if isinstance(v, int): return _pb_tag(f, 0) + _pb_varint(v)
    if isinstance(v, str):
        d = v.encode('utf-8')
        return _pb_tag(f, 2) + _pb_varint(len(d)) + d
    if isinstance(v, (bytes, bytearray)):
        d = bytes(v)
        return _pb_tag(f, 2) + _pb_varint(len(d)) + d
    return b""


async def aes_encrypt(payload, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(payload, AES.block_size))


def get_proto_field(d, key, default=None):
    if not d or not isinstance(d, dict): return default
    if key in d: return d[key].get('data', default)
    if str(key) in d: return d[str(key)].get('data', default)
    return default


async def parse_results(parsed_results):
    result_dict = {}
    for result in parsed_results:
        field_data = {"wire_type": result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data["data"] = result.data
        elif result.wire_type == "length_delimited":
            if hasattr(result.data, "results"):
                field_data["data"] = await parse_results(result.data.results)
            elif isinstance(result.data, list):
                field_data["data"] = await parse_results(result.data)
            else:
                field_data["data"] = str(result.data)
        result_dict[str(result.field)] = field_data
    return result_dict


async def get_playstore_version():
    loop = asyncio.get_event_loop()
    try:
        res = await loop.run_in_executor(
            None, lambda: play_scraper('com.dts.freefireth', lang='hi', country='id'))
        return res.get("version", "1.132.4")
    except Exception:
        return "1.132.4"


async def version_config(client_http, region="IND"):
    app_version = await get_playstore_version()
    lang = REGION_LANG.get(region, "hi")
    api_url = (f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
               f"&lang={lang}&device=android&channel=android&appstore=googleplay"
               f"&region={region}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0")
    try:
        res = await client_http.get(api_url)
        data = res.json()
        return data.get("latest_release_version"), data.get("remote_version"), data.get("server_url")
    except Exception:
        return None


async def get_access_token(client_http, uid, password):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    hdrs = {
        "Host": "100067.connect.garena.com",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br", "Connection": "close"
    }
    data = {
        "uid": str(uid), "password": str(password), "response_type": "token",
        "client_type": "2",
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067"
    }
    for _ in range(3):
        try:
            r = await client_http.post(url, headers=hdrs, data=data)
            if r.status_code == 200:
                rd = r.json()
                return rd.get("open_id"), rd.get("access_token"), rd.get("platform", 4)
        except Exception:
            pass
        await asyncio.sleep(0.5)
    return None


# ═══════════════════════════════════════════════════════════════
# ✅ FIELDS الجديدة — تُستخدم مباشرة في بناء MajorLogin
# ═══════════════════════════════════════════════════════════════
def build_fields(open_id, access_token, account_ip="103.109.214.50"):
    """يبني قاموس الحقول بناءً على البصمة الجديدة"""
    return {
        3:  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        4:  "free fire",
        5:  1,
        7:  "1.132.4",
        8:  "Android OS 15 / API-35 (AP3A.240617.008/T.R4T2.24e2a71-650ec)",
        9:  "Handheld",
        10: "airtel now cirkle",
        11: "WIFI",
        12: 1666,
        13: 750,
        14: "360",
        15: "ARM64 FP ASIMD AES | 2000 | 8",
        16: 7723,
        17: "Mali-G52 MC2",
        18: "OpenGL ES 3.2 v1.r49p1-03bet0.19498e0ae1d5dac223383c39a2e58f04",
        19: "Google|3744f365-78fe-424a-871e-f77a0a095356",
        20: account_ip,
        21: "bn",
        22: str(open_id),
        23: "8",
        24: "Handheld",
        25: "realme RMX3710",
        26: "BD",
        29: str(access_token),
        30: 1,
        41: "airtel now cirkle",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 225554,
        61: 155321,
        62: 733,
        64: 155845,
        65: 225554,
        66: 155845,
        67: 225554,
        73: 2,
        74: "/data/app/~~ln8dFa29BUuPBtG4A-WwXQ==/com.dts.freefireth-tXx7bnxvKbykwJzwnEHs2Q==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~ln8dFa29BUuPBtG4A-WwXQ==/com.dts.freefireth-tXx7bnxvKbykwJzwnEHs2Q==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121229",
        85: 3,
        86: "OpenGLES2",
        87: 8191,
        88: 8,
        92: 9754,
        93: "android",
        94: "KqsHT+PFj/2sTPjf+unI9C5rnnStUzOFVqOADw9TI8tgL2bTnmzrBM/dEzyqy4BtAVua+w9mgLRIMrjXa67/qXm0pz5uQWsxC6sd8Um7OmMNHRmy",
        95: 111207,
        96: '{"cur_rate":[60,45,90],"support_etc2":false}',
        97: 1,
        99: "4",
        100: "4",
        102: "4455414f055f5f0336",
        104: 52972,
        105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        107: "1.7808b26c4b1c200c",
    }


def fields_to_protobuf_bytes(fields):
    """
    يحوّل قاموس الحقول إلى bytes بطريقة protobuf يدوية.
    - الحقول الصحيحة تُرسَل كـ varint
    - النصوص تُرسَل كـ length-delimited
    """
    payload = b""
    # ترتيب الحقول تصاعدياً (مهم لبعض السيرفرات)
    for field_num in sorted(fields.keys(), key=lambda x: int(x)):
        value = fields[field_num]
        if value is None:
            continue
        payload += _pb_field(int(field_num), value)
    return payload


async def build_majorlogin_payload(open_id, access_token, platform, client_version,
                                    account_ip="103.109.214.50"):
    """
    يبني payload الـ MajorLogin باستخدام الحقول الجديدة فقط.
    """
    try:
        # 1) بناء الحقول الجديدة
        fields = build_fields(open_id, access_token, account_ip)

        # 2) تحويلها إلى protobuf bytes
        raw_payload = fields_to_protobuf_bytes(fields)

        # 3) تشفيرها AES-CBC
        encrypted = await aes_encrypt(raw_payload, AES_KEY, AES_IV)
        return encrypted

    except Exception as e:
        print(f"[BUILD ERROR] {e}")
        return None


async def send_majorlogin(client_http, data, release_version, server_url):
    try:
        url = f"{server_url}MajorLogin" if server_url.endswith('/') else f"{server_url}/MajorLogin"
        req_headers = DEFAULT_HEADERS.copy()
        req_headers["ReleaseVersion"] = str(release_version)
        response = await client_http.post(url, headers=req_headers, data=data)
        if response.status_code != 200 or len(response.content) < 40:
            return None
        res_proto = MajoRLoGinrEs_pb2.MajorLoginRes()
        try: res_proto.ParseFromString(response.content)
        except Exception: pass
        if not (res_proto.account_uid and res_proto.token):
            for offset in range(min(128, len(response.content))):
                try:
                    c = MajoRLoGinrEs_pb2.MajorLoginRes()
                    c.ParseFromString(response.content[offset:])
                    if c.account_uid and c.token: res_proto = c; break
                except Exception: pass
        parsed = Parser().parse(response.content.hex())
        dict_res = await parse_results(parsed)
        key_val = get_proto_field(dict_res, 22) or res_proto.key or AES_KEY
        iv_val = get_proto_field(dict_res, 23) or res_proto.iv or AES_IV
        if isinstance(key_val, str):
            try: key_val = bytes.fromhex(key_val)
            except Exception: pass
        if isinstance(iv_val, str):
            try: iv_val = bytes.fromhex(iv_val)
            except Exception: pass
        res_proto.key = key_val
        res_proto.iv = iv_val
        if not res_proto.url: res_proto.url = server_url
        return res_proto
    except Exception as e:
        print(f"[MAJORLOGIN ERROR] {e}")
        return None


async def send_getlogin(client_http, data, base_url, token, release_version):
    try:
        url = f"{base_url.rstrip('/')}/GetLoginData"
        req_headers = DEFAULT_HEADERS.copy()
        req_headers["ReleaseVersion"] = str(release_version)
        req_headers['Authorization'] = f"Bearer {token}"
        response = await client_http.post(url, headers=req_headers, data=data)
        if response.status_code != 200: return None
        res_proto = PorTs_pb2.GetLoginData()
        try: res_proto.ParseFromString(response.content)
        except Exception: pass
        parsed = Parser().parse(response.content.hex())
        dict_res = await parse_results(parsed)
        return res_proto, dict_res
    except Exception as e:
        print(f"[GETLOGIN ERROR] {e}")
        return None


async def do_login(uid, password, region_pref="BD"):
    async with httpx.AsyncClient(verify=False, timeout=15.0) as client_http:
        print("[*] Fetching version config...")
        vc = await version_config(client_http, region_pref)
        if not vc:
            print("[-] Version config error"); return None
        release_version, client_version, server_url = vc
        print(f"[+] Version: {client_version} | Release: {release_version}")

        print("[*] Getting Access Token...")
        tg = await get_access_token(client_http, uid, password)
        if not tg:
            print("[-] Invalid credentials"); return None
        open_id, access_token, platform = tg

        print("[*] Building MajorLogin payload (NEW FIELDS)...")
        payload = await build_majorlogin_payload(
            open_id, access_token, platform, client_version,
            account_ip="103.109.214.50"  # يمكن استبدالها بـ IP المخصص
        )
        if not payload:
            print("[-] Build failed"); return None

        major_res = await send_majorlogin(client_http, payload, release_version, server_url)
        if not major_res or not major_res.account_uid:
            print("[-] MajorLogin rejected"); return None

        print("[*] Getting Login Data...")
        gl = await send_getlogin(client_http, payload, major_res.url, major_res.token, release_version)
        if not gl:
            print("[-] GetLoginData failed"); return None
        res_proto, dict_res = gl

        online_addr = res_proto.Online_IP_Port or get_proto_field(dict_res, 14, "0.0.0.0:0")
        if ':' in online_addr:
            online_ip, online_port = online_addr.split(":")
        else:
            online_ip, online_port = "0.0.0.0", "0"

        chat_addr = res_proto.AccountIP_Port or get_proto_field(dict_res, 32, online_addr)
        if ':' in chat_addr:
            chat_ip, chat_port = chat_addr.split(":")
        else:
            chat_ip, chat_port = online_ip, online_port

        return {
            "bot_uid":      str(major_res.account_uid),
            "token":        major_res.token,
            "region":       major_res.region or region_pref,
            "key":          major_res.key or AES_KEY,
            "iv":           major_res.iv or AES_IV,
            "timestamp":    major_res.timestamp or int(time.time()),
            "online_ip":    online_ip,
            "online_port":  online_port,
            "chat_ip":      chat_ip,
            "chat_port":    chat_port,
            "account_name": res_proto.AccountName or "Unknown",
            "clan_id":      res_proto.Clan_ID or 0,
            "clan_data":    res_proto.Clan_Compiled_Data or "",
            "server_url":   major_res.url,
        }