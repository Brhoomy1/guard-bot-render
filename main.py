# ==============================================================================
#                        تطوير بِࢪهمِ اެݪ جَبِؤࢪ
#                        DEv :~  @C5_SC
# ==============================================================================
import os
import re
import io
import sys
import time
import json
import random
import sqlite3
import asyncio
import threading
from collections import defaultdict
from flask import Flask
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.types import ChatBannedRights, ChannelParticipantsAdmins
from telethon.tl.functions.channels import EditBannedRequest, EditAdminRequest, GetFullChannelRequest
from telethon.tl.functions.messages import ExportChatInviteRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.errors import FloodWaitError, UserAdminInvalidError, ChatAdminRequiredError

# ------------------------------------------------------------------------------
# المتغيرات الأساسية
# ------------------------------------------------------------------------------
API_ID = int(os.getenv("API_ID", "2040"))
API_HASH = os.getenv("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SESSION = os.getenv("SESSION", "")
DEV_USERNAME = os.getenv("DEV_USERNAME", "C5_SC").lstrip("@")
DEV_ID = int(os.getenv("DEV_ID", "0"))
PORT = int(os.getenv("PORT", "10000"))

SOURCE_NAME = "SHGHF"
BRAND_URL = "https://t.me/gM_9M"
BRAND_TITLE = "تطوير بِࢪهمِ اެݪ جَبِؤࢪ"
DEV_TAG = f"DEv :~  @{DEV_USERNAME}"
FOOTER_BTN_TEXT = "DEv :~  @C5_SC"

# ردود كلمة (بوت) العشوائية
BOT_REPLIES = [
    "سم طال عمرك",
    "تفضل عمري",
    "وياك ياروحي",
    "اسمعك حياتي",
    "احجي شعندك",
    "شتريد",
]

# ------------------------------------------------------------------------------
# خادم Flask خفيف
# ------------------------------------------------------------------------------
web_app = Flask("the_city")


@web_app.route("/")
def home():
    return f"{SOURCE_NAME} - {BRAND_TITLE}\n{DEV_TAG}"


def run_flask():
    web_app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)


# ------------------------------------------------------------------------------
# عميل Telethon
# ------------------------------------------------------------------------------
USE_USER_SESSION = os.getenv("USE_USER_SESSION", "0") == "1"
client = TelegramClient(
    StringSession(SESSION if (USE_USER_SESSION and SESSION) else ""),
    API_ID,
    API_HASH,
)

# ------------------------------------------------------------------------------
# قاعدة البيانات (SQLite)
# ------------------------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", "city_bot.db")
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.row_factory = sqlite3.Row
cur = db.cursor()


def init_db():
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS groups (
            chat_id INTEGER PRIMARY KEY,
            title TEXT,
            active INTEGER DEFAULT 1,
            welcome_enabled INTEGER DEFAULT 1,
            welcome2_enabled INTEGER DEFAULT 0,
            welcome TEXT DEFAULT 'أهلاً بك يا {name} في مجموعة {title} 🌹',
            rules TEXT DEFAULT 'يرجى الالتزام بقوانين المجموعة واحترام الجميع.',
            custom_link TEXT DEFAULT '',
            global_id_tpl TEXT DEFAULT '',
            max_warns INTEGER DEFAULT 3,
            auto_delete_enabled INTEGER DEFAULT 0,
            auto_delete_time INTEGER DEFAULT 0,
            auto_delete_count INTEGER DEFAULT 0,
            id_photo INTEGER DEFAULT 1,
            replies_enabled INTEGER DEFAULT 1,
            anti_raid INTEGER DEFAULT 0,
            anti_nuke INTEGER DEFAULT 1,
            night_mode INTEGER DEFAULT 0,
            verify_mode INTEGER DEFAULT 0,
            check_mode INTEGER DEFAULT 1,
            fun_mode INTEGER DEFAULT 1,
            bot_replies INTEGER DEFAULT 1,
            whisper_enabled INTEGER DEFAULT 1,
            tag_all_enabled INTEGER DEFAULT 1,
            ban_enabled INTEGER DEFAULT 1,
            kick_enabled INTEGER DEFAULT 1,
            mute_enabled INTEGER DEFAULT 1,
            flood_limit INTEGER DEFAULT 4,
            flood_window REAL DEFAULT 3.0,
            banned_group INTEGER DEFAULT 0,
            bot_ad TEXT DEFAULT 'بوت الحماية المتكامل - راسل المطور @C5_SC'
        );
        CREATE TABLE IF NOT EXISTS locks (
            chat_id INTEGER, lock_type TEXT, status INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, lock_type)
        );
        CREATE TABLE IF NOT EXISTS anti_media (
            chat_id INTEGER, media_type TEXT, allowed INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, media_type)
        );
        CREATE TABLE IF NOT EXISTS fun_settings (
            chat_id INTEGER, key TEXT, enabled INTEGER DEFAULT 1,
            PRIMARY KEY (chat_id, key)
        );
        CREATE TABLE IF NOT EXISTS game_settings (
            chat_id INTEGER, key TEXT, enabled INTEGER DEFAULT 1,
            PRIMARY KEY (chat_id, key)
        );
        CREATE TABLE IF NOT EXISTS ranks (
            chat_id INTEGER, user_id INTEGER, rank_level INTEGER,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS muted_users (
            chat_id INTEGER, user_id INTEGER,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS global_bans (
            user_id INTEGER PRIMARY KEY, reason TEXT DEFAULT 'عام'
        );
        CREATE TABLE IF NOT EXISTS warns (
            chat_id INTEGER, user_id INTEGER, count INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS replies (
            chat_id INTEGER, trigger TEXT, response TEXT,
            PRIMARY KEY (chat_id, trigger)
        );
        CREATE TABLE IF NOT EXISTS manager_replies (
            chat_id INTEGER, trigger TEXT, response TEXT,
            PRIMARY KEY (chat_id, trigger)
        );
        CREATE TABLE IF NOT EXISTS global_replies (
            trigger TEXT PRIMARY KEY, response TEXT
        );
        CREATE TABLE IF NOT EXISTS aliases (
            chat_id INTEGER, short_cmd TEXT, full_cmd TEXT,
            PRIMARY KEY (chat_id, short_cmd)
        );
        CREATE TABLE IF NOT EXISTS filters (
            chat_id INTEGER, word TEXT,
            PRIMARY KEY (chat_id, word)
        );
        CREATE TABLE IF NOT EXISTS user_stats (
            chat_id INTEGER, user_id INTEGER,
            messages INTEGER DEFAULT 0, points INTEGER DEFAULT 0,
            coins INTEGER DEFAULT 100, last_daily REAL DEFAULT 0,
            bio TEXT DEFAULT '',
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS fun_titles (
            chat_id INTEGER, user_id INTEGER, title TEXT,
            PRIMARY KEY (chat_id, user_id, title)
        );
        CREATE TABLE IF NOT EXISTS marriages (
            chat_id INTEGER, user1 INTEGER, user2 INTEGER,
            PRIMARY KEY (chat_id, user1)
        );
        CREATE TABLE IF NOT EXISTS notes (
            chat_id INTEGER, name TEXT, content TEXT,
            PRIMARY KEY (chat_id, name)
        );
        CREATE TABLE IF NOT EXISTS id_templates (
            chat_id INTEGER PRIMARY KEY,
            template_idx INTEGER DEFAULT 0,
            custom_template TEXT DEFAULT '',
            banner_url TEXT DEFAULT '',
            show_photo INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS user_edits (
            chat_id INTEGER, user_id INTEGER, edits INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS group_invites (
            chat_id INTEGER, user_id INTEGER, invited INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS contacts_book (
            chat_id INTEGER, user_id INTEGER, contact_info TEXT,
            PRIMARY KEY (chat_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS updates_log (
            name TEXT PRIMARY KEY,
            kind TEXT DEFAULT 'note',
            payload TEXT NOT NULL,
            active INTEGER DEFAULT 1,
            created_at REAL DEFAULT 0
        );
    """)
    db.commit()


init_db()

# ------------------------------------------------------------------------------
# الرتب والأقفال والاختصارات
# ------------------------------------------------------------------------------
RANK_NAMES = {
    0: "العضو",
    1: "المميز",
    2: "الادمن",
    3: "المدير",
    4: "المنشئ",
    5: "المنشئ الاساسي",
    6: "المالك",
    7: "المطور الثانوي",
    8: "المطور",
    9: "المطور الاساسي",
}

ALL_LOCKS = {
    "القناة": "channel", "قناة": "channel",
    "الصور": "photo", "صور": "photo",
    "الرابط": "links", "الروابط": "links", "روابط": "links",
    "الفشار": "badwords", "فشار": "badwords",
    "الدخول": "service", "الاشعارات": "service",
    "التكرار": "flood", "تكرار": "flood",
    "الشارحة": "spoiler", "شارحة": "spoiler",
    "الكلايش": "longmsg", "كلايش": "longmsg",
    "التعديل": "edit", "تعديل": "edit",
    "الفيديو": "video", "فيديو": "video",
    "الفارسية": "persian", "فارسية": "persian",
    "الانجليزية": "english", "انجليزية": "english",
    "المتحركات": "animation", "متحركات": "animation",
    "الملصقات": "sticker", "ملصقات": "sticker",
    "الستوري": "story", "ستوري": "story",
    "التشويش": "noise", "تشويش": "noise",
    "الملصق المميز": "custom_sticker",
    "التوجيه": "forward", "توجيه": "forward",
    "المعرفات": "usernames", "معرفات": "usernames",
    "التاج": "mention", "تاج": "mention",
    "البصمات": "voice", "الصوت": "audio",
    "الملفات": "document", "الجهات": "contact",
    "الموقع": "location", "البوتات": "bots",
    "الدردشة": "chat", "الشات": "chat",
    "الكل": "all", "كل": "all",
}

ANTI_MEDIA_ITEMS = [
    ("photo", "صور", "📷"),
    ("webpage", "معاينة الروابط", "🖼️"),
    ("forward", "التوجيه", "♻️"),
    ("contact", "جهات", "☎️"),
    ("links", "الروابط", "🔗"),
    ("document", "ملفات", "💾"),
    ("audio", "الملفات الصوتية", "🎵"),
    ("animation", "المتحركة", "🎞️"),
    ("video", "فيديو", "🎥"),
    ("videonote", "بصمة فيديو", "🔘"),
    ("buttons", "الازرار", "⌨️"),
    ("story", "القصص", "🌃"),
    ("sticker", "ملصق", "🏷️"),
    ("channel_post", "الإرسال من قناة", "📢"),
]

FUN_ITEMS = [
    ("trend", "ترند"), ("age", "حساب عمر"), ("call", "نداء"),
    ("friend", "الصديق"), ("dua", "دعاء"), ("quote", "اقتباس"),
    ("kiss", "بوسه/مصه"), ("roast", "هينة/رزلة"), ("beauty", "جمالي"),
    ("marry", "زواج/زوجني"),
]

GAME_ITEMS_P1 = [
    ("riddle", "حزورة"), ("puzzle", "لغز"), ("challenge", "تحدي"),
    ("dare", "اتحداك"), ("saraha", "صراحة"), ("flags", "اعلام"),
    ("words", "كلمات"), ("photos", "صور"), ("kat", "كت"),
    ("choice", "لو خيروك"),
]

GAME_ITEMS_P2 = [
    ("xo", "أكس او"), ("fast", "الاسراع"), ("million", "المليون"),
    ("diff", "مختلف"), ("roulette", "روليت"), ("split", "تفكيك"),
    ("capitals", "عواصم"), ("reverse", "العكس"), ("stones", "حجرة"),
    ("meanings", "معاني"),
]

# الاختصارات المدمجة كما في الصور + المطلوب
DEFAULT_ALIASES = {
    "ا": "ايدي",
    "امر": "اضف امر",
    "مد": "رفع مدير",
    "،،": "مسح المكتومين",
    "رس": "مسح رسائلي",
    "مس": "مسح سحكاتي",
    "ت م": "تفعيل المسح التلقائي بالوقت",
    "رر": "ردود المدير",
    "تكك": "تاك للكل",
    "ك": "كشف",
    "ر": "الرابط",
    "مط": "رفع مطور",
    "ت ع": "تفعيل مضاد العمدة",
    "تفع": "تفعيل الايدي بالصوره",
    "ت": "تثبيت",
    "ق ك": "قفل الكل",
    "تغ": "تغيير الايدي",
    "تعط": "تعطيل الايدي بالصوره",
    "م": "رفع مميز",
    "ال": "اعدادات المضاد",
    "فف": "فتح الاشعارات",
    "ام": "امسح",
    "الغ": "الغاء حظر",
    "قق": "قفل الاشعارات",
    "رد": "اضف رد",
    "من": "رفع منشئ",
    "اس": "رفع منشئ اساسي",
    "م ر": "مسح الرتب",
    "حذ": "حذف رد",
    "تك": "تنزيل الكل",
    "رف": "رفع القيود",
    "اد": "رفع ادمن",
    "ثانوي": "رفع مطور ثانوي",
    "ترند": "ترند",
    "حساب العمر": "حساب العمر",
    "هينة": "هينة",
    "رزلة": "هينة",
    "بوسه": "بوسه",
    "مصه": "بوسه",
    "زواج": "زواج",
    "زوجني": "زواج",
    "نداء": "نداء",
    "اضف تاك": "اضف تاك",
    "الردود": "ردود المدير",
    "همسة": "همسة",
    "همسه": "همسة",
    "يوت زيج": "يوتيوب",
    "يوتيوب زيج": "يوتيوب",
}

ID_TEMPLATES = [
    (
        "- : ايديك : ( #id )\n"
        "- : معرفك : ( @#username )\n"
        "- : رتبتك : ( #rank )\n"
        "- : رسائلك : ( #msgs )\n"
        "- : نقاطك : ( #stast )\n"
        "- : سحكاتك : ( #edit )\n"
        "- : صورك : ( #photos )"
    ),
    (
        "تغيير الايدي\n"
        "↳ • USE @ #username - 🇮🇶.\n"
        "↳ • MSG ⇕ #msgs - 🇮🇶.\n"
        "↳ • STA @ #stast - 🇮🇶.\n"
        "↳ • iD ⇕ #id - 🇮🇶."
    ),
    (
        "تغيير الايدي\n"
        "≈ use √ #username '\n"
        "≈ msg √ #msgs '\n"
        "≈ sta √ #stast '\n"
        "≈ id √ #id '\n"
        "≈ edit √ #edit '"
    ),
]

KAT_TWEET = [
    "شنو أكثر شي يخليك ترتاح نفسياً؟",
    "لو رجع بيك الزمن 5 سنين، شنو أول شي تغيره؟",
    "آخر مرة ضحكت بيها من گلبك شوكت؟",
    "أكبر غلطة سويتها بحياتك وتعلمت منها؟",
]
SARAHA_LIST = [
    "بصراحة، تغار من أحد بالكروب؟",
    "بصراحة، كم مرة حبيت حب حقيقي؟",
    "بصراحة، لو خيروك بين الفلوس والحب شتختار؟",
]
LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
]
RIDDLES = [
    ("شيء يمشي بلا رجلين ويبكي بلا عينين، شنو هو؟", "الغيم"),
    ("مدينة عراقية يُلقبها أهلها بالفيحاء، شنو هي؟", "البصرة"),
    ("نهر يلتقي بدجلة في القرنة، شنو اسمه؟", "الفرات"),
]
FLAGS_QUIZ = [("🇮🇶", "العراق"), ("🇪🇬", "مصر"), ("🇸🇦", "السعودية"), ("🇯🇴", "الأردن")]
FAST_WORDS = ["بغداد", "العراق", "برمجة", "تيليكرام", "دجلة", "الفرات", "بصرة"]
DUA_LIST = ["اللهم ارزقنا راحة البال وسعة الرزق.", "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة."]
QUOTE_LIST = ["كن لنفسك سنداً، فالعالم لا يقف على أحد.", "الهدوء لغة الأقوياء."]

active_fast_game = {}
active_riddle_game = {}
active_flag_game = {}
active_whispers = {}
pending_id_wizard = {}
awaiting_custom_id = set()
flood_tracker = defaultdict(list)
nuke_tracker = defaultdict(list)
pending_afk = {}
muted_chat_global = False
DYNAMIC_HOOKS = {}

# ------------------------------------------------------------------------------
# دوال مساعدة
# ------------------------------------------------------------------------------
def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def mention_user(user) -> str:
    name = (getattr(user, "first_name", None) or "مستخدم").replace("[", "").replace("]", "")
    return f"[{name}](tg://user?id={user.id})"


def is_dev(user) -> bool:
    if not user:
        return False
    if DEV_ID and user.id == DEV_ID:
        return True
    uname = getattr(user, "username", None)
    return bool(uname and uname.lower() == DEV_USERNAME.lower())


def get_user_rank(chat_id: int, user) -> int:
    if not user:
        return 0
    if is_dev(user):
        return 9
    row = cur.execute("SELECT rank_level FROM ranks WHERE chat_id=? AND user_id=?", (chat_id, user.id)).fetchone()
    return row["rank_level"] if row else 0


def set_user_rank(chat_id: int, user_id: int, level: int):
    if level <= 0:
        cur.execute("DELETE FROM ranks WHERE chat_id=? AND user_id=?", (chat_id, user_id))
    else:
        cur.execute("REPLACE INTO ranks (chat_id, user_id, rank_level) VALUES (?,?,?)", (chat_id, user_id, level))
    db.commit()


def ensure_group(chat_id: int, title: str = ""):
    cur.execute("INSERT OR IGNORE INTO groups (chat_id, title, active) VALUES (?,?,1)", (chat_id, title))
    if title:
        cur.execute("UPDATE groups SET title=? WHERE chat_id=?", (title, chat_id))
    db.commit()


def get_group_cfg(chat_id: int) -> dict:
    ensure_group(chat_id)
    row = cur.execute("SELECT * FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
    return dict(row)


def add_stats(chat_id: int, user_id: int, msgs: int = 0, pts: int = 0, coins: int = 0):
    cur.execute("""
        INSERT INTO user_stats (chat_id, user_id, messages, points, coins, last_daily, bio)
        VALUES (?,?,?,?,?,0,'')
        ON CONFLICT(chat_id, user_id) DO UPDATE SET
            messages = messages + ?,
            points = points + ?,
            coins = coins + ?
    """, (chat_id, user_id, msgs, pts, coins, msgs, pts, coins))
    db.commit()


def get_id_template(chat_id: int):
    cur.execute("INSERT OR IGNORE INTO id_templates (chat_id) VALUES (?)", (chat_id,))
    db.commit()
    return cur.execute("SELECT * FROM id_templates WHERE chat_id=?", (chat_id,)).fetchone()


def render_id_card(chat_id: int, target_user, rank_name: str, msgs: int, pts: int, coins: int, edits: int, invited: int, photos_cnt: int, bio: str = "") -> str:
    cfg = get_group_cfg(chat_id)
    tpl_row = get_id_template(chat_id)
    custom = (tpl_row["custom_template"] or "").strip()
    global_tpl = (cfg.get("global_id_tpl") or "").strip()
    if custom:
        tpl = custom
    elif global_tpl:
        tpl = global_tpl
    else:
        tpl = ID_TEMPLATES[tpl_row["template_idx"] % len(ID_TEMPLATES)]

    uname = getattr(target_user, "username", None) or "لا يوجد"
    replacements = {
        "#id": str(target_user.id),
        "#username": uname,
        "#rank": rank_name,
        "#msgs": str(msgs),
        "#stast": str(pts),
        "#coins": str(coins),
        "#edit": str(edits),
        "#photos": str(photos_cnt),
        "#auto": "مفعل" if (cfg["active"] == 1 and cfg["banned_group"] == 0) else "معطل",
        "#game": "تسريع/حزورة",
        "#AddMem": str(invited),
        "#Description": BRAND_TITLE,
        "#Bio": bio or "لا يوجد",
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def id_wizard_buttons(session_key: str):
    return [
        [Button.inline("( تأكيد )", f"idwiz:ok:{session_key}".encode()), Button.inline("( التالي )", f"idwiz:next:{session_key}".encode())],
        [Button.inline("( الغاء )", f"idwiz:cancel:{session_key}".encode())],
    ]


def get_lock(chat_id: int, lock_key: str) -> bool:
    row = cur.execute("SELECT status FROM locks WHERE chat_id=? AND lock_type=?", (chat_id, lock_key)).fetchone()
    return bool(row and row["status"] == 1)


def set_lock(chat_id: int, lock_key: str, status: int):
    if lock_key == "all":
        for k in set(ALL_LOCKS.values()):
            if k != "all":
                cur.execute("REPLACE INTO locks (chat_id, lock_type, status) VALUES (?,?,?)", (chat_id, k, status))
    else:
        cur.execute("REPLACE INTO locks (chat_id, lock_type, status) VALUES (?,?,?)", (chat_id, lock_key, status))
    db.commit()


def is_anti_media_allowed(chat_id: int, media_key: str) -> bool:
    row = cur.execute("SELECT allowed FROM anti_media WHERE chat_id=? AND media_type=?", (chat_id, media_key)).fetchone()
    return bool(row and row["allowed"] == 1)


def toggle_anti_media(chat_id: int, media_key: str):
    new_val = 0 if is_anti_media_allowed(chat_id, media_key) else 1
    cur.execute("REPLACE INTO anti_media (chat_id, media_type, allowed) VALUES (?,?,?)", (chat_id, media_key, new_val))
    db.commit()


def is_fun_enabled(chat_id: int, key: str) -> bool:
    row = cur.execute("SELECT enabled FROM fun_settings WHERE chat_id=? AND key=?", (chat_id, key)).fetchone()
    return True if row is None else bool(row["enabled"] == 1)


def toggle_fun(chat_id: int, key: str):
    new_val = 0 if is_fun_enabled(chat_id, key) else 1
    cur.execute("REPLACE INTO fun_settings (chat_id, key, enabled) VALUES (?,?,?)", (chat_id, key, new_val))
    db.commit()


def is_game_enabled(chat_id: int, key: str) -> bool:
    row = cur.execute("SELECT enabled FROM game_settings WHERE chat_id=? AND key=?", (chat_id, key)).fetchone()
    return True if row is None else bool(row["enabled"] == 1)


def toggle_game(chat_id: int, key: str):
    new_val = 0 if is_game_enabled(chat_id, key) else 1
    cur.execute("REPLACE INTO game_settings (chat_id, key, enabled) VALUES (?,?,?)", (chat_id, key, new_val))
    db.commit()


def resolve_alias(chat_id: int, text: str) -> str:
    clean = normalize_text(text)
    if not clean:
        return ""
    exact = cur.execute("SELECT full_cmd FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, clean)).fetchone()
    if exact:
        return exact["full_cmd"]
    if clean in DEFAULT_ALIASES:
        return DEFAULT_ALIASES[clean]
    parts = clean.split(maxsplit=1)
    first, rest = parts[0], (parts[1] if len(parts) > 1 else "")
    row = cur.execute("SELECT full_cmd FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, first)).fetchone()
    if row:
        return f"{row['full_cmd']} {rest}".strip()
    if first in DEFAULT_ALIASES:
        return f"{DEFAULT_ALIASES[first]} {rest}".strip()
    return clean


def apply_saved_updates():
    rows = cur.execute("SELECT name, kind, payload FROM updates_log WHERE active=1").fetchall()
    for r in rows:
        if r["kind"] == "alias" and "=" in r["payload"]:
            k, v = [x.strip() for x in r["payload"].split("=", 1)]
            DEFAULT_ALIASES[k] = v
        elif r["kind"] == "reply" and "|" in r["payload"]:
            k, v = [x.strip() for x in r["payload"].split("|", 1)]
            cur.execute("REPLACE INTO global_replies (trigger, response) VALUES (?,?)", (k, v))
        elif r["kind"] == "code":
            try:
                ns = {"client": client, "cur": cur, "db": db, "DEFAULT_ALIASES": DEFAULT_ALIASES}
                exec(r["payload"], ns)
                DYNAMIC_HOOKS[r["name"]] = ns
            except Exception:
                pass
    db.commit()


apply_saved_updates()


async def get_target_user(event, arg: str = ""):
    reply = await event.get_reply_message()
    if reply and reply.sender_id:
        try:
            return await client.get_entity(reply.sender_id)
        except Exception:
            return None
    if arg:
        target = arg.strip().split()[0]
        try:
            return await client.get_entity(int(target) if target.isdigit() else target)
        except Exception:
            return None
    return None


async def is_tg_admin(chat_id: int, user_id: int) -> bool:
    try:
        async for p in client.iter_participants(chat_id, filter=ChannelParticipantsAdmins):
            if p.id == user_id:
                return True
    except Exception:
        pass
    return False


# ------------------------------------------------------------------------------
# قوائم وأزرار SHGHF
# ------------------------------------------------------------------------------
def main_menu_text() -> str:
    return (
        "الاوامر\n"
        "مرحباً بك في قائمة الأوامر\n"
        "تم ترتيب الأوامر بالشكل التالي:\n\n"
        "• قفل/فتح 🔒\n"
        "لعرض أوامر حماية المجموعة، مثل قفل الصور، الروابط، الفيديو، الدخول، وغيرها من وسائل التحكم الأمنية.\n\n"
        "• تفعيل / تعطيل 🌀\n"
        "لعرض أوامر تفعيل أو تعطيل ميزات البوت، مثل الترحيب، الايدي، الردود، الكتم، الحظر، وغيرها.\n\n"
        "• إعدادات المجموعة 🔨\n"
        "لعرض أوامر إدارة المجموعة، مثل تغيير الايدي، تعيين رابط، حذف الرتب، رفع المالك، وتنظيف الميديا والتعديلات.\n\n"
        "• إعدادات البوت ⚙️\n"
        "لعرض أوامر إعداد وتخصيص البوت، مثل البوتات، اعلان البوت، قائمة المنع، شراء أو بيع رتبة، نجم اليوم، وغيرها.\n\n"
        "• إعدادات أخرى 🛠️\n"
        "لعرض أوامر إضافية مفيدة، مثل رابط الحذف، رتبتي، اسمي، جهاتي، ردود المدير، الصلاحيات، وحذف الرتب المتقدمة."
    )


def main_menu_buttons():
    return [
        [Button.inline("قفل/فتح", b"menu:locks"), Button.inline("اعدادات المجموعة", b"menu:group")],
        [Button.inline("تفعيل/تعطيل", b"menu:toggle"), Button.inline("اعدادات البوت", b"menu:bot")],
        [Button.inline("اعدادات اخرى", b"menu:other")],
        [Button.url(FOOTER_BTN_TEXT, f"https://t.me/{DEV_USERNAME}")],
    ]


def locks_menu_text() -> str:
    return (
        "الاوامر\n"
        "اوامر حماية العمدة الجديدة\n"
        "استخدم قفل وفتح التالي:\n"
        "ـ ـ ـ ـ ـ ـ\n\n"
        "↱ القناة\n↱ الصور\n↱ الرابط\n↱ الفشار\n↱ الدخول\n↱ التكرار\n"
        "↱ الشارحة\n↱ الكلايش\n↱ التعديل\n↱ الفيديو\n↱ الفارسية\n"
        "↱ الانجليزية\n↱ المتحركات\n↱ الملصقات\n↱ الاشعارات\n"
        "↱ الستوري\n↱ التشويش\n↱ الملصق المميز"
    )


def locks_menu_buttons():
    return [
        [Button.inline("• قفل/فتح •", b"menu:locks"), Button.inline("اعدادات المجموعة", b"menu:group")],
        [Button.inline("تفعيل/تعطيل", b"menu:toggle"), Button.inline("اعدادات البوت", b"menu:bot")],
        [Button.inline("اعدادات اخرى", b"menu:other")],
        [Button.url(SOURCE_NAME, BRAND_URL)],
    ]


def group_menu_text() -> str:
    return (
        "الاوامر\n"
        "أوامر إعدادات المجموعة\n"
        "يمكنك إدارة المجموعة من خلال:\n"
        "ـ ـ ـ ـ ـ ـ\n\n"
        "↱ اعدادات الميوزك\n↱ اعدادات المضاد\n↱ اعدادات التسلية\n↱ إعدادات الالعاب\n"
        "↱ انشاء رابط\n↱ تغيير الايدي\n↱ تعيين الايدي العام\n↱ تعين الايدي\n"
        "↱ تعين الرابط\n↱ وضع ترحيب\n↱ الترحيب\n↱ حذف المالك البديل\n"
        "↱ حذف توحيد\n↱ رفع المالك\n↱ اضف رابط\n↱ اضف توحيد\n"
        "↱ اوامر التنظيف\n↱ مسح الايدي\n↱ مسح الايدي العام\n↱ مسح الترحيب\n"
        "↱ مسح الرابط\n↱ مسح الرتب\n↱ تنظيف التعديل\n↱ تنظيف الميديا\n"
        "↱ وضع وقت المسح + رقم\n↱ وضع عدد المسح + رقم"
    )


def bot_menu_text() -> str:
    return (
        "الاوامر\n"
        "أوامر إعدادات البوت\n"
        "اضبط إعدادات البوت بالمجموعة باستخدام:\n"
        "ـ ـ ـ ـ ـ ـ\n\n"
        "↱ اعلان البوت\n↱ اشراف\n↱ البوتات\n↱ بيع رتبه\n↱ شراء رتبه\n"
        "↱ تغيير الايدي\n↱ تفاعل اليوم\n↱ تنظيف + رقم\n↱ قائمة المنع\n"
        "↱ مسح البوتات\n↱ مسح قائمه المنع\n↱ سحب رتبه\n↱ سالب + رقم\n"
        "↱ الغاء تثبيت\n↱ الغاء تثبيت الكل\n↱ فحص البوت\n↱ نجم اليوم\n"
        "↱ النجم\n↱ المجموعه"
    )


def toggle_menu_text() -> str:
    return (
        "الاوامر\n"
        "أوامر التفعيل والتعطيل\n"
        "استخدم تعطيل وتفعيل مع التالي:\n"
        "ـ ـ ـ ـ ـ ـ\n\n"
        "↱ اطردني\n↱ اضف تاك\n↱ اضف رسائل\n↱ الايدي\n↱ الايدي العام\n"
        "↱ الايدي بالصوره\n↱ الترحيب\n↱ الترحيب الثانوي\n↱ التحقق\n"
        "↱ التحشيش\n↱ التنظيف\n↱ الردود\n↱ الرفع\n↱ الرابط\n↱ الهمسة\n"
        "↱ الوضع الليلي\n↱ اليوتيوب\n↱ الكتم\n↱ المضاد\n↱ المسح التلقائي\n"
        "↱ المسح التلقائي بالوقت\n↱ الحظر\n↱ الحظر المحدد\n↱ الطرد\n"
        "↱ تاك عام\n↱ تاك للكل\n↱ منو ضافني\n↱ مسح الرتب\n↱ ردود البوت"
    )


def other_menu_text() -> str:
    return (
        "الاوامر\n"
        "اعدادات الاوامر الاخرى\n"
        "نفذ الاوامر التالية للحفاظ على مجموعتك.\n"
        "ـ ـ ـ ـ ـ ـ\n\n"
        "↱ الرابط\n↱ اسمي/ايدي\n↱ الاوامر المضافه\n↱ البايو/نبذتي\n"
        "↱ انذار بالرد\n↱ اضف امر\n↱ اضف رد\n↱ جهاتي\n↱ حذف امر\n"
        "↱ حذف رد\n↱ رتبتي\n↱ رسائلي\n↱ رابط الحذف\n↱ سحكاتي\n"
        "↱ صيح المطور\n↱ ترتيب الاوامر\n↱ تفاعلي\n↱ معلوماتي\n↱ المالك\n"
        "↱ مسح الاوامر المضافه\n↱ مسح بالرد\n↱ مسح جهاتي\n↱ مسح رسائلي\n"
        "↱ مسح ردود المدير\n↱ مسح سحكاتي\n↱ ردود المدير\n↱ مسح المميزين\n"
        "↱ مسح الادمنيه\n↱ مسح المدراء\n↱ مسح المنشئين الاساسيين\n"
        "↱ مسح المنشئين\n↱ مسح المطورين\n↱ مسح الثانوين\n↱ مسح المهيبين\n"
        "↱ مسح الملكات\n↱ مسح الرتب"
    )


def fun_settings_buttons(chat_id: int):
    rows = []
    for key, label in FUN_ITEMS:
        mark = "✓" if is_fun_enabled(chat_id, key) else "✕"
        rows.append([Button.inline(mark, f"fun_t:{key}".encode()), Button.inline(f"• {label} :", f"fun_n:{key}".encode())])
    rows.append([Button.url(SOURCE_NAME, BRAND_URL)])
    return rows


def game_settings_buttons(chat_id: int, page: int = 1):
    items = GAME_ITEMS_P1 if page == 1 else GAME_ITEMS_P2
    rows = []
    for key, label in items:
        mark = "✓" if is_game_enabled(chat_id, key) else "✕"
        rows.append([Button.inline(f"• {label} : {mark}", f"game_t:{key}:{page}".encode())])
    if page == 1:
        rows.append([Button.inline("التالي >", b"game_p:2")])
    else:
        rows.append([Button.inline("السابق <", b"game_p:1")])
    rows.append([Button.url(SOURCE_NAME, BRAND_URL)])
    return rows


def anti_media_buttons(chat_id: int, page: int = 1):
    items = ANTI_MEDIA_ITEMS[:7] if page == 1 else ANTI_MEDIA_ITEMS[7:]
    rows = []
    for key, label, icon in items:
        allowed = is_anti_media_allowed(chat_id, key)
        status_txt = "مسموح √" if allowed else "ممنوع ×"
        rows.append([
            Button.inline(status_txt, f"anti_t:{key}:{page}".encode()),
            Button.inline(f"{icon} {label}", f"anti_n:{key}".encode()),
        ])
    if page == 1:
        rows.append([Button.inline("› عرض المزيد :", b"anti_p:2")])
    else:
        rows.append([Button.inline("› القائمة السابقة :", b"anti_p:1")])
    rows.append([Button.url(SOURCE_NAME, BRAND_URL)])
    return rows


# ------------------------------------------------------------------------------
# الخاص: قائمة التحديثات للمطور الأساسي @C5_SC
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def private_handler(event):
    txt = (event.raw_text or "").strip()
    clean = normalize_text(txt)
    sender = await event.get_sender()

    if clean in ("/start", "start"):
        await event.reply(
            f"**{SOURCE_NAME}** — {BRAND_TITLE}\n{DEV_TAG}\n\nأضفني إلى مجموعتك وارفعني أدمن ثم أرسل: `تفعيل`",
            buttons=main_menu_buttons(),
        )
        return

    if not sender or not is_dev(sender):
        return

    if clean in ("التحديثات", "تحديثات", "قائمة التحديثات"):
        rows = cur.execute("SELECT name, kind, active FROM updates_log ORDER BY created_at DESC").fetchall()
        if not rows:
            await event.reply(
                "📋 **قائمة التحديثات فارغة حالياً.**\n"
                "• `اضف تحديث الاسم | alias | م2=رفع مميز`\n"
                "• `اضف تحديث الاسم | reply | سلام=وعليكم السلام`\n"
                "• `اضف تحديث الاسم | code | <كود بايثون>`\n"
                "• `تطبيق تحديث الاسم` | `حذف تحديث الاسم` | `تصدير التحديثات`"
            )
            return
        await event.reply("📋 **قائمة التحديثات:**\n" + "\n".join(f"• `{r['name']}` ({r['kind']}) — {'مفعل' if r['active'] else 'معطل'}" for r in rows))
        return

    if clean.startswith("اضف تحديث "):
        body = txt[len("اضف تحديث "):].strip()
        parts = [p.strip() for p in body.split("|", 2)]
        if len(parts) < 3:
            await event.reply("❌ الصيغة: `اضف تحديث الاسم | alias/reply/code | المحتوى`")
            return
        name, kind, payload = parts[0], parts[1].lower(), parts[2]
        if kind not in ("alias", "reply", "code"):
            kind = "note"
        cur.execute("REPLACE INTO updates_log (name, kind, payload, active, created_at) VALUES (?,?,?,1,?)", (name, kind, payload, time.time()))
        db.commit()
        apply_saved_updates()
        await event.reply(f"✅ تم حفظ وتطبيق التحديث `{name}` ({kind})")
        return

    if clean.startswith("تطبيق تحديث "):
        name = clean[len("تطبيق تحديث "):].strip()
        row = cur.execute("SELECT name, kind, payload FROM updates_log WHERE name=?", (name,)).fetchone()
        if not row and event.file and event.file.name and event.file.name.endswith((".py", ".txt")):
            data = await event.download_media(bytes)
            cur.execute("REPLACE INTO updates_log (name, kind, payload, active, created_at) VALUES (?,?,?,1,?)", (name, "code", data.decode("utf-8", errors="ignore"), time.time()))
            db.commit()
            apply_saved_updates()
            await event.reply(f"✅ تم حفظ وتطبيق تحديث الملف `{name}`")
            return
        if not row:
            await event.reply("❌ لم يتم العثور على تحديث بهذا الاسم.")
            return
        cur.execute("UPDATE updates_log SET active=1 WHERE name=?", (name,))
        db.commit()
        apply_saved_updates()
        await event.reply(f"✅ تم تفعيل وتطبيق التحديث `{name}`")
        return

    if clean.startswith("حذف تحديث "):
        cur.execute("DELETE FROM updates_log WHERE name=?", (clean[len("حذف تحديث "):].strip(),))
        db.commit()
        await event.reply("🗑️ تم حذف التحديث.")
        return

    if clean == "تصدير التحديثات":
        rows = [dict(r) for r in cur.execute("SELECT * FROM updates_log").fetchall()]
        buf = io.BytesIO(json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8"))
        buf.name = "updates_log.json"
        await event.reply("📦 سجل التحديثات:", file=buf)
        return

    if clean.startswith("اذاعة خاص "):
        body = txt[11:].strip()
        users = cur.execute("SELECT DISTINCT user_id FROM user_stats").fetchall()
        sent = 0
        for row in users:
            try:
                await client.send_message(row["user_id"], body)
                sent += 1
                await asyncio.sleep(0.25)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds)
            except Exception:
                pass
        await event.reply(f"تمت الإذاعة الخاصة إلى **{sent}** مستخدم 📩")


# ------------------------------------------------------------------------------
# أحداث المجموعات
# ------------------------------------------------------------------------------
@client.on(events.MessageEdited(incoming=True, func=lambda e: e.is_group))
async def edited_counter(event):
    sender = await event.get_sender()
    if sender:
        cur.execute("""
            INSERT INTO user_edits (chat_id, user_id, edits) VALUES (?,?,1)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET edits = edits + 1
        """, (event.chat_id, sender.id))
        db.commit()
        if get_lock(event.chat_id, "edit") and get_user_rank(event.chat_id, sender) < 1:
            try:
                await event.delete()
            except Exception:
                pass


@client.on(events.ChatAction)
async def chat_action_handler(event):
    if not event.is_group:
        return
    chat_id = event.chat_id
    cfg = get_group_cfg(chat_id)
    if cfg["active"] != 1 or cfg["banned_group"] == 1:
        return

    if event.user_joined or event.user_added:
        users = await event.get_users()
        adder = await event.get_added_by()
        if adder and event.user_added:
            cur.execute("""
                INSERT INTO group_invites (chat_id, user_id, invited) VALUES (?,?,?)
                ON CONFLICT(chat_id, user_id) DO UPDATE SET invited = invited + ?
            """, (chat_id, adder.id, len(users), len(users)))
            db.commit()
        adder_rank = get_user_rank(chat_id, adder)
        chat = await event.get_chat()

        if cfg["anti_raid"] == 1 and len(users) >= 3:
            for u in users:
                try:
                    await client(EditBannedRequest(chat_id, u.id, ChatBannedRights(until_date=None, view_messages=True)))
                except Exception:
                    pass
            await event.reply("🚨 تم تفعيل وضع الطوارئ وطرد دخول جماعي مشبوه!")
            return

        for u in users:
            gban = cur.execute("SELECT reason FROM global_bans WHERE user_id=?", (u.id,)).fetchone()
            if gban:
                try:
                    await client(EditBannedRequest(chat_id, u.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await event.reply(f"⛔ تم طرد {mention_user(u)} (محظور عام - السبب: {gban['reason']})")
                except Exception:
                    pass
                continue
            if getattr(u, "bot", False) and get_lock(chat_id, "bots") and adder_rank < 3:
                try:
                    await client(EditBannedRequest(chat_id, u.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await event.reply(f"تم طرد البوت {mention_user(u)} 🔒")
                except Exception:
                    pass
                continue
            if cfg["welcome_enabled"] == 1 and not get_lock(chat_id, "service"):
                w_text = cfg["welcome"] or "أهلاً بك {name} في {title}"
                await event.reply(w_text.format(name=mention_user(u), title=getattr(chat, "title", "")))

    if (event.user_kicked or event.user_left) and cfg["anti_nuke"] == 1:
        actor = await event.get_user()
        if actor and get_user_rank(chat_id, actor) < 6:
            now = time.time()
            key = (chat_id, actor.id)
            nuke_tracker[key] = [t for t in nuke_tracker[key] if now - t < 20.0]
            nuke_tracker[key].append(now)
            if len(nuke_tracker[key]) >= 3:
                try:
                    await client(EditAdminRequest(chat_id, actor.id, ChatBannedRights(until_date=None), rank=""))
                    await client.send_message(chat_id, f"🛡️ تم سحب صلاحيات {mention_user(actor)} لحماية المجموعة من التفليش!")
                except Exception:
                    pass


async def check_locks_and_delete(event, raw_text: str, user_id: int, cfg: dict) -> bool:
    chat_id, msg = event.chat_id, event.message
    for row in cur.execute("SELECT word FROM filters WHERE chat_id=?", (chat_id,)).fetchall():
        if row["word"] and row["word"] in raw_text:
            await msg.delete(); return True

    if msg.photo and not is_anti_media_allowed(chat_id, "photo"):
        if get_lock(chat_id, "photo"):
            await msg.delete(); return True
    if msg.fwd_from and get_lock(chat_id, "forward"):
        await msg.delete(); return True
    if msg.contact and get_lock(chat_id, "contact"):
        await msg.delete(); return True
    if msg.document and get_lock(chat_id, "document"):
        await msg.delete(); return True
    if msg.audio and get_lock(chat_id, "audio"):
        await msg.delete(); return True
    if msg.gif and get_lock(chat_id, "animation"):
        await msg.delete(); return True
    if msg.video and get_lock(chat_id, "video"):
        await msg.delete(); return True
    if msg.sticker and get_lock(chat_id, "sticker"):
        await msg.delete(); return True

    checks = [
        get_lock(chat_id, "chat"),
        get_lock(chat_id, "channel") and getattr(msg, "post", False),
        get_lock(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", raw_text, re.I),
        get_lock(chat_id, "usernames") and "@" in raw_text,
        get_lock(chat_id, "mention") and msg.mentioned,
        get_lock(chat_id, "longmsg") and len(raw_text) > 800,
        get_lock(chat_id, "persian") and re.search(r"[پچژگیک]", raw_text),
        get_lock(chat_id, "english") and re.search(r"[A-Za-z]{4,}", raw_text),
    ]
    if any(checks):
        await msg.delete(); return True

    if get_lock(chat_id, "flood"):
        now = time.time()
        key = (chat_id, user_id)
        flood_tracker[key] = [t for t in flood_tracker[key] if now - t < float(cfg["flood_window"] or 3.0)]
        flood_tracker[key].append(now)
        if len(flood_tracker[key]) >= int(cfg["flood_limit"] or 4):
            await msg.delete(); return True
    return False


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
async def group_engine(event):
    global muted_chat_global
    chat_id = event.chat_id
    sender = await event.get_sender()
    if not sender:
        return

    chat = await event.get_chat()
    ensure_group(chat_id, getattr(chat, "title", ""))
    add_stats(chat_id, sender.id, msgs=1)

    raw_text = normalize_text(event.raw_text)
    rank = get_user_rank(chat_id, sender)
    cmd_text = resolve_alias(chat_id, raw_text)
    cfg = get_group_cfg(chat_id)

    wait_key = (chat_id, sender.id)
    if wait_key in awaiting_custom_id and rank >= 2:
        awaiting_custom_id.discard(wait_key)
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET custom_template=? WHERE chat_id=?", (event.raw_text or "", chat_id))
        db.commit()
        await event.reply("✅ تم تعيين كليشة الايدي بنجاح.")
        return

    gban = cur.execute("SELECT reason FROM global_bans WHERE user_id=?", (sender.id,)).fetchone()
    if gban and not is_dev(sender):
        try:
            await client(EditBannedRequest(chat_id, sender.id, ChatBannedRights(until_date=None, view_messages=True)))
            await event.delete()
        except Exception:
            pass
        return

    if cmd_text == "تفعيل":
        if rank >= 2 or is_dev(sender) or await is_tg_admin(chat_id, sender.id):
            cur.execute("UPDATE groups SET active=1, banned_group=0 WHERE chat_id=?", (chat_id,))
            db.commit()
            if not is_dev(sender) and rank < 6:
                set_user_rank(chat_id, sender.id, 6)
            await event.reply(f"تم التفعيل ✅\n**{SOURCE_NAME}** — {BRAND_TITLE}\n{DEV_TAG}")
        return

    if cfg["banned_group"] == 1 and not is_dev(sender):
        return
    if cfg["active"] != 1:
        return

    if cmd_text == "تعطيل" and rank >= 4:
        cur.execute("UPDATE groups SET active=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم التعطيل ⛔"); return

    if (muted_chat_global or cur.execute("SELECT 1 FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()) and rank < 2:
        try: await event.delete()
        except Exception: pass
        return

    if sender.id in pending_afk:
        await event.reply(f"أهلاً بعودتك {mention_user(sender)} (كنت غائباً: {pending_afk.pop(sender.id)})")

    if rank < 1:
        try:
            if await check_locks_and_delete(event, raw_text, sender.id, cfg):
                return
        except Exception:
            pass

    if cmd_text == "ترند" and is_fun_enabled(chat_id, "trend"):
        trends = ["أكثر موضوع تداولاً اليوم: برمجة البوتات والذكاء الاصطناعي 🔥", "ترند العراق: أجواء شتوية جميلة وجمعات الشباب ❄️", "ترند تيليكرام: كليشات الأيدي المخصصة 🇮🇶"]
        await event.reply(f"📈 {random.choice(trends)}"); return
    if cmd_text == "حساب العمر" and is_fun_enabled(chat_id, "age"):
        await event.reply(f"🎂 عمرك التقديري: **{random.randint(15, 30)}** سنة"); return
    if cmd_text == "نداء" and is_fun_enabled(chat_id, "call"):
        target = await get_target_user(event, "") or sender
        await event.reply(f"📣 نداء إلى {mention_user(target)}!"); return
    if cmd_text == "هينة" and is_fun_enabled(chat_id, "roast"):
        target = await get_target_user(event, "") or sender
        roasts = ["روح اشرب مي وارجع 😂", "خفف علينا يا ملك الكيبورد 💀", "أنت تحتاج تحديث نسخة مو بس رد 😅"]
        await event.reply(f"🔥 {mention_user(target)} — {random.choice(roasts)}"); return
    if cmd_text == "بوسه" and is_fun_enabled(chat_id, "kiss"):
        target = await get_target_user(event, "") or sender
        await event.reply(f"💋 أحلى بوسة لـ {mention_user(target)}"); return
    if cmd_text == "زواج" and is_fun_enabled(chat_id, "marry"):
        target = await get_target_user(event, "")
        if target and target.id != sender.id:
            await event.reply(f"💍 تم عقد قران {mention_user(sender)} و {mention_user(target)} بالرفاه والبنين!"); return
        await event.reply(f"💍 رد على شخص حتى تخطبه يا {mention_user(sender)}!"); return
    if cmd_text == "اضف تاك" and rank >= 2:
        await event.reply("✅ تم تفعيل إضافة التاك في المجموعة."); return
    if cmd_text == "يوتيوب":
        await event.reply("🎬 خدمة اليوتيوب مفعلة — أرسل اسم المقطع أو الرابط للبحث."); return
    if cmd_text.startswith("همسة") and cfg.get("whisper_enabled", 1) == 1:
        target = await get_target_user(event, cmd_text[5:])
        parts = raw_text.split(" ", 2)
        msg_w = parts[2] if len(parts) > 2 else "همسة سرية"
        wid = f"{chat_id}_{sender.id}_{event.id}"
        to_id = target.id if target else 0
        active_whispers[wid] = (sender.id, to_id, msg_w)
        await event.reply(
            f"💌 همسة من {mention_user(sender)} إلى {mention_user(target) if target else 'العضو المحدد'}:",
            buttons=[[Button.inline("فتح الهمسة 🤫", f"whisper:{wid}".encode())]],
        ); return

    if raw_text == "بوت" and cfg.get("bot_replies", 1) == 1:
        await event.reply(f"{random.choice(BOT_REPLIES)} {mention_user(sender)}")
        return

    for game_map, pts, coins, label in [
        (active_fast_game, 10, 25, "⚡ كفو"),
        (active_riddle_game, 15, 40, "🧠 صحيح"),
        (active_flag_game, 15, 40, "🌍 ممتاز"),
    ]:
        if chat_id in game_map and raw_text == game_map[chat_id]:
            ans = game_map.pop(chat_id)
            add_stats(chat_id, sender.id, pts=pts, coins=coins)
            await event.reply(f"{label} {mention_user(sender)}! الجواب **{ans}** (+{pts} نقطة، +{coins} عملة)")
            return

    if cmd_text in ("الاوامر", "الأوامر", "مساعدة", "اوامر"):
        await event.reply(main_menu_text(), buttons=main_menu_buttons()); return
    if cmd_text == "ترتيب الاوامر":
        lines = [f"- {v} - {k}" for k, v in DEFAULT_ALIASES.items()]
        await event.reply("ترتيب الاوامر\n- تم ترتيب الاوامر بالشكل التالي .\n" + "\n".join(lines)); return
    if cmd_text == "اعدادات المضاد":
        await event.reply("اعدادات المضاد\n- يمكنك تعديل صلاحية المضاد من حذف او عدم حذف الوسائط من اللوحة في الاسفل :", buttons=anti_media_buttons(chat_id, 1)); return
    if cmd_text == "اعدادات التسلية":
        await event.reply("اعدادات التسلية\n• حسناً، انت في قائمة اعدادات التسلية 📱\n• يمكنك تفعيل/تعطيل الامر من خلال الضغط عليه", buttons=fun_settings_buttons(chat_id)); return
    if cmd_text in ("اعدادات الالعاب", "إعدادات الالعاب"):
        await event.reply("اعدادات الالعاب\n• حسناً، انت في قائمة اعدادات الالعاب 📱\n• يمكنك تفعيل/تعطيل اللعبة من خلال الضغط عليها", buttons=game_settings_buttons(chat_id, 1)); return
    if cmd_text == "اعلان البوت":
        await event.reply(f"📢 {cfg.get('bot_ad') or BRAND_TITLE}"); return
    if cmd_text == "فحص البوت":
        await event.reply(f"✅ البوت شغال تمام\n{DEV_TAG}"); return

    if cmd_text == "كت" and is_game_enabled(chat_id, "kat"):
        await event.reply(f"💬 {random.choice(KAT_TWEET)}"); return
    if cmd_text in ("صراحة", "صراحه") and is_game_enabled(chat_id, "saraha"):
        await event.reply(f"🔥 {random.choice(SARAHA_LIST)}"); return
    if cmd_text == "لو خيروك" and is_game_enabled(chat_id, "choice"):
        await event.reply(f"🤔 {random.choice(LO_KHAYAROK)}"); return
    if cmd_text in ("حزورة", "لغز") and is_game_enabled(chat_id, "riddle"):
        q, a = random.choice(RIDDLES); active_riddle_game[chat_id] = a
        await event.reply(f"🧩 **حزورة:** {q}"); return
    if cmd_text in ("اعلام", "أعلام") and is_game_enabled(chat_id, "flags"):
        flag, country = random.choice(FLAGS_QUIZ); active_flag_game[chat_id] = country
        await event.reply(f"🏴 هذا علم أي دولة؟ {flag}"); return
    if cmd_text in ("الاسراع", "تسريع") and is_game_enabled(chat_id, "fast"):
        word = random.choice(FAST_WORDS); active_fast_game[chat_id] = word
        await event.reply(f"⚡ أسرع واحد يكتب: `{word}`"); return
    if cmd_text == "دعاء" and is_fun_enabled(chat_id, "dua"):
        await event.reply(f"🤲 {random.choice(DUA_LIST)}"); return
    if cmd_text == "اقتباس" and is_fun_enabled(chat_id, "quote"):
        await event.reply(f"✨ {random.choice(QUOTE_LIST)}"); return
    if cmd_text == "جمالي" and is_fun_enabled(chat_id, "beauty"):
        await event.reply(f"✨ جمالك: **{random.randint(1, 100)}%**"); return

    if cmd_text in ("ايدي", "آيدي", "اسمي/ايدي", "معلوماتي") or cmd_text.startswith("ايدي "):
        target = await get_target_user(event, cmd_text[4:] if cmd_text.startswith("ايدي ") else "") or sender
        t_rank = get_user_rank(chat_id, target)
        row = cur.execute("SELECT messages, points, coins, bio FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        cnt, pts, coins, bio = (row["messages"], row["points"], row["coins"], row["bio"]) if row else (0, 0, 100, "")
        ed = cur.execute("SELECT edits FROM user_edits WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        inv = cur.execute("SELECT invited FROM group_invites WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        photos = []
        try:
            photos = await client.get_profile_photos(target.id, limit=10)
        except Exception:
            pass
        caption = render_id_card(
            chat_id, target, RANK_NAMES.get(t_rank, "العضو"),
            cnt, pts, coins, ed["edits"] if ed else 0, inv["invited"] if inv else 0, len(photos), bio,
        )
        tpl_row = get_id_template(chat_id)
        id_btn = [[Button.url("oLeVer*", f"https://t.me/{DEV_USERNAME}")]]
        if cfg["id_photo"] == 1 and tpl_row["show_photo"] == 1:
            try:
                if photos:
                    buf = io.BytesIO()
                    await client.download_media(photos[0], file=buf)
                    buf.name = "profile.jpg"
                    buf.seek(0)
                    await event.reply(caption, file=buf, force_document=False, buttons=id_btn)
                    return
                if tpl_row["banner_url"]:
                    await event.reply(caption, file=tpl_row["banner_url"], force_document=False, buttons=id_btn)
                    return
            except Exception:
                pass
        await event.reply(caption, buttons=id_btn); return

    if cmd_text in ("تعين الايدي", "تعيين الايدي") and rank >= 2:
        awaiting_custom_id.add((chat_id, sender.id))
        await event.reply(
            "تعين الايدي\n- ارسل الان النص\n- يمكنك اضافه :\n"
            "اسم المستخدم > #username -\n"
            "عدد رسائل المستخدم > #msgs -\n"
            "عدد صور المستخدم > #photos -\n"
            "ايدي المستخدم > #id -\n"
            "تفاعل المستخدم > #auto -\n"
            "موقع المستخدم > #stast -\n"
            "عدد السحكات > #edit -\n"
            "عدد الجهات > #AddMem -\n"
            "تعليق الصوره > #Description -"
        ); return

    if cmd_text == "تغيير الايدي" and rank >= 2:
        tpl_row = get_id_template(chat_id)
        skey = f"{chat_id}_{sender.id}_{event.id}"
        pending_id_wizard[skey] = {"chat_id": chat_id, "owner_id": sender.id, "idx": tpl_row["template_idx"]}
        preview = render_id_card(chat_id, sender, RANK_NAMES.get(rank, "العضو"), 5, 0, 100, 0, 0, 6)
        await event.reply(f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}", buttons=id_wizard_buttons(skey)); return

    if cmd_text == "تفعيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تفعيل صورة الأيدي ✅"); return
    if cmd_text == "تعطيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تعطيل صورة الأيدي ⛔"); return
    if cmd_text == "مسح الايدي" and rank >= 3:
        cur.execute("UPDATE id_templates SET custom_template='', template_idx=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح كليشة الايدي."); return
    if cmd_text == "تعيين الايدي العام" and is_dev(sender):
        reply = await event.get_reply_message()
        if reply and reply.raw_text:
            cur.execute("UPDATE groups SET global_id_tpl=?", (reply.raw_text,)); db.commit()
            await event.reply("✅ تم تعيين الايدي العام."); return
    if cmd_text == "مسح الايدي العام" and is_dev(sender):
        cur.execute("UPDATE groups SET global_id_tpl=''"); db.commit()
        await event.reply("🗑️ تم مسح الايدي العام."); return

    if cmd_text == "تفعيل الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome_enabled=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("✅ تم تفعيل الترحيب."); return
    if cmd_text == "تعطيل الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome_enabled=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("⛔ تم تعطيل الترحيب."); return
    if cmd_text.startswith("وضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[11:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ الترحيب."); return
    if cmd_text == "مسح الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome='أهلاً بك يا {name} في مجموعة {title} 🌹' WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الترحيب."); return
    if cmd_text in ("الرابط", "تعين الرابط") and rank >= 2:
        if cfg.get("custom_link"):
            await event.reply(f"🔗 {cfg['custom_link']}"); return
        try:
            invite = await client(ExportChatInviteRequest(chat_id))
            await event.reply(f"🔗 {invite.link}")
        except Exception:
            await event.reply("تحقق من صلاحيات البوت.")
        return
    if cmd_text.startswith("اضف رابط ") and rank >= 3:
        cur.execute("UPDATE groups SET custom_link=? WHERE chat_id=?", (cmd_text[10:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ الرابط."); return
    if cmd_text == "مسح الرابط" and rank >= 3:
        cur.execute("UPDATE groups SET custom_link='' WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الرابط."); return
    if cmd_text == "القوانين":
        await event.reply(f"📜 {cfg['rules']}"); return

    if cmd_text == "تفعيل المسح التلقائي بالوقت" and rank >= 3:
        cur.execute("UPDATE groups SET auto_delete_enabled=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("✅ تم تفعيل المسح التلقائي بالوقت."); return
    if cmd_text.startswith("وضع وقت المسح ") and rank >= 3:
        num = "".join(ch for ch in cmd_text[15:] if ch.isdigit())
        if num:
            cur.execute("UPDATE groups SET auto_delete_time=? WHERE chat_id=?", (int(num), chat_id)); db.commit()
            await event.reply(f"✅ تم تعيين وقت المسح: {num} ثانية."); return
    if cmd_text.startswith("وضع عدد المسح ") and rank >= 3:
        num = "".join(ch for ch in cmd_text[15:] if ch.isdigit())
        if num:
            cur.execute("UPDATE groups SET auto_delete_count=? WHERE chat_id=?", (int(num), chat_id)); db.commit()
            await event.reply(f"✅ تم تعيين عدد المسح: {num}."); return

    if cmd_text == "رتبتي":
        await event.reply(f"رتبتك: **{RANK_NAMES.get(rank, 'العضو')}**"); return
    if cmd_text == "رسائلي":
        row = cur.execute("SELECT messages FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        await event.reply(f"✉️ رسائلك: **{row['messages'] if row else 0}**"); return
    if cmd_text == "مسح رسائلي":
        cur.execute("UPDATE user_stats SET messages=0 WHERE chat_id=? AND user_id=?", (chat_id, sender.id)); db.commit()
        await event.reply("🗑️ تم مسح رسائلك."); return
    if cmd_text == "سحكاتي":
        row = cur.execute("SELECT edits FROM user_edits WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        await event.reply(f"✏️ سحكاتك: **{row['edits'] if row else 0}**"); return
    if cmd_text == "مسح سحكاتي":
        cur.execute("UPDATE user_edits SET edits=0 WHERE chat_id=? AND user_id=?", (chat_id, sender.id)); db.commit()
        await event.reply("🗑️ تم مسح سحكاتك."); return
    if cmd_text == "المطور":
        dev_name = BRAND_TITLE
        dev_bio = "مطور البوت — " + DEV_TAG
        dev_users = [f"@{DEV_USERNAME}"]
        try:
            dev_entity = await client.get_entity(DEV_ID if DEV_ID else DEV_USERNAME)
            first = (getattr(dev_entity, "first_name", "") or "").strip()
            last = (getattr(dev_entity, "last_name", "") or "").strip()
            full_name = f"{first} {last}".strip()
            if full_name:
                dev_name = full_name
            if getattr(dev_entity, "username", None):
                u_str = f"@{dev_entity.username}"
                if u_str not in dev_users:
                    dev_users.insert(0, u_str)
            full_user = await client(GetFullUserRequest(dev_entity))
            about = (getattr(getattr(full_user, "full_user", None), "about", None) or "").strip()
            if about:
                dev_bio = about
        except Exception:
            pass
        users_line = " , ".join(dev_users)
        dev_text = (
            f"- Name : ( {dev_name} )\n"
            f"- User : ( {users_line} )\n"
            f"- Bio : ( {dev_bio} )"
        )
        await event.reply(
            dev_text,
            buttons=[[Button.url(dev_name, f"https://t.me/{DEV_USERNAME}")]],
        )
        return

    if cmd_text == "صيح المطور":
        await event.reply(f"📣 نداء للمطور {DEV_TAG}"); return
    if cmd_text == "رابط الحذف":
        await event.reply("🗑️ رابط حذف الحساب: https://my.telegram.org/auth?to=delete"); return
    if cmd_text.startswith("كشف"):
        target = await get_target_user(event, cmd_text.replace("كشف", "", 1)) or sender
        await event.reply(f"• الاسم: {mention_user(target)}\n• الآيدي: `{target.id}`\n• الرتبة: {RANK_NAMES.get(get_user_rank(chat_id, target), 'العضو')}"); return
    if cmd_text in ("تاك للكل", "النداء", "تاك") and rank >= 2:
        mentions = []
        async for p in client.iter_participants(chat_id, limit=25):
            if not getattr(p, "bot", False) and not getattr(p, "deleted", False):
                mentions.append(mention_user(p))
        if mentions:
            await event.reply("📣 " + " ".join(mentions)); return

    if cmd_text == "قفل الكل" and rank >= 3:
        set_lock(chat_id, "all", 1); await event.reply("🔒 تم قفل الكل."); return
    if cmd_text == "فتح الكل" and rank >= 3:
        set_lock(chat_id, "all", 0); await event.reply("🔓 تم فتح الكل."); return
    if cmd_text.startswith("قفل ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 1); await event.reply(f"تم قفل {item} 🔒"); return
    if cmd_text.startswith("فتح ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 0); await event.reply(f"تم فتح {item} 🔓"); return

    for prefix, action in [
        ("الغاء حظر", "unban"), ("الغاء الحظر", "unban"),
        ("الغاء الكتم", "unmute"), ("الغاء التقييد", "unrestrict"),
        ("تقييد", "restrict"), ("حظر", "ban"), ("طرد", "kick"), ("كتم", "mute"),
    ]:
        if cmd_text.startswith(prefix) and rank >= 2:
            target = await get_target_user(event, cmd_text[len(prefix):])
            if not target:
                return
            if action in ("ban", "kick", "restrict") and get_user_rank(chat_id, target) >= rank:
                return
            try:
                if action == "ban":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await event.reply(f"تم حظر {mention_user(target)} 🚫")
                elif action == "unban":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
                    await event.reply(f"تم إلغاء حظر {mention_user(target)} ✅")
                elif action == "kick":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
                    await event.reply(f"تم طرد {mention_user(target)} 👋")
                elif action == "restrict":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, send_messages=True)))
                    await event.reply(f"تم تقييد {mention_user(target)} 🔒")
                elif action == "unrestrict":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
                    await event.reply(f"تم إلغاء تقييد {mention_user(target)} ✅")
                elif action == "mute":
                    cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id)); db.commit()
                    await event.reply(f"تم كتم {mention_user(target)} 🔇")
                elif action == "unmute":
                    cur.execute("DELETE FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, target.id)); db.commit()
                    await event.reply(f"تم إلغاء كتم {mention_user(target)} 🔊")
            except (UserAdminInvalidError, ChatAdminRequiredError):
                await event.reply("تحقق من صلاحيات البوت.")
            return

    if cmd_text == "مسح المكتومين" and rank >= 3:
        cur.execute("DELETE FROM muted_users WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح المكتومين."); return
    if cmd_text == "تثبيت" and rank >= 2:
        reply = await event.get_reply_message()
        if reply:
            await client.pin_message(chat_id, reply.id, notify=False); await event.reply("تم التثبيت 📌"); return
    if cmd_text in ("الغاء تثبيت", "الغاء التثبيت") and rank >= 2:
        await client.unpin_message(chat_id); await event.reply("تم إلغاء التثبيت ✅"); return
    if cmd_text == "الغاء تثبيت الكل" and rank >= 3:
        await client.unpin_message(chat_id); await event.reply("تم إلغاء تثبيت الكل ✅"); return
    if (cmd_text.startswith("امسح ") or cmd_text.startswith("مسح ")) and rank >= 2:
        num = "".join(ch for ch in cmd_text if ch.isdigit())
        if num:
            n = min(int(num), 100)
            msgs = await client.get_messages(chat_id, limit=n + 1)
            await client.delete_messages(chat_id, [m.id for m in msgs]); return

    rank_cmds = {
        "رفع مميز": (1, 2), "رفع ادمن": (2, 3), "رفع مدير": (3, 4),
        "رفع منشئ": (4, 5), "رفع منشئ اساسي": (5, 6), "رفع المالك": (6, 7),
        "رفع مطور ثانوي": (7, 9), "رفع مطور": (8, 9),
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl:
            target = await get_target_user(event, cmd_text[len(key):])
            if target:
                set_user_rank(chat_id, target.id, new_lvl)
                await event.reply(f"تم رفع {mention_user(target)} إلى **{RANK_NAMES.get(new_lvl, 'العضو')}** ✅"); return

    clear_rank_map = {
        "مسح المميزين": 1, "مسح الادمنيه": 2, "مسح المدراء": 3,
        "مسح المنشئين": 4, "مسح المنشئين الاساسيين": 5,
        "مسح الثانوين": 7, "مسح المطورين": 8,
    }
    if cmd_text in clear_rank_map and rank >= 6:
        cur.execute("DELETE FROM ranks WHERE chat_id=? AND rank_level=?", (chat_id, clear_rank_map[cmd_text])); db.commit()
        await event.reply(f"🗑️ تم {cmd_text}."); return
    if cmd_text in ("مسح الرتب", "تنزيل الكل") and rank >= 6:
        cur.execute("DELETE FROM ranks WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح جميع الرتب."); return

    if (cmd_text.startswith("اضف امر ") or cmd_text.startswith("اضف اختصار ")) and rank >= 3 and "=" in cmd_text:
        short_c, full_c = [x.strip() for x in cmd_text.split(" ", 2)[2].split("=", 1)]
        cur.execute("REPLACE INTO aliases (chat_id, short_cmd, full_cmd) VALUES (?,?,?)", (chat_id, short_c, full_c)); db.commit()
        await event.reply(f"✅ تم حفظ الأمر `{short_c}` -> `{full_c}`"); return
    if cmd_text.startswith("حذف امر ") and rank >= 3:
        cur.execute("DELETE FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, cmd_text[9:].strip())); db.commit()
        await event.reply("🗑️ تم حذف الأمر."); return
    if cmd_text == "مسح الاوامر المضافه" and rank >= 3:
        cur.execute("DELETE FROM aliases WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الأوامر المضافة."); return
    if cmd_text.startswith("اضف رد ") and rank >= 3 and "|" in cmd_text:
        trig, resp = [x.strip() for x in cmd_text[7:].split("|", 1)]
        cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig, resp)); db.commit()
        await event.reply(f"✅ تم إضافة الرد: **{trig}**"); return
    if cmd_text.startswith("حذف رد ") and rank >= 3:
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, cmd_text[7:].strip())); db.commit()
        await event.reply("🗑️ تم حذف الرد."); return
    if cmd_text == "ردود المدير":
        rows = cur.execute("SELECT trigger FROM replies WHERE chat_id=?", (chat_id,)).fetchall()
        await event.reply("📝 " + ("، ".join(r["trigger"] for r in rows) if rows else "لا يوجد ردود.")); return

    if cfg["replies_enabled"] == 1:
        r = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
        if r: await event.reply(r["response"]); return
        gr = cur.execute("SELECT response FROM global_replies WHERE trigger=?", (raw_text,)).fetchone()
        if gr: await event.reply(gr["response"])


@client.on(events.CallbackQuery)
async def callbacks(event):
    data = event.data.decode("utf-8", errors="ignore")
    chat_id = event.chat_id or 0

    if data.startswith("menu:"):
        sec = data.split(":", 1)[1]
        mapping = {
            "main": (main_menu_text(), main_menu_buttons()),
            "locks": (locks_menu_text(), locks_menu_buttons()),
            "group": (group_menu_text(), main_menu_buttons()),
            "toggle": (toggle_menu_text(), main_menu_buttons()),
            "bot": (bot_menu_text(), main_menu_buttons()),
            "other": (other_menu_text(), main_menu_buttons()),
        }
        if sec in mapping:
            txt_m, btns = mapping[sec]
            await event.edit(txt_m, buttons=btns)
        return

    if data.startswith("anti_t:"):
        _, key, page_s = data.split(":")
        toggle_anti_media(chat_id, key)
        await event.edit(buttons=anti_media_buttons(chat_id, int(page_s)))
        return
    if data.startswith("anti_p:"):
        page = int(data.split(":")[1])
        await event.edit(buttons=anti_media_buttons(chat_id, page))
        return

    if data.startswith("fun_t:"):
        key = data.split(":")[1]
        toggle_fun(chat_id, key)
        await event.edit(buttons=fun_settings_buttons(chat_id))
        return

    if data.startswith("game_t:"):
        _, key, page_s = data.split(":")
        toggle_game(chat_id, key)
        await event.edit(buttons=game_settings_buttons(chat_id, int(page_s)))
        return
    if data.startswith("game_p:"):
        page = int(data.split(":")[1])
        await event.edit(buttons=game_settings_buttons(chat_id, page))
        return

    if data.startswith("idwiz:"):
        _, action, skey = data.split(":", 2)
        sess = pending_id_wizard.get(skey)
        if not sess:
            await event.answer("انتهت جلسة تغيير الأيدي.", alert=True); return
        sender_obj = await event.get_sender()
        if event.sender_id != sess["owner_id"] and not is_dev(sender_obj):
            await event.answer("هذا الزر للمشرف الذي بدأ التغيير فقط.", alert=True); return
        cid = sess["chat_id"]
        get_id_template(cid)
        if action == "next":
            sess["idx"] = (sess["idx"] + 1) % len(ID_TEMPLATES)
            cur.execute("UPDATE id_templates SET template_idx=? WHERE chat_id=?", (sess["idx"], cid)); db.commit()
            preview = render_id_card(cid, sender_obj, RANK_NAMES.get(get_user_rank(cid, sender_obj), "العضو"), 5, 0, 100, 0, 0, 6)
            await event.edit(f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender_obj)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}", buttons=id_wizard_buttons(skey))
        elif action == "ok":
            cur.execute("UPDATE id_templates SET template_idx=?, custom_template='' WHERE chat_id=?", (sess["idx"], cid)); db.commit()
            pending_id_wizard.pop(skey, None)
            await event.edit("✅ تم تعيين كليشة الأيدي بنجاح.")
        elif action == "cancel":
            pending_id_wizard.pop(skey, None)
            await event.edit("❌ تم إلغاء تغيير الأيدي.")
        return

    if data.startswith("whisper:"):
        wid = data.split(":", 1)[1]
        item = active_whispers.get(wid)
        if not item:
            await event.answer("انتهت صلاحية الهمسة.", alert=True); return
        from_id, to_id, txt_w = item
        await event.answer(f"💌 {txt_w}" if event.sender_id in (from_id, to_id) else "هذه الهمسة ليست لك!", alert=True)
        return


async def main():
    if not BOT_TOKEN and not (USE_USER_SESSION and SESSION):
        raise RuntimeError("يرجى تعيين BOT_TOKEN أو SESSION في متغيرات البيئة.")
    threading.Thread(target=run_flask, daemon=True).start()
    if USE_USER_SESSION and SESSION:
        await client.start()
    else:
        await client.start(bot_token=BOT_TOKEN)
    me = await client.get_me()
    print(f"SHGHF running -> {me.username or me.first_name}")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
