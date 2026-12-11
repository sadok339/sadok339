# ===============================================================
# bot_core.py — AGS COMMUNITY TCP BOT (FIXED FOR PYDROID 3)
# Dev: @ags_owner_atif | TG: https://t.me/ags_community
# ===============================================================

import asyncio, random, json, os, time, sys, io

# Fix stdout encoding for Pydroid 3 (avoids Unicode crashes)
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
except Exception:
    pass

import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

from xC4 import *
from xP import JoinSq, OpenCh, MsqSq, ExitSq
from byte import Encrypt_ID, encrypt_api
from Pb2 import DEcwHisPErMsG_pb2, sQ_pb2

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ===============================================================
# CREDIT
# ===============================================================
CREDIT_NAME = "AGS COMMUNITY"
CREDIT_DEV  = "@ags_owner_atif"
CREDIT_TG   = "https://t.me/ags_community"

# ===============================================================
# PATHS
# ===============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EMOTES_PATH       = os.path.join(BASE_DIR, "emotes.json")
EMOTE_MENU_PATH   = os.path.join(BASE_DIR, "emote_menu.json")
SINGLE_EMOTE_PATH = os.path.join(BASE_DIR, "singele_emote.json")
SPAM_TARGETS_FILE = os.path.join(BASE_DIR, "spam_targets.json")

# ===============================================================
# SAFE UNICODE STRIP (used everywhere inside f-strings)
# ===============================================================
def safe(text: str) -> str:
    """Replace dangerous Unicode box-drawing chars with ASCII."""
    return (str(text)
            .replace("\u2550", "=")   # ═
            .replace("\u2551", "|")   # ║
            .replace("\u2500", "-")   # ─
            .replace("\u2502", "|")   # │
            .replace("\u250c", "+")   # ┌
            .replace("\u2510", "+")   # ┐
            .replace("\u2514", "+")   # └
            .replace("\u2518", "+")   # ┘
            .replace("\u251c", "+")   # ├
            .replace("\u2524", "+")   # ┤
            .replace("\u25b6", ">")   # ▶
            .replace("\u25c0", "<")   # ◀
            )

LINE = "=================================="

# ===============================================================
# GLOBALS
# ===============================================================
online_writer = None
whisper_writer = None
spam_running = False
bot_uid = None
ToKen = None
region = None
admin_uid = "5527680566"   # <-- غيّره لـ UID بتاعك

pending_ghost_future = None
ghost_team_id = None
ghost_squad_code = None

spm_tasks = {}
ban_task = None
ban_running = False
ban_targets = set()
evo_cycle_running = False
evo_cycle_task = None
freeze_running = False
freeze_task = None
fast_spam_running = False
fast_spam_task = None
custom_spam_running = False
custom_spam_task = None
msg_spam_running = False
msg_spam_task = None
mg_spam_task = None
reject_spam_running = False
reject_spam_task = None
emote_hijack = False
bot_enabled = True

EVO_IDS = [
    909000063, 909000075, 909040010, 909000081, 909039011,
    909045001, 909038012, 909042008, 909051003, 909035012,
    909000098, 909033002, 909037011, 909049010, 909041005,
    909038010, 909033001, 909035007, 909000090, 909000085,
    909000068
]

SINGLE_EMOTES_FALLBACK = {
    1: 909052010, 2: 909055012, 3: 909055011, 4: 909055010, 5: 909055009,
    6: 909055008, 7: 909055007, 8: 909055006, 9: 909055005, 10: 909055004,
    11: 909055003, 12: 909055002, 13: 909054020, 14: 909051011, 15: 909051015,
    16: 909051017, 17: 909051022, 18: 909054013, 19: 909054012, 20: 909054009,
    21: 909054020, 22: 909054017, 23: 909054002, 24: 909054003, 25: 909053011,
    26: 909053001, 27: 909052001, 28: 909052002, 29: 909052003, 30: 909052008,
    31: 909052005, 32: 909052004, 33: 909051015, 34: 909051011, 35: 909051010,
    36: 909000002, 37: 909000008, 38: 909000010, 39: 909000011, 40: 909000012,
    41: 909000014, 42: 909000014, 43: 909000015, 44: 909000020, 45: 909000070,
    46: 909000048, 47: 909034008, 48: 909033005, 49: 909042007, 50: 909051009,
    51: 909051007, 52: 909051006, 53: 909000130, 54: 909045005, 55: 909046004,
    56: 909042003, 57: 909042012, 58: 909046006, 59: 909046005, 60: 909045010,
    61: 909037006, 62: 909037001, 63: 909036010, 64: 909043010, 65: 909041013,
    66: 909042002, 67: 909041001, 68: 909042006, 69: 909053009, 70: 909051017,
    71: 909047003, 72: 909047009, 73: 909000101, 74: 909049013
}

# ===============================================================
# LOAD JSON FILES
# ===============================================================
GENERAL_EMOTES_MAP = {}
EMOTE_MAP = {}
EMOTE_MENU = {}
SINGLE_EMOTES_MAP = SINGLE_EMOTES_FALLBACK.copy()

try:
    with open(EMOTES_PATH, "r", encoding="utf-8") as _f:
        _emote_list = json.load(_f)
    GENERAL_EMOTES_MAP = {str(item["Number"]): int(item["Id"]) for item in _emote_list}
    EMOTE_MAP = {int(item["Number"]): int(item["Id"]) for item in _emote_list}
    print(f"[OK] Loaded {len(GENERAL_EMOTES_MAP)} emotes from emotes.json")
except Exception as _e:
    print(f"[ERR] emotes.json load error: {_e}")

try:
    with open(SINGLE_EMOTE_PATH, "r", encoding="utf-8") as _f:
        _single_list = json.load(_f)
    for item in _single_list:
        SINGLE_EMOTES_MAP[int(item["Number"])] = int(item["Id"])
    print(f"[OK] Loaded {len(SINGLE_EMOTES_MAP)} single emotes from singele_emote.json")
except Exception as _e:
    print(f"[WARN] singele_emote.json not loaded, using fallback: {_e}")

try:
    with open(EMOTE_MENU_PATH, "r", encoding="utf-8") as _f:
        EMOTE_MENU = json.load(_f)
    print(f"[OK] Loaded emote_menu.json")
except Exception as _e:
    print(f"[WARN] emote_menu.json not loaded: {_e}")

NAME_EMOTES = {
    "ak": 909000063, "scar": 909000068, "mp40": 909000075,
    "m1014": 909000081, "xm8": 909000085, "famas": 909000090,
    "ump": 909000098, "m1887": 909035007, "woodpecker": 909042008,
    "groza": 909041005, "m4a1": 909033001, "thompson": 909038010,
    "g18": 909038012, "parafal": 909045001, "p90": 909049010,
    "m60": 909051003, "fist": 909037011, "ring": 909050009,
    "heart": 909038004, "love": 909000010, "dance": 909000027,
    "hello": 909000001, "hi": 909000001, "money": 909000129,
    "lol": 909000002, "sad": 909038005, "angry": 909000014,
    "chicken": 909000006, "dab": 909000005, "selfie": 909000040,
    "shower": 909051004, "flower": 909051002, "petals": 909051013,
}

# ===============================================================
# HELPERS
# ===============================================================
def load_spam_targets():
    if os.path.exists(SPAM_TARGETS_FILE):
        with open(SPAM_TARGETS_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_spam_targets():
    with open(SPAM_TARGETS_FILE, "w") as f:
        json.dump(list(spam_targets), f)

spam_targets = load_spam_targets()

def get_random_color():
    colors = [
        "[FF0000]", "[00FF00]", "[0000FF]", "[FFFF00]", "[FF00FF]", "[00FFFF]", "[FFFFFF]", "[FFA500]",
        "[A52A2A]", "[800080]", "[000000]", "[808080]", "[C0C0C0]", "[FFC0CB]", "[FFD700]", "[ADD8E6]",
        "[90EE90]", "[D2691E]", "[DC143C]", "[00CED1]", "[9400D3]", "[F08080]", "[20B2AA]", "[FF1493]",
        "[7CFC00]", "[B22222]", "[FF4500]", "[DAA520]", "[00BFFF]", "[00FF7F]", "[4682B4]", "[6495ED]",
        "[5F9EA0]", "[DDA0DD]", "[E6E6FA]", "[B0C4DE]", "[556B2F]", "[8FBC8F]", "[2E8B57]", "[3CB371]",
        "[6B8E23]", "[808000]", "[B8860B]", "[CD5C5C]", "[8B0000]", "[FF6347]", "[FF8C00]", "[BDB76B]"
    ]
    return random.choice(colors)

def get_random_avatar():
    return random.choice([902050001, 902050002, 902050003, 902039016, 902050004, 902047011, 902047010, 902049015, 902050006, 902049020])

def get_random_sticker():
    pack_id, start, end = random.choice([("1200000001", 1, 24), ("1200000004", 1, 15), ("1200000002", 1, 13)])
    return f"[1={pack_id}-{random.randint(start, end)}]"

def xMsGFixinG(n):
    return '|'.join(str(n)[i:i + 3] for i in range(0, len(str(n)), 3))

async def encrypt_packet(packet_hex, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(bytes.fromhex(packet_hex), AES.block_size)).hex()

# ===============================================================
# AUTH & DECODE
# ===============================================================
def build_ob55_online_auth(account_uid, token, kts, key, iv):
    token_bytes = token.encode("utf-8")
    cipher = AES.new(key, AES.MODE_CBC, iv)
    enc_token = cipher.encrypt(pad(token_bytes, 16))
    opcode = bytes.fromhex("830c")
    uid_bytes = int(account_uid).to_bytes(8, byteorder="big")
    kts_bytes = int(kts).to_bytes(4, byteorder="big")
    len_bytes = len(enc_token).to_bytes(8, byteorder="big")
    return opcode + uid_bytes + kts_bytes + len_bytes + enc_token, enc_token

def create_auth_token_chat(account_id, jwt_token, timestamp, key, iv):
    try:
        K = bytes.fromhex(key) if isinstance(key, str) else key
        V = bytes.fromhex(iv) if isinstance(iv, str) else iv
        ct = AES.new(K, AES.MODE_CBC, V).encrypt(pad(jwt_token.encode('utf-8'), AES.block_size))
        return (bytes.fromhex('6d19') + int(account_id).to_bytes(8, 'big') + int(timestamp).to_bytes(4, 'big') + len(ct).to_bytes(4, 'big') + ct).hex()
    except:
        return None

async def cHTypE(H):
    return 'Squid' if not H else 'CLan' if H == 1 else 'PrivaTe'

async def DecodeWhisperMessage(hex_packet):
    proto = DEcwHisPErMsG_pb2.DecodeWhisper()
    proto.ParseFromString(bytes.fromhex(hex_packet))
    return proto

async def get_colorful_message(message_text, message_number):
    color_palette = ["FF0000", "FFFF00", "0000FF", "FF00FF", "00FFFF", "FFA500", "FF1493", "00FF7F", "7B68EE", "FF66CC", "00CED1", "FF69B4"]
    return f"[C][B][{color_palette[(message_number - 1) % len(color_palette)]}]{message_text}"

# ===============================================================
# PACKET BUILDERS
# ===============================================================
async def NewClanChatPacket(message_text, key, iv, clan_id=3102281341):
    fields = {1: 16801068917, 2: 18, 4: 1, 5: {1: 16801068917, 2: clan_id, 3: 1, 4: 'AGS COMMUNITY', 5: 1785944381, 7: 6, 9: {1: message_text, 4: 301, 8: 'AGS COMMUNITY', 13: '', 14: {1: 16801068917}, 18: {1: 16801068917, 3: 1, 4: ''}}, 10: 'ar', 13: {2: 1, 3: 1}, 14: '', 16: int(time.time() * 1000)}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', key, iv)

async def SEndMsG(H, message, Uid, chat_id, key, iv):
    TypE = await cHTypE(H)
    if TypE == 'Squid':
        return await xSEndMsgsQ(message, chat_id, key, iv)
    elif TypE == 'CLan':
        return await NewClanChatPacket(message, key, iv, chat_id)
    elif TypE == 'PrivaTe':
        return await xSEndMsg(message, 2, Uid, Uid, key, iv)

async def SEndPacKeT(OnLinE, ChaT, TypE, PacKeT):
    if TypE == 'ChaT' and ChaT:
        whisper_writer.write(PacKeT); await whisper_writer.drain()
    elif TypE == 'OnLine':
        online_writer.write(PacKeT); await online_writer.drain()

async def safe_send_message(chat_type, message, uid, chat_id, key, iv, max_retries=3):
    for attempt in range(max_retries):
        try:
            packet = await SEndMsG(chat_type, message, uid, chat_id, key, iv)
            if packet:
                await SEndPacKeT(whisper_writer, online_writer, 'ChaT', packet)
                return True
        except Exception:
            pass
        await asyncio.sleep(0.5)
    return False

async def JoinSq_original(code, K, V):
    skinz = {1: 4, 2: {4: "\u0001\u0007\t\n\u000b\u0012\u0019 '", 5: str(code), 6: 6, 8: 1,
        9: {1: "08FFF3BE903F27DF0203110111110000006B0003006800169194106F13CF106E4676251411010404dfe9e8b5ca3ca4f96a3119c00000004f03060301cacfa16d",
            2: 130, 3: "tY_S\u0013\b\u0001M\u0002\u0000T\u0000\u0005\u000e\b\t\u0002\u0000\u0003U\u0003\u0001V\u000fR\u000e\tRQ\u0002\u0004\u0005US\u0003XS\u0005\u0001\u0002\u0011\u0001\u0002JuTAEN\u001e\u0002\u001c\u0002\u001f\u0013\b\u0003M\u001cDbz_Q@}p_QOgsC\u001dYVI\u0004UAAj_ga\u0004\u0012\u0000K\u001d\u0007_t\u0019b\bCx\u0002UeGat\u001fTTCBLER`\u0006\u0001\r\f\u0012\u0006\u0005N^^\u0002acH~r\u0004_\u0003RO|\u000bcd_@~`Rnqrgh\n\u0015\nL\\Nh\u0000~G\u000et\u0000eb]VQ\u0006t^F[ZIGxCdZD\u000b\u0011\u0002OA~LP@\u000fcSDyATQApaT^{|wa]\\\u0001E\u000f\u0013\nJfxve}\u0004J\u0003c{YL\u0007^^yDYQf\bhe\u0005_wg\r\u0010\u0007\bEHpX@||\u0002Z\\uTGyA\u0001JP\u0005t~VkTE\u0000J\\\u000b\u0013\nMr\u0018zTzK}qE]vnvwROuheYvwduvQ\r\u001a\u0005M\u0006z\u001dfXfzvHFc~dXUz}O\u001aB\u0005t\u0002i\u001co_\u0004\u0012\u0003\u0007J\u0006b\u0003\u000eqlfvbEstgu~wB\u0001v@`yI\u0002ZPx\f\u0014\u0003NR\u0002yBZvuD_cd\u0004q]lH]\u0007bD}pCe\t\u0004t\n",
            4: "w^_R", 6: 11, 7: "\u0014\u0004aqrg\u0015\u0013", 8: "1.132.1", 9: 3, 10: 2,
            11: "\u0003bbSQ6wxegh9qAdV2KyoVleA17yPmYF+yTnOrl+JMknmppeUBe5ZsiHueP2mZZ4KOs6b2Ail1S9z3qIeU9hGFZ2M6PP39/zjIc/RFVPAkgDagySswMVmYaPhkzU5IqNPow2843fyQUz9xI10NdMhl1WiI4Y6wCXBotiUS9wSgujQ4j0fWXUyklCxBWo8r27hyoGSVrPdTPXFMnJJpPRRFFmWqc3fWvMg+BNfxSRJOZRSrkzG0nNvSIJ4uZB2pqAlHIPEYx7bI6zsgwUVDiLZJKTUTyuCGbOd1DegDUFfazFesTG1LJknT5WhgzCsrBIy+f2l+LeJe5DW7wEwNaHambM7ECXcJcLIhB9kJJsW0tFvXkk3HSdcQ8N1K6wjSKWhpkW0kV8Zrjj0jkhS/7AZ6T9GJRIA827YDtTorBvbx1UkXjYrqYI1nSa2GaMexGnqlurc5DE3v1R+mUBI9GqmjEPgTSYVBxyeCdQMHaMXGtspAhvkiO84ToU87sP45pylDEfFOVoc/rcmdzWeqlYPsv6txKRtIHcb0cO+MoVShoU8ZUVRDF3znbqzVrscPIfplBaa79lwvQqzRubLl9XY="},
        11: {1: "IDC4", 2: 281, 3: "ME"}, 13: "fr", 16: "7OR\u0019", 20: "\b\u0015", 27: "\bH\u0010\u0003"}}
    return await GeneRaTePk((await CrEaTe_ProTo(skinz)).hex(), '0515', K, V)

async def MahirAccepted(uid, code, K, V, region):
    fields = {1: 4, 2: {1: int(uid), 3: int(uid), 4: "rYUW\u0017\t\u0007NR\u000f\u0005\u0004\\W\u0002\u000fV\u0004TPQ\u0003\u000f\u0005\u0004]\u0005\u000b\u0000\u0002W\u0005\r\nVY\u0004\u0007\u0007\u0007\u0017\u0001\bNQ\fS\u0005\u000e\u0006\f\u0005\rT\u0002\r\u0000TS\u0007U\u0004X\u0006RY\u0005\u0003\u0003SW\u0000\u000eQ\u0000^\u0014\u0003\u0004JXS\u000f\u0000g{gqfePblEZJp{_xU\bmQW\f\u0007\u000f\u0015\u0007H\\U^CHXh@Ax`\u000f~\rPN~Nz\\\u001fr_ckPU\u000b\u0015\u0005\u0003Ekfp\u007fcY\u0001nWV\u0002\u0005azE~N\u0007HTg\u0007w}@\u0002{\t\u0013\u0001NeNP]DUf|]ugINs{\u0001\\rAgB_\u0004fA]\u0004\r\u001a\u0000HpOv\\\u0005|gS\u0019\\A\u007fWW\u0003\u007fTqFGi\u0004Qr\u0019dW\u0004\u0011\rD\u0002yeZ]A\u0016a\u0007Ungeg\u0007E\\P\u001b\u000b\u0004\u0005dd\ff\r\u000f\u0017\t\u000fNRyZd\u0012tZ\fe\u0007AGv\u007fw]{P\u001c\u007ff\u0005ZJK\u0004\u0005\u0014\u0001Jgq\u001frymsB\u0001\u000fd`\u001bj~[}\u0004SDZ|IxKB\u0000\n\u0011\u0002J^`tjYN\u0007WQdE[PQ\u0002_{VP`S\t\u007f\u001dP\n\u000f\u000f\u0015\u0004\u0004L{V\u0003@yP[rgJ{Hpk\u0001\u000bw\u0001Agt_\u0003HxPc\u000b\u0017\u0005E`y\ngWoy\u0006S{A\u001b``Y\u0002Xzw}dDWOKsg\t\u0013\u000eNf\u000e\\`\u0005AwJc\u0003BM\u0001^\u0000R\u0002Qoh]tbS~`G\r\u001a\u0004HibAQ\u000f^XNt~kDUWaeaNqcLQ]Py[G\u0004",
            8: 1, 9: {1: "08FBA33CFF105FDD02030A01111100000003000100020000B687046B0D6D2083467625141101030175a63c900e748c3f6a311e04000000ff00040202cacfa16d",
            2: 197, 3: "735154531406054a035305025a0e50560f5100040250020f5e0401520653000303505e0d520302501500064d705548424e1f051a001e12040a441d45677f5a56477574565e4f6274451d585849005a4f456d5b64670c1400496d017842740c670100040069536e72586c02016e657e566b524403081500044d0d515b637f757c19095c7c510b00417f565e5e066f5b584d6e02400a160e4d58496d0177400e750763605c575d0f7d5f475e5f4c407f4b60534b0b140549751e66407a4860726e44400e6103557e515c646f43577106077b60051b0f4b4e474e58457e4f615c01406000051e0361516e7b67614e040102540c1609004a0e40730f62517f446a135179507e706850547f7e7a67795553597c0a1206445b456640046265725c4d505d446d50737b7c42035970486370645e0b12034d506f5c7a1c554f574b0e765a0f0a7364505203477569456c6c420f0a1604014b647149136c186f795f5d78755e550e7842545e53747b08705f7f5d0a14004a08666b5a5b5f00045c7f5e584d72584262705f56055c61475564790515004b76514178587f52797a0f077a070953507d7f4d784f794f667b4256081b0e4a75627d4778417a06717574747c4c78557b4b7a0a697f0e714573600a",
            4: "{Y_R", 6: 13, 7: "1c6f017306741513", 8: "2.126.22", 9: 2, 10: 1,
            11: "036262535136784d584e38742b416456324b796f566c6537392f763672324d4773683377706379634f6b6b6f7447397934523930517432797246474c464c624c777a7747344d4d5257623146756d2b6556777a62597736743973492b787059612f55596e43465a59485235713348705830306c485a6f3632565145574e7145705866414c38734a754646575247386d376f5444566a4c484c576e714c52576f4e653236437a734c346a4144482b71694b55384d71476c5936546669544863716c487a345568463869396a365233366d49774b71746c36714f797568513854367945714b69742f45466d2b3636634b787649304f384d6c41385166454b6253467366477a2f30684e6a543873305369722f3962635a2f4679376c752f61632f366765704d415734566b442b36374f535756473665377a775a79312b797a42334b70632b7571782b577437414d39727761644439575765704570567849526d66654f5847627775787a68574b5664344c49586f415a364b387063647450627953575857455135706a542b653669365a2f6177444a3179356f774d5a534f64487262392b7877424a4d444f7848565a7a483372547a30314a316738517675466b656c3042433746473630683456427041494457487956684e794b4f5145507139467a4a6272686b316146306768766578512f6a2f484767426a5268675134645243372b477a5a687a2b77505967376454746f2b494d56363774642b54435653314234346b4148395a6d415872763758615941626477644e664f533170484875736b7336346f72463452534d3772656345417661484e61484854314c5545686e786a5a616d4d4f303d"},
            10: str(code), 11: {1: "IDC3", 2: 84, 3: "BD"}, 13: "en", 16: "374f5219",
            20: {1: 21}, 23: "a_1477547277882450725", 27: {1: 2, 2: 8}}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)

async def leave_channel_req(channel_id, channel_type, key, iv):
    fields = {1: 4, 2: {1: int(channel_id), 2: int(channel_type), 3: "en"}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '1215', key, iv)

async def SPamSqForSpm(Uid, K, V):
    same_value = random.choice([4096, 16384, 8192])
    fields = {1: 33, 2: {1: int(Uid), 2: "ME", 3: 1, 4: 1,
        5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]), 6: "iG:[C][B][FF0000] @AGS_COMMUNITY",
        7: 330, 8: 1000, 10: "ME",
        11: bytes([49,97,99,52,98,56,48,101,99,102,48,52,55,56,97,52,52,50,48,51,98,102,56,102,97,99,54,49,50,48,102,53]),
        12: 1, 13: int(Uid),
        14: {1: 2203434355, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
        16: 1, 17: 1, 18: 312, 19: 46, 23: bytes([16, 1, 24, 1]),
        24: await xBunnEr(), 26: "", 28: "",
        31: {1: 1, 2: same_value}, 32: same_value,
        34: {1: int(Uid), 2: 8, 3: bytes([15,6,21,8,10,11,19,12,17,4,14,20,7,2,1,5,16,3,13,18])}},
        10: "en", 13: {2: 1, 3: 1}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', K, V)

async def GhostPakcet(player_id, nm, secret_code, key, iv):
    fields = {1: 61, 2: {1: int(player_id), 2: {1: int(player_id), 2: 1159,
        3: f"[b][c]{get_random_color()}{nm}", 5: 12, 6: 999, 7: 1,
        8: {2: 1, 3: 1}, 9: 3}, 3: secret_code}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0515', key, iv)

async def xBaNchaTxSkInZ(uidd, K, V):
    return await GeneRaTePk((await CrEaTe_ProTo({1: 3, 2: {1: int(uidd), 3: "fr", 4: "1750728024661459697_3qind8eeqs"}})).hex(), '1215', K, V)

async def send_sticker_packet(target_uid, chat_id, key, iv, nickname="AGS"):
    try:
        sticker_value = get_random_sticker()
        fields = {1: 1, 2: {1: int(target_uid), 2: int(chat_id),
            5: int(time.time()), 8: f'{{"StickerStr" : "{sticker_value}", "type":"Sticker"}}',
            9: {1: f"[C][B][FF0000]{nickname}", 2: get_random_avatar(), 4: 330, 5: 827001007,
                8: "AGS COMMUNITY", 10: 1, 11: 66, 12: 66, 13: {1: 2},
                14: {1: 1158053040, 2: 8, 3: b"\x10\x15\x08\x0a\x0b\x15\x0c\x0f\x11\x04\x07\x02\x03\x0d\x0e\x12\x01\x05\x06"}},
            10: "en", 13: {2: 2, 3: 1}, 14: {}}}
        packet_hex = (await CrEaTe_ProTo(fields)).hex()
        encrypted = await encrypt_packet(packet_hex, key, iv)
        pl = len(encrypted) // 2
        hl = f"{pl:04x}"
        prefix = "121500" + ("0" * (6 - len(hl)))
        return bytes.fromhex(prefix + hl + encrypted)
    except Exception as e:
        print(f"[ERR] Sticker error: {e}")
        return None

async def animation_packet(animation_id, key, iv):
    fields = {1: 88, 2: {1: {1: int(animation_id)}}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    pl = len(encrypted) // 2
    hl = format(pl, 'x')
    final = "051500" + "0" * (6 - len(hl)) + hl + encrypted
    return bytes.fromhex(final)

async def Look_Changer(bundle_id, key, iv, look_type=1, region="bd"):
    fields = {1: 88, 2: {1: {1: bundle_id, 2: look_type}, 2: 2}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    hl = await DecodE_HeX(len(encrypted) // 2)
    if region.lower() == "ind": pt = "0514"
    elif region.lower() == "bd": pt = "0519"
    else: pt = "0515"
    if len(hl) == 2: h = f"{pt}000000"
    elif len(hl) == 3: h = f"{pt}00000"
    elif len(hl) == 4: h = f"{pt}0000"
    elif len(hl) == 5: h = f"{pt}000"
    else: h = f"{pt}000000"
    return bytes.fromhex(h + hl + encrypted)

async def Room_Spam(Uid, Rm, Nm, K, V):
    fields = {1: 78, 2: {1: int(Rm), 2: "iG:[C][B][FF0000]AGS COMMUNITY", 3: {2: 1, 3: 1},
        4: 330, 5: 6000, 6: 201, 10: get_random_avatar(), 11: int(Uid), 12: 1,
        15: {1: 1, 2: 32768}, 16: 32768,
        18: {1: 11481904755, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
        31: {1: 1, 2: 32768}, 32: 32768,
        34: {1: int(Uid), 2: 8, 3: bytes([15,6,21,8,10,11,19,12,17,4,14,20,7,2,1,5,16,3,13,18])}}}
    return await GeneRaTePk((await CrEaTe_ProTo(fields)).hex(), '0e15', K, V)

async def banecipher(target_uid, key, iv):
    banner_text = ".\n.\n.\n[b][FF0000]AGS COMMUNITY[00FF00]\n.\n.\n."
    fields = {1: 5, 2: {1: int(target_uid), 2: 1, 3: int(target_uid), 4: banner_text}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    hl = await DecodE_HeX(len(encrypted) // 2)
    if len(hl) == 2: f = "0515000000"
    elif len(hl) == 3: f = "051500000"
    elif len(hl) == 4: f = "05150000"
    elif len(hl) == 5: f = "0515000"
    else: f = "0515000000"
    return bytes.fromhex(f + hl + encrypted)

async def banecipher1(target_uid, key, iv):
    gay_text = ".\n.\n.\n[b][FF0000]AGS COMMUNITY[00FF00]\n.\n.\n."
    fields = {1: int(target_uid), 2: 5, 4: 50, 5: {1: int(target_uid), 2: gay_text}}
    packet_hex = (await CrEaTe_ProTo(fields)).hex()
    encrypted = await encrypt_packet(packet_hex, key, iv)
    hl = await DecodE_HeX(len(encrypted) // 2)
    if len(hl) == 2: f = "0515000000"
    elif len(hl) == 3: f = "051500000"
    elif len(hl) == 4: f = "05150000"
    elif len(hl) == 5: f = "0515000"
    else: f = "0515000000"
    return bytes.fromhex(f + hl + encrypted)

async def convert_kyro_to_your_system(target_uid, chat_id, key, iv, nickname="AGS", title_id=None):
    try:
        if title_id is None:
            available_titles = [905090075, 904990072, 904990069, 905190079, 904090014, 904090015, 904090024, 904090025, 904090026, 904090027, 904990070, 904990071]
            title_id = random.choice(available_titles)
        fields = {1: 1, 2: {1: int(target_uid), 2: int(chat_id),
            5: int(time.time()),
            8: f'{{"TitleID":{title_id},"type":"Title"}}',
            9: {1: f"[C][B][FF0000]{nickname}", 2: get_random_avatar(), 4: 330, 5: 827001007, 8: "AGS COMMUNITY", 10: 1, 11: 1, 13: {1: 2},
                14: {1: 1158053040, 2: 8, 3: b"\x10\x15\x08\x0a\x0b\x15\x0c\x0f\x11\x04\x07\x02\x03\x0d\x0e\x12\x01\x05\x06"}},
            10: "en", 13: {2: 2, 3: 1}, 14: {}}}
        packet_hex = (await CrEaTe_ProTo(fields)).hex()
        encrypted = await encrypt_packet(packet_hex, key, iv)
        pl = len(encrypted) // 2
        hl = f"{pl:04x}"
        prefix = "121500" + ("0" * (6 - len(hl)))
        return bytes.fromhex(prefix + hl + encrypted)
    except Exception as e:
        print(f"[ERR] Title error: {e}")
        return None

async def xSEndMsgsQQ(Msg, id, K, V):
    fields = {1: id, 2: id, 4: Msg, 5: 1756580149, 7: 2, 8: 904990072,
        9: {1: "AGS COMMUNITY", 2: get_random_avatar(), 4: 330, 5: 1001000001, 8: "AGS COMMUNITY", 10: 1, 11: 1, 13: {1: 2},
            14: {1: 1158053040, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0015\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"}},
        10: "en", 13: {2: 2, 3: 1}}
    Pk = (await CrEaTe_ProTo(fields)).hex()
    Pk = "080112" + await EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return await GeneRaTePk(Pk, '1201', K, V)

# ===============================================================
# LOOPS
# ===============================================================
async def spm_loop(uid, key, iv, interval=0.5):
    while True:
        try:
            if online_writer is not None:
                packet = await SPamSqForSpm(uid, key, iv)
                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', packet)
            else:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            break
        except Exception:
            pass
        await asyncio.sleep(interval)

async def ban_loop(key, iv, interval=0.5):
    global ban_running, ban_targets
    ban_running = True
    while ban_running:
        if online_writer is not None and ban_targets:
            for uid in list(ban_targets):
                try:
                    ban_pkt = await xBaNchaTxSkInZ(uid, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'OnLine', ban_pkt)
                except Exception:
                    pass
        await asyncio.sleep(interval)

async def evo_gun_cycle(uids, evo_ids_list, key, iv, region):
    global evo_cycle_running
    cc = 0
    while evo_cycle_running:
        cc += 1
        for emote_id in evo_ids_list:
            if not evo_cycle_running:
                break
            for uid_str in uids:
                try:
                    H = await Emote_k(int(uid_str), int(emote_id), key, iv, region)
                    await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                except Exception:
                    pass
            if evo_cycle_running:
                for i in range(5):
                    if not evo_cycle_running:
                        break
                    await asyncio.sleep(1)
        if evo_cycle_running:
            await asyncio.sleep(2)

async def fast_emote_spam(uids, emote_id, key, iv, region):
    global fast_spam_running
    count = 0
    while fast_spam_running and count < 25:
        for uid in uids:
            try:
                H = await Emote_k(int(uid), int(emote_id), key, iv, region)
                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
            except Exception:
                pass
        count += 1
        await asyncio.sleep(0.1)

async def custom_emote_spam(uid, emote_id, times, key, iv, region):
    global custom_spam_running
    count = 0
    while custom_spam_running and count < times:
        try:
            H = await Emote_k(int(uid), int(emote_id), key, iv, region)
            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
            count += 1
            await asyncio.sleep(0.1)
        except Exception:
            break

async def reject_spam_loop(target_uid, key, iv):
    global reject_spam_running
    count = 0
    while reject_spam_running and count < 150:
        try:
            p1 = await banecipher1(target_uid, key, iv)
            p2 = await banecipher(target_uid, key, iv)
            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', p1)
            await asyncio.sleep(0.1)
            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', p2)
            count += 1
            await asyncio.sleep(0.2)
        except Exception:
            break
    return count

async def msg_spam_loop(message_text, times, chat_id, key, iv, region):
    global msg_spam_running
    count = 0
    while msg_spam_running and count < times:
        try:
            colorful = await get_colorful_message(message_text, count + 1)
            msg_packet = await xSEndMsgsQQ(colorful, int(chat_id), key, iv)
            if msg_packet and whisper_writer:
                await SEndPacKeT(whisper_writer, online_writer, 'ChaT', msg_packet)
                count += 1
                await asyncio.sleep(0.1)
        except Exception:
            break
    return count

async def send_wave_messages(message_text, repeats, chat_id, key, iv, region):
    global msg_spam_running
    count = 0
    total_cycles = 0
    while msg_spam_running and total_cycles < repeats:
        try:
            for i in range(1, len(message_text) + 1):
                if not msg_spam_running:
                    break
                partial = message_text[:i]
                colorful = await get_colorful_message(partial, i)
                msg_packet = await xSEndMsgsQ(colorful, int(chat_id), key, iv)
                if msg_packet and whisper_writer:
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', msg_packet)
                    count += 1
                    await asyncio.sleep(0.1)
            for i in range(len(message_text) - 1, 0, -1):
                if not msg_spam_running:
                    break
                partial = message_text[:i]
                colorful = await get_colorful_message(partial, i)
                msg_packet = await xSEndMsgsQQ(colorful, int(chat_id), key, iv)
                if msg_packet and whisper_writer:
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', msg_packet)
                    count += 1
                    await asyncio.sleep(0.1)
            total_cycles += 1
        except Exception:
            break
    return count, total_cycles

async def freeze_emote_spam(uid, key, iv, region, chat_type, chat_id, sender_uid):
    global freeze_running
    FREEZE_EMOTES = [909052010, 909052010, 909052010]
    cycles = 0
    while freeze_running and cycles < 10:
        for emote_id in FREEZE_EMOTES:
            if not freeze_running:
                break
            try:
                emote_packet = await Emote_k(int(uid), emote_id, key, iv, region)
                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', emote_packet)
                await asyncio.sleep(0.1)
            except Exception:
                pass
        cycles += 1
        await asyncio.sleep(1)
    return cycles

# ===============================================================
# API CALLS
# ===============================================================
async def send_friend_request(target_uid, token, region):
    try:
        encrypted_id = Encrypt_ID(target_uid)
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        kb = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        ib = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
        cipher = AES.new(kb, AES.MODE_CBC, ib)
        ep = cipher.encrypt(pad(bytes.fromhex(payload), AES.block_size)).hex()
        url = "https://clientbp.ggpolarbear.com/RequestAddingFriend"
        headers = {"Authorization": f"Bearer {token}", "X-Unity-Version": "2018.4.11f1", "X-GA": "v1 1", "ReleaseVersion": "OB55", "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)"}
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=bytes.fromhex(ep), ssl=False) as r:
                return (True, "[OK] Friend request sent") if r.status == 200 else (False, f"[ERR] Status: {r.status}")
    except Exception as e:
        return False, f"[ERR] Error: {str(e)}"

async def remove_friend(target_uid, token, region):
    try:
        import RemoveFriend_Req_pb2
        msg = RemoveFriend_Req_pb2.RemoveFriend()
        msg.AuthorUid = int(admin_uid)
        msg.TargetUid = int(target_uid)
        kb = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        ib = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
        cipher = AES.new(kb, AES.MODE_CBC, ib)
        eb = cipher.encrypt(pad(msg.SerializeToString(), AES.block_size))
        url = "https://clientbp.ggpolarbear.com/RemoveFriend"
        headers = {'Authorization': f"Bearer {token}", 'User-Agent': "Dalvik/2.1.0 (Linux; Android 9)", 'Content-Type': "application/x-www-form-urlencoded", 'X-Unity-Version': "2018.4.11f1", 'X-GA': "v1 1", 'ReleaseVersion': "OB55"}
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=eb, headers=headers, ssl=False) as r:
                return (True, "[OK] Friend removed") if r.status == 200 else (False, f"[ERR] Status: {r.status}")
    except Exception as e:
        return False, f"[ERR] Error: {str(e)}"

async def check_banned(player_id):
    try:
        url = f"https://ff.garena.com/api/antihack/check_banned?lang=en&uid={player_id}"
        headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 10)", "Accept": "application/json", "referer": "https://ff.garena.com/en/support/", "x-requested-with": "B6FksShzIgjfrYImLpTsadjS86sddhFH"}
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, ssl=False) as r:
                if r.status == 200:
                    return True, await r.json()
                return False, f"Failed: {r.status}"
    except Exception as e:
        return False, f"Error: {str(e)}"

async def get_player_info(player_id):
    try:
        url = f"https://smt-info-api.vercel.app/info?uid={player_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    return True, await r.json()
                return False, f"HTTP {r.status}"
    except Exception as e:
        return False, str(e)

def format_player_info(data):
    if data.get("status") != "success":
        return [f"[B][C][FF0000]API Error: {data.get('message', 'Unknown')}"]
    b = data.get("BasicInformation", {})
    a = data.get("ActivityInformation", {})
    g = data.get("GuildInformation", {})
    l = data.get("LeaderInformation", {})
    p = data.get("PetDetails", {})
    ban = data.get("BanStatus", "Unknown")

    p1 = safe(f"""[B][C][{get_random_color()}] === PLAYER INFO (1/3) ===
[B][C][FFFFFF]Name: [00FF00]{b.get('Name', 'N/A')}
[B][C][FFFFFF]UID: [FFFF00]{b.get('UID', 'N/A')}
[B][C][FFFFFF]Region: [FF69B4]{b.get('Region', 'N/A')}
[B][C][FFFFFF]Level: [FFA500]{b.get('Level', 'N/A')}
[B][C][FFFFFF]Likes: [FF1493]{b.get('Likes', 'N/A')}
[B][C][FFFFFF]BR Rank: [00FFFF]{a.get('BRRank', 'N/A')} ({a.get('BRPoints', 0)} pts)
[B][C][FFFFFF]Ban Status: {ban}
[B][C][FFFFFF]Bio: [D3D3D3]{b.get('Signature', 'N/A')}
[B][C][{get_random_color()}] ======================""")

    p2 = safe(f"""[B][C][{get_random_color()}] === GUILD & LEADER (2/3) ===
[B][C][FFFFFF]Guild Name: [00FF7F]{g.get('GuildName', 'No Guild')}
[B][C][FFFFFF]Guild ID: [FFFF00]{g.get('GuildID', '0')}
[B][C][FFFFFF]Guild Level: [FFA500]{g.get('GuildLevel', '0')}
[B][C][FFFFFF]Members: [FF69B4]{g.get('LiveMembers', 0)}/{g.get('MaxMembers', 0)}

[B][C][FFFFFF]Leader Name: [00FFFF]{l.get('Name', 'N/A')}
[B][C][FFFFFF]Leader UID: [FFFF00]{l.get('UID', 'N/A')}
[B][C][FFFFFF]Leader Lvl: [FFA500]{l.get('Level', 'N/A')}
[B][C][FFFFFF]Leader BR: [00FF00]{l.get('BRRank', 'N/A')}
[B][C][{get_random_color()}] ======================""")

    p3 = safe(f"""[B][C][{get_random_color()}] === ACTIVITY & EXTRA (3/3) ===
[B][C][FFFFFF]Pet: [FF69B4]{p.get('PetNick', 'N/A')} (Lv {p.get('PetLevel', 0)})
[B][C][FFFFFF]Celebrity: [FFFF00]{b.get('CelebrityStatus', 'No')}
[B][C][FFFFFF]Honor Score: [00FF00]{b.get('HonorScore', 0)}
[B][C][FFFFFF]Created: [D3D3D3]{a.get('CreatedAt', 'N/A')}
[B][C][FFFFFF]Last Login: [D3D3D3]{a.get('LastLogin', 'N/A')}
[B][C][FFFFFF]BP Badges: [FFA500]{a.get('CurrentBpBadges', 0)}
[B][C][FFFFFF]Recent OB: [00FFFF]{a.get('MostRecentOB', 'N/A')}

[B][C][{get_random_color()}] Powered by AGS COMMUNITY""")
    return [p1, p2, p3]

def format_check_result(data):
    try:
        return safe(f"[b][c]{get_random_color()} BAN CHECK\n[b][c][FFFFFF]Type: {data.get('ban_type', 'Unknown')}\n[b][c][FFFFFF]Duration: {data.get('ban_duration', 'Unknown')}")
    except Exception as e:
        return f"[b][c]Error: {str(e)}"

# ===============================================================
# AUTO BOT SQUAD JOIN EVENT
# ===============================================================
async def bot_squad_join_event(leader_uid, key, iv, region, chat_id):
    try:
        bundles = [914000002, 914000003, 914038001, 914039001, 914042001, 914044001, 914047001, 914047002, 914048001, 914050001, 914051001, 914053001]
        chosen_bundle = random.choice(bundles)
        b_pkt = await Look_Changer(chosen_bundle, key, iv, look_type=1, region=region)
        if b_pkt and online_writer:
            online_writer.write(b_pkt)
            await online_writer.drain()
        await asyncio.sleep(1)

        random_evo = random.choice(EVO_IDS)
        H = await Emote_k(int(leader_uid), int(random_evo), key, iv, region)
        if H and online_writer:
            online_writer.write(H)
            await online_writer.drain()
        await asyncio.sleep(1)

        anims = [914000002, 914000003, 914038001, 914039001, 914042001, 914044001, 914047001, 914047002, 914048001, 914050001, 914051001, 914053001]
        chosen_anim = random.choice(anims)
        anim_pkt = await animation_packet(chosen_anim, key, iv)
        if anim_pkt and online_writer:
            online_writer.write(anim_pkt)
            await online_writer.drain()
        await asyncio.sleep(1)

        welcome_msg = safe(f"""[B][C][00FF00] === WELCOME TO AGS TCP PANEL ===
[B][C][FFFF00]Thanks for inviting me!
[B][C][FFFFFF]Dev: {CREDIT_DEV}
[B][C][FFFFFF]TG: {CREDIT_TG}
[B][C][00FF00]Let's play & enjoy!""")
        pkt = await SEndMsG(2, welcome_msg, leader_uid, chat_id, key, iv)
        if pkt and whisper_writer:
            whisper_writer.write(pkt)
            await whisper_writer.drain()
    except Exception as e:
        print(f"Bot squad join event error: {e}")

# ===============================================================
# TCP ONLINE HANDLER
# ===============================================================
async def TcPOnLine(ip, port, key, iv, AutHToKen, reconnect_delay=0.5):
    global online_writer, whisper_writer, region, pending_ghost_future, ghost_team_id, ghost_squad_code, emote_hijack, bot_uid
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            online_writer = writer
            token_bytes = bytes.fromhex(AutHToKen) if isinstance(AutHToKen, str) else AutHToKen
            writer.write(token_bytes)
            await writer.drain()
            print(f"[OK] ONLINE connected to {ip}:{port}")
            while True:
                data = await reader.read(9999)
                if not data:
                    break
                hex_data = data.hex()
                if not hex_data.startswith("0500"):
                    continue
                try:
                    packet_json = json.loads(await DeCode_PackEt(hex_data[10:]))
                except Exception:
                    continue
                try:
                    if ('5' in packet_json and 'data' in packet_json['5'] and '1' in packet_json['5']['data'] and '8' in packet_json['5']['data']):
                        owner = packet_json['5']['data']['1']['data']
                        code = packet_json['5']['data']['8']['data']
                        chat_code = None
                        try:
                            chat_code = packet_json['5']['data']['17']['data']
                        except Exception:
                            pass

                        join_pkt = await MahirAccepted(owner, code, key, iv, region)
                        if join_pkt and online_writer:
                            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', join_pkt)

                        await asyncio.sleep(2)

                        if chat_code:
                            asyncio.create_task(bot_squad_join_event(owner, key, iv, region, chat_code))
                except Exception:
                    pass
                try:
                    uid_g = packet_json['5']['data']['1']['data']
                    chat_code = packet_json['5']['data']['17']['data']
                    squad_code = packet_json['5']['data']['31']['data']
                    if uid_g is not None:
                        INV_JOIN = await AutH_Chat(3, uid_g, chat_code, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', INV_JOIN)
                except Exception:
                    pass
                try:
                    if pending_ghost_future and not pending_ghost_future.done():
                        f5 = packet_json.get('5', {}).get('data', {})
                        if '31' in f5:
                            ghost_squad_code = f5['31'].get('data')
                        if '1' in f5:
                            ghost_team_id = f5['1'].get('data')
                        if ghost_team_id and ghost_squad_code:
                            pending_ghost_future.set_result(True)
                except Exception:
                    pass
                try:
                    if packet_json.get('4', {}).get('data') == 8:
                        f5 = packet_json.get('5', {}).get('data', {})
                        if f5.get('2', {}).get('data') == 5:
                            chat_code = f5.get('17', {}).get('data')
                            if chat_code is not None:
                                LeAvE = await leave_channel_req(chat_code, 3, key, iv)
                                await SEndPacKeT(whisper_writer, online_writer, 'ChaT', LeAvE)
                except Exception:
                    pass
            writer.close()
            await writer.wait_closed()
            online_writer = None
        except Exception as e:
            print(f"Online error: {ip}:{port} - {e}")
            online_writer = None
        await asyncio.sleep(reconnect_delay)

# ===============================================================
# HELP MENU (9 PAGES) — no Unicode box chars
# ===============================================================
def get_help_pages():
    h1 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (1/9) ===
[b][c][FFFF00]SQUAD:
[b][c][FFFFFF]/5 [00FF00]-> 5-man team
[b][c][FFFFFF]/6 [00FF00]-> 6-man team
[b][c][FFFFFF]/3 [00FF00]-> 3-man team
[b][c][FFFFFF]/4 [00FF00]-> 4-man team
[b][c][FFFFFF]/join <code> [00FF00]-> Join squad
[b][c][FFFFFF]/exit [00FF00]-> Leave squad""")
    h2 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (2/9) ===
[b][c][FFFF00]ATTACK:
[b][c][FFFFFF]/spm <uid> [00FF00]-> Spam requests
[b][c][FFFFFF]/stp <uid> [00FF00]-> Stop spam
[b][c][FFFFFF]/msg <text> <times> [00FF00]-> Msg spam
[b][c][FFFFFF]/ban <uid> [00FF00]-> Ban loop
[b][c][FFFFFF]/reject <uid> [00FF00]-> Reject spam""")
    h3 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (3/9) ===
[b][c][FFFF00]EMOTES:
[b][c][FFFFFF]/e <uid> <number> [00FF00]-> Single emote
[b][c][FFFFFF]/e <name> [00FF00]-> Named emote
[b][c][FFFFFF]/evo <uid> <1-21> [00FF00]-> Evo emote
[b][c][FFFFFF]/evos [00FF00]-> Start evo cycle
[b][c][FFFFFF]/sevos [00FF00]-> Stop evo cycle
[b][c][FFFFFF]/sticker [00FF00]-> Random sticker""")
    h4 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (4/9) ===
[b][c][FFFF00]BUNDLE:
[b][c][FFFFFF]/b <1-12> [00FF00]-> Send bundle
[b][c][FFFFFF]/animation <1-12> [00FF00]-> Animation
[b][c][FFFFFF]/title [00FF00]-> Send title
[b][c][FFFFFF]/alltitles [00FF00]-> All titles""")
    h5 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (5/9) ===
[b][c][FFFF00]LOVE:
[b][c][FFFFFF]/love <name> [00FF00]-> Love messages
[b][c][FFFFFF]/propose <name> [00FF00]-> Propose
[b][c][FFFFFF]/flirt <name> [00FF00]-> Flirt
[b][c][FFFFFF]/kiss <name> [00FF00]-> Kiss
[b][c][FFFFFF]/hug <name> [00FF00]-> Hug
[b][c][FFFFFF]/marry <name> [00FF00]-> Marry
[b][c][FFFFFF]/bf <name> [00FF00]-> Boyfriend
[b][c][FFFFFF]/gf <name> [00FF00]-> Girlfriend""")
    h6 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (6/9) ===
[b][c][FFFF00]LOVE (PART 2):
[b][c][FFFFFF]/ship <name1> <name2> [00FF00]-> Ship
[b][c][FFFFFF]/crush <name> [00FF00]-> Crush
[b][c][FFFFFF]/breakup <name> [00FF00]-> Breakup
[b][c][FFFFFF]/later <name> [00FF00]-> Love letter
[b][c][FFFFFF]/sadlater <name> [00FF00]-> Sad letter""")
    h7 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (7/9) ===
[b][c][FFFF00]FUN (PART 1):
[b][c][FFFFFF]/joke [00FF00]-> Bangla joke
[b][c][FFFFFF]/gali <name> [00FF00]-> Gaali
[b][c][FFFFFF]/rt <name> [00FF00]-> Roast
[b][c][FFFFFF]/praisa <name> [00FF00]-> Praise
[b][c][FFFFFF]/slap <name> [00FF00]-> Slap
[b][c][FFFFFF]/punch <name> [00FF00]-> Punch
[b][c][FFFFFF]/kick <name> [00FF00]-> Kick
[b][c][FFFFFF]/bite <name> [00FF00]-> Bite
[b][c][FFFFFF]/lick <name> [00FF00]-> Lick""")
    h8 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (8/9) ===
[b][c][FFFF00]FUN (PART 2):
[b][c][FFFFFF]/dance [00FF00]-> Dance
[b][c][FFFFFF]/sing [00FF00]-> Sing
[b][c][FFFFFF]/cry [00FF00]-> Cry
[b][c][FFFFFF]/laugh [00FF00]-> Laugh
[b][c][FFFFFF]/scream [00FF00]-> Scream
[b][c][FFFFFF]/pray [00FF00]-> Pray
[b][c][FFFFFF]/shower [00FF00]-> Shower
[b][c][FFFFFF]/toilet [00FF00]-> Toilet""")
    h9 = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY BOT (9/9) ===
[b][c][FFFF00]GAMES:
[b][c][FFFFFF]/quiz [00FF00]-> Quiz
[b][c][FFFFFF]/truth [00FF00]-> Truth
[b][c][FFFFFF]/dare [00FF00]-> Dare
[b][c][FFFFFF]/wyr [00FF00]-> Would you rather
[b][c][FFFFFF]/8ball <q> [00FF00]-> Magic 8ball
[b][c][FFFFFF]/coinflip [00FF00]-> Coin toss
[b][c][FFFFFF]/rps [00FF00]-> Rock-paper-scissors
[b][c][FFFFFF]/rate <name> [00FF00]-> Rating
[b][c][FFFFFF]/zodiac [00FF00]-> Horoscope
[b][c][FFFFFF]/weather [00FF00]-> Weather
[b][c][FFFFFF]/luck <name> [00FF00]-> Fortune
[b][c][FFFFFF]/roll [00FF00]-> Dice
[b][c][FFFFFF]/meme [00FF00]-> Meme

[b][c][FFFF00]INFO:
[b][c][FFFFFF]/info <uid> [00FF00]-> Player Info
[b][c][FFFFFF]/check <uid> [00FF00]-> Ban Check
[b][c][FFFFFF]/mth <expr> [00FF00]-> Calculator

[b][c][FFFF00]ADMIN:
[b][c][FFFFFF]/on , /off [00FF00]-> Enable/Disable
[b][c][FFFFFF]/admin [00FF00]-> Developer Info
[b][c][FFFFFF]/ags [00FF00]-> This Menu""")
    return (h1, h2, h3, h4, h5, h6, h7, h8, h9)

# ===============================================================
# TCP CHAT HANDLER
# ===============================================================
async def TcPChaT(ip, port, AutHToKen, key, iv, ready_event, region, reconnect_delay=0.5):
    global whisper_writer, online_writer, spm_tasks, ToKen, bot_uid, bot_enabled, emote_hijack
    global spam_targets, evo_cycle_running, evo_cycle_task, ban_task, ban_running, ban_targets
    global fast_spam_running, fast_spam_task, custom_spam_running, custom_spam_task
    global msg_spam_running, msg_spam_task, mg_spam_task
    global reject_spam_running, reject_spam_task, freeze_running, freeze_task

    print(f"[NET] {region} -> TCP CHAT connecting...")
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            whisper_writer = writer
            bytes_payload = bytes.fromhex(AutHToKen) if isinstance(AutHToKen, str) else AutHToKen
            whisper_writer.write(bytes_payload)
            await whisper_writer.drain()
            ready_event.set()
            print(f"[OK] CHAT connected to {ip}:{port}")

            for tgt in spam_targets:
                if tgt not in spm_tasks or spm_tasks[tgt].done():
                    spm_tasks[tgt] = asyncio.create_task(spm_loop(tgt, key, iv))

            while True:
                data = await reader.read(9999)
                if not data:
                    break
                if not data.hex().startswith("120000"):
                    continue
                try:
                    response = await DecodeWhisperMessage(data.hex()[10:])
                    uid = response.Data.uid
                    chat_id = response.Data.Chat_ID
                    XX = response.Data.chat_type
                    inPuTMsG = response.Data.msg.lower()
                except Exception:
                    continue

                command_text = inPuTMsG.strip()
                command = command_text.split()[0].split("@")[0].lower() if command_text else ""

                if not bot_enabled and command not in ("/on", "/admin", "/help", "/ags", "help"):
                    continue

                # /help & /ags
                if command in ("/help", "help", "/ags", "ags") or command_text == "bot help":
                    pages = get_help_pages()
                    for i, page_text in enumerate(pages):
                        try:
                            await safe_send_message(XX, page_text, uid, chat_id, key, iv)
                        except Exception as e:
                            print(f"Help err: {e}")
                        await asyncio.sleep(3.5)

                # /admin
                elif command in ("/admin", "admin"):
                    msg = safe(f"""[b][c]{get_random_color()}] === AGS COMMUNITY ===

[b][c][00FFFF]Name: AGS COMMUNITY
[b][c][FFFFFF]Dev: {CREDIT_DEV}
[b][c][FFFFFF]Telegram: {CREDIT_TG}

[b][c][FFFF00]Free Fire Mini SRC Developer
[b][c][FFFFFF]AGS TCP BOT

[b][c]{get_random_color()}] Powered by AGS COMMUNITY""")
                    await safe_send_message(XX, msg, uid, chat_id, key, iv)

                # /on /off
                elif inPuTMsG.strip() == '/on':
                    if str(uid) != admin_uid:
                        await safe_send_message(XX, f"[B][C][FF0000]Only admin can use /on", uid, chat_id, key, iv)
                    else:
                        bot_enabled = True
                        await safe_send_message(XX, f"[B][C][00FF00]Bot is now ON", uid, chat_id, key, iv)
                elif inPuTMsG.strip() == '/off':
                    if str(uid) != admin_uid:
                        await safe_send_message(XX, f"[B][C][FF0000]Only admin can use /off", uid, chat_id, key, iv)
                    else:
                        bot_enabled = False
                        await safe_send_message(XX, f"[B][C][FF0000]Bot is now OFF", uid, chat_id, key, iv)

                # /evos /sevos
                elif inPuTMsG.startswith('/evos'):
                    if evo_cycle_task and not evo_cycle_task.done():
                        evo_cycle_running = False
                        evo_cycle_task.cancel()
                        await asyncio.sleep(0.3)
                    evo_cycle_running = True
                    evo_cycle_task = asyncio.create_task(evo_gun_cycle([str(uid)], EVO_IDS, key, iv, region))
                    await safe_send_message(XX, f"[B][C][00FF00]Evo cycle started", uid, chat_id, key, iv)
                elif inPuTMsG.strip() == '/sevos':
                    if evo_cycle_task and not evo_cycle_task.done():
                        evo_cycle_running = False
                        evo_cycle_task.cancel()
                        await safe_send_message(XX, f"[B][C][00FF00]Evo cycle stopped", uid, chat_id, key, iv)

                # /e EMOTE
                elif inPuTMsG.startswith('/e '):
                    parts = inPuTMsG.strip().split()
                    try:
                        if len(parts) < 2:
                            continue
                        last = parts[-1].lower()
                        is_num = last.isdigit() and int(last) in SINGLE_EMOTES_MAP
                        is_name = last in NAME_EMOTES
                        if not (is_num or is_name):
                            await safe_send_message(XX, f"[B][C][FF0000]Emote '{last}' not found", uid, chat_id, key, iv)
                            continue
                        tgt_uids = []
                        if len(parts) == 2:
                            tgt_uids.append(int(uid))
                        else:
                            for p in parts[1:-1]:
                                if p.isdigit():
                                    tgt_uids.append(int(p))
                        emote_id = SINGLE_EMOTES_MAP.get(int(last)) if is_num else NAME_EMOTES.get(last)
                        sc = 0
                        for t in tgt_uids:
                            try:
                                H = await Emote_k(t, int(emote_id), key, iv, region)
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                                sc += 1
                                await asyncio.sleep(0.1)
                            except Exception:
                                pass
                        if sc > 0:
                            await safe_send_message(XX, f"[B][C][00FF00]Emote sent to {sc} player(s)", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"E cmd error: {e}")

                # /evo
                elif inPuTMsG.startswith('/evo ') and not inPuTMsG.startswith('/evos'):
                    parts = inPuTMsG.strip().split()
                    try:
                        num = None
                        uids_l = []
                        for p in parts[1:]:
                            if p.isdigit():
                                if len(p) <= 2 and num is None:
                                    num = p
                                else:
                                    uids_l.append(p)
                        if not num or not uids_l:
                            await safe_send_message(XX, f"[B][C][FF0000]Usage: /evo <uid> <1-21>", uid, chat_id, key, iv)
                            continue
                        num_i = int(num)
                        if num_i not in EMOTE_MAP:
                            await safe_send_message(XX, f"[B][C][FF0000]Number must be 1-21", uid, chat_id, key, iv)
                            continue
                        emote_id = EMOTE_MAP[num_i]
                        for t in uids_l:
                            try:
                                H = await Emote_k(int(t), int(emote_id), key, iv, region)
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', H)
                                await asyncio.sleep(0.1)
                            except Exception:
                                pass
                        await safe_send_message(XX, f"[B][C][00FF00]Evo emote {num_i} sent", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Evo error: {e}")

                # /info
                elif inPuTMsG.strip().startswith('/info '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        await safe_send_message(XX, f"[B][C][FFFF00]Fetching info for {parts[1]}...", uid, chat_id, key, iv)
                        ok, data = await get_player_info(parts[1])
                        if ok:
                            msgs = format_player_info(data)
                            for m in msgs:
                                P = await SEndMsG(XX, m, uid, chat_id, key, iv)
                                await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                                await asyncio.sleep(2)
                        else:
                            await safe_send_message(XX, f"[B][C][FF0000]{data}", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /info <uid>", uid, chat_id, key, iv)

                # /check
                elif inPuTMsG.strip().startswith('/check '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        ok, result = await check_banned(parts[1])
                        reply = format_check_result(result) if ok else f"[B][C][FF0000]{result}"
                        P = await SEndMsG(XX, reply, uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /check <uid>", uid, chat_id, key, iv)

                # /mth
                elif inPuTMsG.strip().startswith('/mth'):
                    parts = inPuTMsG.strip().split(maxsplit=1)
                    if len(parts) < 2:
                        await safe_send_message(XX, f"[B][C][FFFF00]Usage: /mth 2+2", uid, chat_id, key, iv)
                    else:
                        expr = parts[1].strip().replace("x", "*").replace("X", "*")
                        try:
                            import re as _re
                            if not _re.match(r'^[\d\s\+\-\*\/\.\(\)\%]+$', expr):
                                raise ValueError("Invalid")
                            result = eval(expr)
                            if isinstance(result, float) and result == int(result):
                                result = int(result)
                            P = await SEndMsG(XX, safe(f"[B][C][00FFFF]Calculator\n\n[FFFF00]Expression: [FFFFFF]{expr}\n[00FF00]Result: [FFFFFF]{result}"), uid, chat_id, key, iv)
                            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                        except ZeroDivisionError:
                            await safe_send_message(XX, f"[B][C][FF0000]Division by zero", uid, chat_id, key, iv)
                        except Exception:
                            await safe_send_message(XX, f"[B][C][FF0000]Invalid expression", uid, chat_id, key, iv)

                # /add /remove (admin only)
                elif inPuTMsG.strip().startswith("/add ") and str(uid) == admin_uid:
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        try:
                            ok, msg = await send_friend_request(parts[1], ToKen, region)
                            reply = f"[B][C]{get_random_color()}{msg}"
                        except Exception as e:
                            reply = f"[B][C][FF0000]Error: {e}"
                    else:
                        reply = f"[B][C][FF0000]Usage: /add <uid>"
                    P = await SEndMsG(XX, reply, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith("/remove ") and str(uid) == admin_uid:
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        try:
                            ok, msg = await remove_friend(parts[1], ToKen, region)
                            reply = f"[B][C]{get_random_color()}{msg}"
                        except Exception as e:
                            reply = f"[B][C][FF0000]Error: {e}"
                    else:
                        reply = f"[B][C][FF0000]Usage: /remove <uid>"
                    P = await SEndMsG(XX, reply, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /join
                elif inPuTMsG.strip().startswith('/join '):
                    try:
                        code = inPuTMsG.split('/join ')[1].strip()
                        EM = await JoinSq_original(code, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', EM)
                        await safe_send_message(XX, f"[B][C]{get_random_color()}Joined squad: {code}", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Join error: {e}")

                # /exit /leave
                elif inPuTMsG.startswith('/exit') or inPuTMsG.startswith('/leave'):
                    await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(uid, key, iv))
                    await safe_send_message(XX, f"[B][C]{get_random_color()}Left squad", uid, chat_id, key, iv)

                # /5 /6 /3 /4
                elif inPuTMsG.startswith('/5') and not inPuTMsG.startswith('/50'):
                    try:
                        await safe_send_message(XX, f"[B][C]{get_random_color()}Creating 5-man team...", uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(uid, key, iv))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await OpEnSq(key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await cHSq(5, uid, key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await SEnd_InV(5, uid, key, iv, region))
                        await asyncio.sleep(3.5)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(None, key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]5-man team invitation sent!", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Team5 error: {e}")

                elif inPuTMsG.startswith('/6'):
                    try:
                        await safe_send_message(XX, f"[B][C]{get_random_color()}Creating 6-man team...", uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(uid, key, iv))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await OpEnSq(key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await cHSq(6, uid, key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await SEnd_InV(6, uid, key, iv, region))
                        await asyncio.sleep(3.5)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(None, key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]6-man team invitation sent!", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Team6 error: {e}")

                elif inPuTMsG.startswith('/3') and not inPuTMsG.startswith('/30'):
                    try:
                        await safe_send_message(XX, f"[B][C]{get_random_color()}Creating 3-man team...", uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await OpEnSq(key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await cHSq(3, uid, key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await SEnd_InV(3, uid, key, iv, region))
                        await asyncio.sleep(3.5)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(None, key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]3-man team invitation sent!", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Team3 error: {e}")

                elif inPuTMsG.startswith('/4'):
                    try:
                        await safe_send_message(XX, f"[B][C]{get_random_color()}Creating 4-man team...", uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await OpEnSq(key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await cHSq(4, uid, key, iv, region))
                        await asyncio.sleep(0.3)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await SEnd_InV(4, uid, key, iv, region))
                        await asyncio.sleep(3.5)
                        await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(None, key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]4-man team invitation sent!", uid, chat_id, key, iv)
                    except Exception as e:
                        print(f"Team4 error: {e}")

                # /spm /stp
                elif inPuTMsG.startswith('/spm '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        tgt = parts[1]
                        if tgt in spm_tasks:
                            spm_tasks[tgt].cancel()
                        spam_targets.add(tgt)
                        save_spam_targets()
                        spm_tasks[tgt] = asyncio.create_task(spm_loop(tgt, key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]Spam started for {tgt}", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /spm <uid>", uid, chat_id, key, iv)

                elif inPuTMsG.startswith('/stp '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1] in spm_tasks:
                        spm_tasks[parts[1]].cancel()
                        del spm_tasks[parts[1]]
                        if parts[1] in spam_targets:
                            spam_targets.remove(parts[1])
                            save_spam_targets()
                        await safe_send_message(XX, f"[B][C][00FF00]Spam stopped", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]No active spam", uid, chat_id, key, iv)

                # /gh (ghost)
                elif inPuTMsG.startswith('/gh '):
                    parts = inPuTMsG.split(' ', 2)
                    if len(parts) >= 3 and bot_uid is not None:
                        teamcode = parts[1].strip()
                        name = parts[2].strip()
                        try:
                            pending_ghost_future = asyncio.Future()
                            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await JoinSq_original(teamcode, key, iv))
                            try:
                                await asyncio.wait_for(pending_ghost_future, timeout=8.0)
                            except asyncio.TimeoutError:
                                await safe_send_message(XX, f"[B][C][FF0000]No response", uid, chat_id, key, iv)
                                pending_ghost_future = None
                                continue
                            await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await ExiT(None, key, iv))
                            await asyncio.sleep(0.2)
                            for _ in range(4):
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', await GhostPakcet(ghost_team_id, name, ghost_squad_code, key, iv))
                                await asyncio.sleep(0.1)
                            await safe_send_message(XX, f"[B][C][00FF00]Ghost joined as {name}", uid, chat_id, key, iv)
                            pending_ghost_future = None
                        except Exception as e:
                            await safe_send_message(XX, f"[B][C][FF0000]{e}", uid, chat_id, key, iv)
                            pending_ghost_future = None

                # /msg
                elif inPuTMsG.startswith('/msg '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) < 3:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /msg <text> <times>", uid, chat_id, key, iv)
                    else:
                        try:
                            times = int(parts[-1])
                            message = ' '.join(parts[1:-1])
                            if msg_spam_task and not msg_spam_task.done():
                                msg_spam_running = False
                                msg_spam_task.cancel()
                                await asyncio.sleep(0.1)
                            msg_spam_running = True
                            msg_spam_task = asyncio.create_task(msg_spam_loop(message, times, chat_id, key, iv, region))
                            await safe_send_message(XX, f"[B][C][00FF00]Sending {times}x: {message}", uid, chat_id, key, iv)
                        except ValueError:
                            await safe_send_message(XX, f"[B][C][FF0000]Usage: /msg <text> <times>", uid, chat_id, key, iv)

                elif inPuTMsG.strip() == '/stop msg':
                    if msg_spam_task and not msg_spam_task.done():
                        msg_spam_running = False
                        msg_spam_task.cancel()
                        await safe_send_message(XX, f"[B][C][00FF00]Msg spam stopped", uid, chat_id, key, iv)

                # /mg
                elif inPuTMsG.startswith('/mg '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) < 2:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /mg <text> [repeats]", uid, chat_id, key, iv)
                    else:
                        try:
                            message = parts[1]
                            repeats = int(parts[2]) if len(parts) > 2 else 5
                            if repeats > 10:
                                repeats = 10
                            if mg_spam_task and not mg_spam_task.done():
                                msg_spam_running = False
                                mg_spam_task.cancel()
                                await asyncio.sleep(0.1)
                            msg_spam_running = True
                            mg_spam_task = asyncio.create_task(send_wave_messages(message, repeats, chat_id, key, iv, region))
                            await safe_send_message(XX, f"[B][C][00FF00]Wave started: {message} x{repeats}", uid, chat_id, key, iv)
                        except ValueError:
                            await safe_send_message(XX, f"[B][C][FF0000]Usage: /mg <text> [repeats]", uid, chat_id, key, iv)

                # /ban
                elif inPuTMsG.startswith('/ban '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        if ban_task and not ban_task.done():
                            ban_running = False
                            ban_task.cancel()
                            ban_targets.clear()
                            await asyncio.sleep(0.3)
                        ban_targets.add(parts[1])
                        ban_task = asyncio.create_task(ban_loop(key, iv))
                        await safe_send_message(XX, f"[B][C][00FF00]Ban started on {parts[1]}", uid, chat_id, key, iv)
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /ban <uid>", uid, chat_id, key, iv)

                # /reject
                elif inPuTMsG.startswith('/reject '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        if reject_spam_task and not reject_spam_task.done():
                            reject_spam_running = False
                            reject_spam_task.cancel()
                            await asyncio.sleep(0.3)
                        await safe_send_message(XX, f"[B][C][FFFF00]Reject spam started on {parts[1]}", uid, chat_id, key, iv)
                        reject_spam_running = True
                        reject_spam_task = asyncio.create_task(reject_spam_loop(parts[1], key, iv))
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Usage: /reject <uid>", uid, chat_id, key, iv)

                elif inPuTMsG.strip() == '/reject_stop':
                    if reject_spam_task and not reject_spam_task.done():
                        reject_spam_running = False
                        reject_spam_task.cancel()
                        await safe_send_message(XX, f"[B][C][00FF00]Reject spam stopped", uid, chat_id, key, iv)

                # /fast
                elif inPuTMsG.startswith('/fast '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 3:
                        uids = []
                        emote_id = None
                        for p in parts[1:]:
                            if p.isdigit():
                                if len(p) > 3:
                                    uids.append(p)
                                else:
                                    emote_id = p
                        if uids and emote_id:
                            if fast_spam_task and not fast_spam_task.done():
                                fast_spam_running = False
                                fast_spam_task.cancel()
                            fast_spam_running = True
                            fast_spam_task = asyncio.create_task(fast_emote_spam(uids, emote_id, key, iv, region))
                            await safe_send_message(XX, f"[B][C][00FF00]Fast spam started", uid, chat_id, key, iv)

                # /p
                elif inPuTMsG.startswith('/p '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 4:
                        try:
                            tgt = parts[1]
                            emote_id = parts[2]
                            times = int(parts[3])
                            if times > 100:
                                times = 100
                            if custom_spam_task and not custom_spam_task.done():
                                custom_spam_running = False
                                custom_spam_task.cancel()
                                await asyncio.sleep(0.2)
                            custom_spam_running = True
                            custom_spam_task = asyncio.create_task(custom_emote_spam(tgt, emote_id, times, key, iv, region))
                            await safe_send_message(XX, f"[B][C][00FF00]Custom spam started: {emote_id} x{times}", uid, chat_id, key, iv)
                        except ValueError:
                            await safe_send_message(XX, f"[B][C][FF0000]Usage: /p <uid> <emote> <times>", uid, chat_id, key, iv)

                # /title & /alltitles
                elif inPuTMsG.strip().startswith('/title') or inPuTMsG.strip().startswith('/alltitles'):
                    titles_list = [905090075, 904990072, 904990069, 905190079, 904090014, 904090015, 904090024, 904090025, 904090026, 904090027, 904990070, 904990071]
                    await safe_send_message(XX, f"[B][C][FFFF00]Sending {len(titles_list)} titles...", uid, chat_id, key, iv)
                    for tid in titles_list:
                        try:
                            pkt = await convert_kyro_to_your_system(int(uid), chat_id, key, iv, nickname="AGS", title_id=tid)
                            if pkt and whisper_writer:
                                whisper_writer.write(pkt)
                                await whisper_writer.drain()
                            await asyncio.sleep(2)
                        except Exception as e:
                            print(f"Title error: {e}")
                    await safe_send_message(XX, f"[B][C][00FF00]All titles sent!", uid, chat_id, key, iv)

                # /animation
                elif inPuTMsG.strip().startswith('/animation'):
                    parts = inPuTMsG.strip().split()
                    anim_ids = {"1": 914000002, "2": 914000003, "3": 914038001, "4": 914039001, "5": 914042001, "6": 914044001, "7": 914047001, "8": 914047002, "9": 914048001, "10": 914050001, "11": 914051001, "12": 914053001}
                    if len(parts) < 2:
                        lst = "1-rampage\n2-cannibal\n3-devil\n4-scorpio\n5-frostfire\n6-paradox\n7-naruto\n8-aurora\n9-midnight\n10-itachi\n11-dreamspace\n12-eclipse"
                        await safe_send_message(XX, f"[B][C][FFFF00]Animations:\n{lst}", uid, chat_id, key, iv)
                    elif parts[1] in anim_ids:
                        try:
                            pkt = await animation_packet(anim_ids[parts[1]], key, iv)
                            if pkt and online_writer:
                                online_writer.write(pkt)
                                await online_writer.drain()
                            await safe_send_message(XX, f"[B][C][00FF00]Animation {parts[1]} sent!", uid, chat_id, key, iv)
                        except Exception as e:
                            print(f"Anim error: {e}")
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Animation not found", uid, chat_id, key, iv)

                # /b (bundle)
                elif inPuTMsG.strip().startswith('/b '):
                    parts = inPuTMsG.strip().split()
                    bundle_ids = {"1": 914000002, "2": 914000003, "3": 914038001, "4": 914039001, "5": 914042001, "6": 914044001, "7": 914047001, "8": 914047002, "9": 914048001, "10": 914050001, "11": 914051001, "12": 914053001}
                    if len(parts) < 2:
                        await safe_send_message(XX, f"[B][C][FFFF00]Usage: /b <1-12>", uid, chat_id, key, iv)
                    elif parts[1] in bundle_ids:
                        bid = bundle_ids[parts[1]]
                        try:
                            anim_pkt = await animation_packet(bid, key, iv)
                            if anim_pkt and online_writer:
                                online_writer.write(anim_pkt)
                                await online_writer.drain()
                            await asyncio.sleep(3)
                            b_pkt = await Look_Changer(bid, key, iv, look_type=1, region=region)
                            if b_pkt and online_writer:
                                online_writer.write(b_pkt)
                                await online_writer.drain()
                            await safe_send_message(XX, f"[B][C][00FF00]Bundle {parts[1]} sent!", uid, chat_id, key, iv)
                        except Exception as e:
                            print(f"Bundle error: {e}")
                    else:
                        await safe_send_message(XX, f"[B][C][FF0000]Bundle not found", uid, chat_id, key, iv)

                # /sticker
                elif inPuTMsG.strip().startswith('/sticker'):
                    try:
                        pkt = await send_sticker_packet(uid, chat_id, key, iv)
                        if pkt and whisper_writer:
                            whisper_writer.write(pkt)
                            await whisper_writer.drain()
                    except Exception as e:
                        print(f"Sticker error: {e}")

                # /love
                elif inPuTMsG.strip().startswith('/love '):
                    try:
                        name = inPuTMsG.strip()[6:].strip()
                        msgs = [
                            f"[B][C][FF1493]I love you {name}!",
                            f"[B][C][FF66CC]You are my everything {name}!",
                            f"[B][C][FF00FF]You are my world {name}!",
                            f"[B][C][FF69B4]You are my heartbeat {name}!",
                            f"[B][C][FF1493]Forever yours {name}!",
                        ]
                        for m in msgs:
                            P = await SEndMsG(XX, m, uid, chat_id, key, iv)
                            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print(f"Love error: {e}")

                # /propose
                elif inPuTMsG.strip().startswith('/propose '):
                    name = inPuTMsG.strip()[9:].strip()
                    msg = safe(f"[B][C][FF1493]Will you marry me {name}?")
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /flirt
                elif inPuTMsG.strip().startswith('/flirt '):
                    name = inPuTMsG.strip()[7:].strip()
                    flirts = [
                        f"[B][C][FF69B4]{name} your eyes are magic!",
                        f"[B][C][FF1493]{name} are you an angel?",
                        f"[B][C][FF66CC]{name} your smile makes me weak!",
                        f"[B][C][FF00FF]{name} you are my dream princess!",
                    ]
                    for m in flirts:
                        P = await SEndMsG(XX, m, uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                        await asyncio.sleep(1.2)

                # /kiss
                elif inPuTMsG.strip().startswith('/kiss '):
                    name = inPuTMsG.strip()[6:].strip()
                    msg = f"[B][C][FF1493]Kissed {name}!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /hug
                elif inPuTMsG.strip().startswith('/hug '):
                    name = inPuTMsG.strip()[5:].strip()
                    msg = f"[B][C][FF69B4]Hugged {name}!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /marry
                elif inPuTMsG.strip().startswith('/marry '):
                    name = inPuTMsG.strip()[7:].strip()
                    msg = f"[B][C][FF1493]Marry me {name}!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /bf /gf
                elif inPuTMsG.strip().startswith('/bf '):
                    name = inPuTMsG.strip()[4:].strip()
                    msg = f"[B][C][FF69B4]{name} is my boyfriend!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith('/gf '):
                    name = inPuTMsG.strip()[4:].strip()
                    msg = f"[B][C][FF69B4]{name} is my girlfriend!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /ship
                elif inPuTMsG.strip().startswith('/ship '):
                    parts = inPuTMsG.strip()[6:].split()
                    if len(parts) >= 2:
                        pct = random.randint(1, 100)
                        msg = f"[B][C][FF1493]{parts[0]} + {parts[1]} = {pct}%"
                    else:
                        msg = f"[B][C][FF0000]Usage: /ship <name1> <name2>"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /crush
                elif inPuTMsG.strip().startswith('/crush '):
                    name = inPuTMsG.strip()[7:].strip()
                    pct = random.randint(50, 100)
                    msg = f"[B][C][FF69B4]Crush on {name}: {pct}%"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /breakup
                elif inPuTMsG.strip().startswith('/breakup '):
                    name = inPuTMsG.strip()[9:].strip()
                    msg = f"[B][C][FF0000]Breakup with {name}!"
                    P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /later /sadlater
                elif inPuTMsG.strip().startswith('/later '):
                    try:
                        name = inPuTMsG.strip()[7:].strip()
                        msg = f"[B][C][FF1493]Dear {name}, my heart is yours forever."
                        P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                    except Exception as e:
                        print(f"Later error: {e}")

                elif inPuTMsG.strip().startswith('/sadlater '):
                    try:
                        name = inPuTMsG.strip()[10:].strip()
                        msg = f"[B][C][808080]Dear {name}, my heart is broken without you."
                        P = await SEndMsG(XX, msg, uid, chat_id, key, iv)
                        await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                    except Exception as e:
                        print(f"Sad error: {e}")

                # /joke
                elif inPuTMsG.strip() == '/joke':
                    jokes = [
                        "Teacher: Did you do homework?\nStudent: Sir, no electricity.\nTeacher: Why not during day?\nStudent: Daytime I sleep!\nLOL",
                        "Wife: Am I beautiful or your mom?\nHusband: Both are beautiful.\nWife: Say the truth!\nHusband: Truth is always bitter!",
                    ]
                    P = await SEndMsG(XX, f"[B][C][FFFF00]JOKE\n\n{random.choice(jokes)}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /gali
                elif inPuTMsG.strip().startswith('/gali '):
                    try:
                        name = inPuTMsG.strip()[6:].strip()
                        gali_list = [
                            "you fool!", "you chicken!", "you noob!", "you bot!",
                            "you clown!", "you ghost!", "you zero K/D!", "you joker!",
                        ]
                        for g in gali_list:
                            P = await SEndMsG(XX, f"[B][C][FF0000]{name} {g}", uid, chat_id, key, iv)
                            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print(f"Gali error: {e}")

                # /rt
                elif inPuTMsG.strip().startswith('/rt '):
                    try:
                        name = inPuTMsG.strip()[4:].strip()
                        roast_list = [
                            "you are a bot!", "you are a training dummy!",
                            "your headshot rate is negative!", "you run when you see enemy!",
                            "you are the biggest noob in FF!", "bots laugh at your gameplay!",
                        ]
                        for r in roast_list:
                            P = await SEndMsG(XX, f"[B][C][FF0000]{name} {r}", uid, chat_id, key, iv)
                            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                            await asyncio.sleep(1.5)
                    except Exception as e:
                        print(f"RT error: {e}")

                # /praisa
                elif inPuTMsG.strip().startswith('/praisa '):
                    try:
                        name = inPuTMsG.strip()[8:].strip()
                        praise_list = [
                            "you are amazing!", "your hard work will pay off!", "you are unique!",
                            "your future is bright!", "you are a natural leader!",
                            "your smile makes everyone's day!", "stay positive!",
                        ]
                        for p in praise_list:
                            P = await SEndMsG(XX, f"[B][C][00FF00]{name} {p}", uid, chat_id, key, iv)
                            await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)
                            await asyncio.sleep(0.8)
                    except Exception as e:
                        print(f"Praisa error: {e}")

                # /slap /punch /kick /bite /lick
                elif inPuTMsG.strip().startswith('/slap '):
                    name = inPuTMsG.strip()[6:].strip()
                    P = await SEndMsG(XX, f"[B][C][FF0000]Slapped {name}!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith('/punch '):
                    name = inPuTMsG.strip()[7:].strip()
                    P = await SEndMsG(XX, f"[B][C][FF0000]Punched {name}!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith('/kick '):
                    name = inPuTMsG.strip()[6:].strip()
                    P = await SEndMsG(XX, f"[B][C][FF0000]Kicked {name}!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith('/bite '):
                    name = inPuTMsG.strip()[6:].strip()
                    P = await SEndMsG(XX, f"[B][C][FF0000]Bit {name}!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip().startswith('/lick '):
                    name = inPuTMsG.strip()[6:].strip()
                    P = await SEndMsG(XX, f"[B][C][FF69B4]Licked {name}!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /dance /sing /cry /laugh /scream /pray /shower /toilet
                elif inPuTMsG.strip() == '/dance':
                    P = await SEndMsG(XX, "[B][C][FF00FF]Dancing!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/sing':
                    P = await SEndMsG(XX, "[B][C][00FFFF]La la la!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/cry':
                    P = await SEndMsG(XX, "[B][C][808080]I am crying...", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/laugh':
                    P = await SEndMsG(XX, "[B][C][FFFF00]Hahaha!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/scream':
                    P = await SEndMsG(XX, "[B][C][FF0000]AAAAAA!!!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/pray':
                    P = await SEndMsG(XX, "[B][C][00FF00]Praying...", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/shower':
                    P = await SEndMsG(XX, "[B][C][00FFFF]Showering...", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                elif inPuTMsG.strip() == '/toilet':
                    P = await SEndMsG(XX, "[B][C][808080]Going to toilet...", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /meme
                elif inPuTMsG.strip() == '/meme':
                    memes = [
                        "[B][C][FFFF00]MEME: Me when I pass exam - everyone shocked!",
                        "[B][C][FF69B4]MEME: Me going to sleep - eyes open morning!",
                        "[B][C][FF0000]MEME: Free Fire 1vs4 - I win!",
                        "[B][C][00FFFF]MEME: Me when I see food - hungry mode!",
                    ]
                    P = await SEndMsG(XX, random.choice(memes), uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /quiz
                elif inPuTMsG.strip() == '/quiz':
                    q, a = random.choice([
                        ("Capital of Bangladesh?", "Dhaka"),
                        ("Largest ocean?", "Pacific"),
                        ("National bird of Bangladesh?", "Doyel"),
                        ("1 km = how many meters?", "1000"),
                        ("Sun rises from which direction?", "East"),
                        ("Water chemical formula?", "H2O"),
                        ("National fruit of Bangladesh?", "Jackfruit"),
                        ("Bones in human body?", "206"),
                        ("Players in Free Fire match?", "50"),
                        ("Largest planet?", "Jupiter"),
                    ])
                    P = await SEndMsG(XX, f"[B][C][FF4500]QUIZ\n\n[00FFFF]Q: {q}\n\n[00FF00]A: {a}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /truth
                elif inPuTMsG.strip() == '/truth':
                    t = random.choice([
                        "Who do you love most?",
                        "What is your biggest secret?",
                        "When did you cry last time?",
                        "Who is your crush?",
                        "When did you lie last time?",
                        "What is your biggest fear?",
                        "What is your most embarrassing moment?",
                        "Have you ever stolen?",
                        "Any hidden apps on your phone?",
                        "Who do you hate most?",
                    ])
                    P = await SEndMsG(XX, f"[B][C][00FFFF]TRUTH\n\n{t}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /dare
                elif inPuTMsG.strip() == '/dare':
                    d = random.choice([
                        "Close eyes for 5 minutes!",
                        "Laugh for next 10 minutes!",
                        "Make chicken sound!",
                        "Sing a song!",
                        "Dance for 30 seconds!",
                        "Make monkey sound!",
                        "Message your crush!",
                        "Be a joker for 5 minutes!",
                        "Show your last chat!",
                        "Eat a raw lemon!",
                    ])
                    P = await SEndMsG(XX, f"[B][C][FF4500]DARE\n\n{d}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /wyr
                elif inPuTMsG.strip() == '/wyr':
                    a, b = random.choice([
                        ("Invisibility", "Flight"),
                        ("Always pizza", "Always biryani"),
                        ("Past", "Future"),
                        ("Superman", "Batman"),
                        ("No internet", "No phone"),
                        ("100 cats", "100 dogs"),
                        ("Forever child", "Forever old"),
                        ("All languages", "All machines"),
                        ("Rich but alone", "Poor with friends"),
                        ("Moon house", "Underwater house"),
                    ])
                    P = await SEndMsG(XX, f"[B][C][DC143C]WOULD YOU RATHER?\n\n[00FF7F]A) {a}\n\n[DC143C]--- OR ---\n\n[00FFFF]B) {b}\n\n[FF69B4]Your answer: A or B?", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /roll
                elif inPuTMsG.strip() == '/roll':
                    d1 = random.randint(1, 6)
                    d2 = random.randint(1, 6)
                    P = await SEndMsG(XX, f"[B][C][FF8C00]DICE ROLL\n\n[00FFFF]Dice 1: {d1}\n[FF69B4]Dice 2: {d2}\n\n[FFFF00]Total: {d1+d2}/12", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /zodiac
                elif inPuTMsG.strip() == '/zodiac' or inPuTMsG.strip() == '/rashi':
                    s, d = random.choice(list({
                        "Aries": ("Red", "9", "Tuesday"),
                        "Taurus": ("Green", "6", "Friday"),
                        "Gemini": ("Yellow", "5", "Wednesday"),
                        "Cancer": ("White", "2", "Monday"),
                        "Leo": ("Gold", "1", "Sunday"),
                        "Virgo": ("Green", "5", "Wednesday"),
                        "Libra": ("Blue", "6", "Friday"),
                        "Scorpio": ("Red", "9", "Tuesday"),
                        "Sagittarius": ("Purple", "3", "Thursday"),
                        "Capricorn": ("Black", "8", "Saturday"),
                        "Aquarius": ("Blue", "4", "Saturday"),
                        "Pisces": ("Sea", "7", "Thursday"),
                    }).items())
                    h = random.choice(["Your day will be great!", "Good news in love today!", "Be careful with money.", "You will learn something new!", "Take care of your health."])
                    P = await SEndMsG(XX, f"[B][C][9370DB]HOROSCOPE\n\n[00FFFF]Sign: [FF69B4]{s}\n[FFFF00]Color: [FFFFFF]{d[0]}\n[00FF7F]Number: [FFFFFF]{d[1]}\n[FF4500]Day: [FFFFFF]{d[2]}\n\n[DA70D6]{h}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /weather
                elif inPuTMsG.strip() == '/weather' or inPuTMsG.strip() == '/abohawa':
                    city = random.choice(["Dhaka", "Chittagong", "Khulna", "Rajshahi", "Sylhet", "Barisal", "Rangpur", "Mymensingh", "Comilla", "Narayanganj", "Gazipur", "Bogra"])
                    temp = f"{random.randint(20, 40)}C"
                    w = random.choice(["Sunny", "Partly cloudy", "Cloudy", "Rain", "Light rain", "Heavy rain", "Cold wind", "Fog"])
                    hum = f"{random.randint(40, 95)}%"
                    wind = f"{random.randint(5, 40)} km/h"
                    P = await SEndMsG(XX, f"[B][C][1E90FF]WEATHER\n\n[FF66CC]City: [FFFFFF]{city}\n[FF69B4]Temp: [FFFFFF]{temp}\n[00FF7F]Weather: [FFFFFF]{w}\n[DA70D6]Humidity: [FFFFFF]{hum}\n[FF8C00]Wind: [FFFFFF]{wind}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /luck
                elif inPuTMsG.strip().startswith('/luck '):
                    name = inPuTMsG.strip()[6:].strip().title()
                    p = random.choice(["You will succeed soon!", "Money is coming to you!", "True love is near!", "You will be a champion!", "Your exam will go well!", "Your tough days are ending!", "Your dreams will come true!", "You will get a great gift!"])
                    P = await SEndMsG(XX, f"[B][C][FF69B4]FORTUNE\n\n[00FFFF]Name: [FFFFFF]{name}\n\n[FFFF00]{p}\n\n[FF69B4]Powered by AGS COMMUNITY", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /8ball
                elif inPuTMsG.strip().startswith('/8ball '):
                    q = inPuTMsG.strip()[7:].strip()
                    answers = ["Yes, definitely!", "No, absolutely not!", "Maybe...", "If luck favors!", "I don't think so!", "Of course!", "Patience, it will take time!"]
                    P = await SEndMsG(XX, f"[B][C][9370DB]MAGIC 8BALL\n\n[00FFFF]Q: {q}\n\n[FFFF00]{random.choice(answers)}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /coinflip
                elif inPuTMsG.strip() == '/coinflip':
                    P = await SEndMsG(XX, f"[B][C][FFD700]COIN FLIP\n\n[FFFF00]Result: {random.choice(['HEADS', 'TAILS'])}", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /rps
                elif inPuTMsG.strip() == '/rps':
                    bot = random.choice(["Rock", "Paper", "Scissors"])
                    P = await SEndMsG(XX, f"[B][C][FF4500]ROCK-PAPER-SCISSORS\n\n[00FFFF]Bot: {bot}\n[FFFF00]You pick one!", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /rate
                elif inPuTMsG.strip().startswith('/rate '):
                    name = inPuTMsG.strip()[6:].strip()
                    pct = random.randint(1, 100)
                    P = await SEndMsG(XX, f"[B][C][FF69B4]RATING\n\n[00FFFF]Name: {name}\n[FFFF00]Rate: {pct}/100", uid, chat_id, key, iv)
                    await SEndPacKeT(whisper_writer, online_writer, 'ChaT', P)

                # /ice
                elif inPuTMsG.strip().startswith('/ice '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 2:
                        tgt = parts[1] if parts[1].lower() not in ('me', 'self') else str(uid)
                        if freeze_task and not freeze_task.done():
                            freeze_running = False
                            freeze_task.cancel()
                            await asyncio.sleep(0.3)
                        freeze_running = True
                        freeze_task = asyncio.create_task(freeze_emote_spam(tgt, key, iv, region, XX, chat_id, uid))
                        await safe_send_message(XX, f"[B][C][00FFFF]Freeze started {tgt}", uid, chat_id, key, iv)

                # /room
                elif inPuTMsG.strip().startswith('/room '):
                    parts = inPuTMsG.strip().split()
                    if len(parts) >= 3:
                        tgt = parts[1]
                        rid = parts[2]
                        try:
                            for i in range(3000):
                                spam_p = await Room_Spam(tgt, rid, "AGS", key, iv)
                                await SEndPacKeT(whisper_writer, online_writer, 'OnLine', spam_p)
                                if (i + 1) % 50 == 0:
                                    print(f"Room spam progress: {i+1}/3000")
                                await asyncio.sleep(0.05)
                            await safe_send_message(XX, f"[B][C][00FF00]Room spam completed", uid, chat_id, key, iv)
                        except Exception as e:
                            print(f"Room spam error: {e}")

                else:
                    pass

            writer.close()
            await writer.wait_closed()
            whisper_writer = None
        except Exception as e:
            print(f"Chat error: {ip}:{port} - {e}")
            whisper_writer = None
        await asyncio.sleep(reconnect_delay)