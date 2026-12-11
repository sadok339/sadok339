# ===============================================================
# login_api.py — Garena Free Fire Login (UID + Password)
# ===============================================================
import asyncio
import aiohttp
import json
import hashlib
import base64
import logging

logger = logging.getLogger("LoginAPI")

# ===============================================================
# Garena OAuth endpoints
# ===============================================================
OAUTH_URL = "https://100067.connect.garena.com/oauth/guest/token/grant"
LOGIN_URL = "https://100067.connect.garena.com/oauth/guest/login"
MAJOR_LOGIN_URL = "https://api.infernal.sbs/api/login"  # API مجتمعي

# Headers مقلدة من لعبة Free Fire
GARENA_HEADERS = {
    "User-Agent": "GarenaMSDK/4.0.19P3(GARENA;Android 13;Redmi Note 8;armeabi-v7a;armv7-a;armeabi;en-US;)",
    "Content-Type": "application/x-www-form-urlencoded",
    "Accept": "application/json",
    "Connection": "keep-alive",
}

# ===============================================================
# الطريقة الأساسية: تسجيل دخول عبر OAuth مباشر
# ===============================================================
async def garena_guest_login(uid: str, password: str) -> dict:
    """
    تسجيل دخول بـ UID + Password
    يحاول عدة endpoints حتى ينجح
    """
    # المحاولة 1: OAuth مباشر
    result = await _try_oauth_direct(uid, password)
    if result:
        return result

    # المحاولة 2: API المجتمعي (Major / Infernal)
    result = await _try_community_api(uid, password)
    if result:
        return result

    # المحاولة 3: API احتياطي
    result = await _try_backup_api(uid, password)
    if result:
        return result

    return {"ok": False, "error": "All login methods failed"}

# ===============================================================
# المحاولة 1: OAuth مباشر
# ===============================================================
async def _try_oauth_direct(uid: str, password: str) -> dict:
    try:
        payload = {
            "uid": uid,
            "password": password,
            "response_type": "token",
            "client_id": "100067",
            "client_secret": "f1cc4a17b46d2a4e5c79e8cbbf1c0d5a",
            "scope": "openid",
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(
                OAUTH_URL,
                data=payload,
                headers=GARENA_HEADERS,
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as r:
                text = await r.text()
                if r.status == 200:
                    data = json.loads(text)
                    if "access_token" in data:
                        # نحتاج الآن الحصول على JWT من access_token
                        jwt_info = await _get_jwt_from_access_token(data["access_token"])
                        if jwt_info:
                            return jwt_info
                logger.warning(f"OAuth direct failed: {r.status} {text[:200]}")
    except Exception as e:
        logger.warning(f"OAuth direct error: {e}")
    return None

# ===============================================================
# المحاولة 2: API المجتمعي (Major / Infernal)
# ===============================================================
async def _try_community_api(uid: str, password: str) -> dict:
    """يستخدم API المجتمعي الشائع (Major / Infernal)"""
    apis = [
        # Major
        {
            "url": f"https://major-api-production.up.railway.app/api/login?uid={uid}&password={password}",
            "method": "GET",
            "extract": lambda d: _extract_jwt_common(d),
        },
        # Infernal
        {
            "url": f"https://api.infernal.sbs/api/login",
            "method": "POST",
            "json": {"uid": uid, "password": password},
            "extract": lambda d: _extract_jwt_common(d),
        },
    ]
    async with aiohttp.ClientSession() as session:
        for api in apis:
            try:
                if api["method"] == "GET":
                    async with session.get(api["url"], ssl=False,
                                          timeout=aiohttp.ClientTimeout(total=20)) as r:
                        if r.status == 200:
                            data = await r.json()
                            result = api["extract"](data)
                            if result:
                                return result
                else:
                    async with session.post(api["url"], json=api["json"], ssl=False,
                                            timeout=aiohttp.ClientTimeout(total=20)) as r:
                        if r.status == 200:
                            data = await r.json()
                            result = api["extract"](data)
                            if result:
                                return result
            except Exception as e:
                logger.warning(f"API {api['url'][:40]} error: {e}")
    return None

# ===============================================================
# المحاولة 3: API احتياطي (يمكنك إضافة API خاص بك)
# ===============================================================
async def _try_backup_api(uid: str, password: str) -> dict:
    try:
        # يمكن استبدالها بـ API الخاص بك
        url = f"https://ff-login-api.vercel.app/api/login?uid={uid}&password={password}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False,
                                   timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    data = await r.json()
                    return _extract_jwt_common(data)
    except Exception as e:
        logger.warning(f"Backup API error: {e}")
    return None

# ===============================================================
# استخراج JWT + KTS من استجابة API
# ===============================================================
def _extract_jwt_common(data: dict) -> dict:
    """يستخرج JWT + KTS + region من أي صيغة استجابة"""
    if not isinstance(data, dict):
        return None
    
    # المفاتيح المحتملة في استجابات مختلفة
    jwt_keys = ["token", "jwt", "access_token", "accessToken", "ff_token", "Token"]
    kts_keys = ["kts", "KTS", "key_timestamp", "timestamp_key", "KeyTimestamp"]
    region_keys = ["region", "Region", "REGION"]
    uid_keys = ["uid", "UID", "account_id", "accountId", "AccountUID"]
    
    jwt = None
    for k in jwt_keys:
        if k in data and isinstance(data[k], str) and data[k].startswith("eyJ"):
            jwt = data[k]
            break
    if not jwt:
        # جرب داخل data أو result أو Data
        for sub in ["data", "result", "Data", "Result"]:
            if sub in data and isinstance(data[sub], dict):
                for k in jwt_keys:
                    if k in data[sub] and isinstance(data[sub][k], str) and data[sub][k].startswith("eyJ"):
                        jwt = data[sub][k]
                        data = data[sub]
                        break
    if not jwt:
        return None
    
    kts = 0
    for k in kts_keys:
        if k in data:
            try:
                kts = int(data[k])
                break
            except (ValueError, TypeError):
                pass
    
    region = "bd"
    for k in region_keys:
        if k in data:
            region = str(data[k]).lower()
            break
    
    acc_uid = None
    for k in uid_keys:
        if k in data:
            acc_uid = str(data[k])
            break
    
    return {
        "ok": True,
        "jwt": jwt,
        "kts": kts,
        "region": region,
        "uid": acc_uid,
    }

# ===============================================================
# الحصول على JWT من access_token (OAuth flow)
# ===============================================================
async def _get_jwt_from_access_token(access_token: str) -> dict:
    """
    في تدفق OAuth الكامل، نحتاج طلب آخر للحصول على JWT الخاص بـ Free Fire.
    هذا يتطلب platform_account_id + guest_token.
    للتبسيط، نفترض أن access_token هو JWT أو نحتاج endpoint آخر.
    """
    try:
        # محاولة استخدام API لتحويل access_token إلى JWT
        url = f"https://ff.garena.com/api/get_jwt?access_token={access_token}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False,
                                   timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    data = await r.json()
                    return _extract_jwt_common(data)
    except Exception:
        pass
    return None