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
from telethon.errors import FloodWaitError, UserAdminInvalidError, ChatAdminRequiredError

# ------------------------------------------------------------------------------
# المتغيرات الأساسية
# ------------------------------------------------------------------------------
API_ID = int(os.getenv("API_ID", "2040"))
API_HASH = os.getenv("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.getenv("BOT_TOKEN", "9279071882:AAE0hprGfV6feg4ASfefMI_rgmCETTWLazk")
SESSION = os.getenv(
    "SESSION",
    "1ApWapzMBu1YA5tP4UxUmJHUgOiM0G9esZAljPIxIbV3K7aI1HjWtyOEseGg-rA4iErVgb_FYNbwfJ4j4JEAXfBX2LiZshpwNQ-WhEQrYvSZUzGLi2tDR9MVmkZ-rp0sO01qR7mjjDI2BTUtm1Cv2GJffwhjgOEdcfStRXtcCBJzFYIAXxb6uy0s7VxXW0SQfP8p1onVvF9RbhcymM9BqdSUAel7KqmVCEN3t60Kv8DcZj0XnhVoLandziJCub6nH9KetXpk78yfRditCXabbfiy3zYvBQHSgFIQP3fjeAm611Pu9OP4X2s-z47Z04zm6vKMB_YuUpswpZF44RP-HiFjqaqNsM84=",
)
DEV_USERNAME = os.getenv("DEV_USERNAME", "C5_SC").replace("@", "")
DEV_ID = int(os.getenv("DEV_ID", "0"))
PORT = int(os.getenv("PORT", "10000"))
SOURCE_NAME = "تطوير بِࢪهمِ اެݪ جَبِؤࢪ"
DEV_TAG = f"DEv :~  @{DEV_USERNAME}"

# ------------------------------------------------------------------------------
# خادم Flask خفيف
# ------------------------------------------------------------------------------
web_app = Flask("main")


@web_app.route("/")
def home():
    return f"{SOURCE_NAME}\n{DEV_TAG}"


def run_flask():
    web_app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)


# ------------------------------------------------------------------------------
# عميل Telethon
# ------------------------------------------------------------------------------
USE_USER_SESSION = os.getenv("USE_USER_SESSION", "0") == "1"

if USE_USER_SESSION and SESSION:
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
else:
    client = TelegramClient(StringSession(), API_ID, API_HASH)

# ------------------------------------------------------------------------------
# قاعدة البيانات الكاملة (SQLite)
# ------------------------------------------------------------------------------
DB_PATH = "birhm_full.db"
db = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = db.cursor()


def init_db():
    cur.execute("""CREATE TABLE IF NOT EXISTS groups (
        chat_id INTEGER PRIMARY KEY,
        title TEXT,
        active INTEGER DEFAULT 1,
        welcome TEXT DEFAULT 'أهلاً بك يا {name} في مجموعة {title} 🌹',
        rules TEXT DEFAULT 'يرجى الالتزام بقوانين المجموعة واحترام الجميع.',
        max_warns INTEGER DEFAULT 3,
        warn_action TEXT DEFAULT 'mute',
        id_photo INTEGER DEFAULT 1,
        anti_raid INTEGER DEFAULT 0,
        anti_nuke INTEGER DEFAULT 1,
        flood_limit INTEGER DEFAULT 4,
        flood_window REAL DEFAULT 3.0,
        banned_group INTEGER DEFAULT 0,
        tag_name TEXT DEFAULT ''
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS locks (
        chat_id INTEGER,
        lock_type TEXT,
        status INTEGER DEFAULT 0,
        PRIMARY KEY (chat_id, lock_type)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS ranks (
        chat_id INTEGER,
        user_id INTEGER,
        rank_level INTEGER,
        PRIMARY KEY (chat_id, user_id)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS muted_users (
        chat_id INTEGER,
        user_id INTEGER,
        PRIMARY KEY (chat_id, user_id)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS global_bans (
        user_id INTEGER PRIMARY KEY,
        reason TEXT DEFAULT 'عام'
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS warns (
        chat_id INTEGER,
        user_id INTEGER,
        count INTEGER DEFAULT 0,
        PRIMARY KEY (chat_id, user_id)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS replies (
        chat_id INTEGER,
        trigger TEXT,
        response TEXT,
        PRIMARY KEY (chat_id, trigger)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS global_replies (
        trigger TEXT PRIMARY KEY,
        response TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS aliases (
        chat_id INTEGER,
        short_cmd TEXT,
        full_cmd TEXT,
        PRIMARY KEY (chat_id, short_cmd)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS filters (
        chat_id INTEGER,
        word TEXT,
        PRIMARY KEY (chat_id, word)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS user_stats (
        chat_id INTEGER,
        user_id INTEGER,
        messages INTEGER DEFAULT 0,
        points INTEGER DEFAULT 0,
        coins INTEGER DEFAULT 100,
        last_daily REAL DEFAULT 0,
        PRIMARY KEY (chat_id, user_id)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS fun_titles (
        chat_id INTEGER,
        user_id INTEGER,
        title TEXT,
        PRIMARY KEY (chat_id, user_id, title)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS marriages (
        chat_id INTEGER,
        user1 INTEGER,
        user2 INTEGER,
        PRIMARY KEY (chat_id, user1)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS notes (
        chat_id INTEGER,
        name TEXT,
        content TEXT,
        PRIMARY KEY (chat_id, name)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS bot_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS id_templates (
        chat_id INTEGER PRIMARY KEY,
        template_idx INTEGER DEFAULT 0,
        custom_template TEXT DEFAULT '',
        banner_url TEXT DEFAULT '',
        show_photo INTEGER DEFAULT 1
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS user_edits (
        chat_id INTEGER,
        user_id INTEGER,
        edits INTEGER DEFAULT 0,
        PRIMARY KEY (chat_id, user_id)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS group_invites (
        chat_id INTEGER,
        user_id INTEGER,
        invited INTEGER DEFAULT 0,
        PRIMARY KEY (chat_id, user_id)
    )""")
    db.commit()


init_db()

# ------------------------------------------------------------------------------
# الرتب والأقفال والاختصارات العراقية الشاملة
# ------------------------------------------------------------------------------
RANK_NAMES = {
    0: "عضو",
    1: "مميز",
    2: "ادمن",
    3: "مدير",
    4: "منشئ",
    5: "مالك",
    6: "مالك اساسي",
    7: "مطور ثانوي",
    9: "المطور الاساسي",
}

ALL_LOCKS = {
    "الروابط": "links", "روابط": "links",
    "المعرفات": "usernames", "معرفات": "usernames", "اليوزرات": "usernames",
    "التاج": "mention", "تاج": "mention",
    "التوجيه": "forward", "توجيه": "forward",
    "الصور": "photo", "صور": "photo",
    "الفيديو": "video", "فيديو": "video",
    "البصمات": "voice", "بصمات": "voice",
    "الصوت": "audio", "صوت": "audio",
    "الملصقات": "sticker", "ملصقات": "sticker",
    "المتحركة": "animation", "متحركة": "animation", "متحركه": "animation", "المتحركه": "animation",
    "الملفات": "document", "ملفات": "document",
    "الجهات": "contact", "جهات": "contact",
    "الموقع": "location", "موقع": "location",
    "التكرار": "flood", "تكرار": "flood",
    "الدردشة": "chat", "الدردشه": "chat", "الشات": "chat",
    "البوتات": "bots", "بوتات": "bots",
    "الاستفتاء": "poll", "استفتاء": "poll",
    "الشارحة": "spoiler", "الماركداون": "markdown",
    "الانجليزية": "english", "العربية": "arabic",
    "الاشعارات": "service", "الدخول": "service",
    "الكل": "all", "كل": "all",
}

DEFAULT_ALIASES = {
    "تف": "تفعيل", "تع": "تعطيل",
    "ح": "حظر", "غح": "الغاء الحظر",
    "ط": "طرد", "ك": "كتم", "غك": "الغاء الكتم",
    "تق": "تقييد", "غتق": "الغاء التقييد",
    "انذار": "تحذير", "محذ": "مسح التحذيرات",
    "ت": "تثبيت", "غت": "الغاء التثبيت",
    "م": "مسح",
    "راد": "رفع ادمن", "تاد": "تنزيل ادمن",
    "رم": "رفع مدير", "تم": "تنزيل مدير",
    "رمن": "رفع منشئ", "تمن": "تنزيل منشئ",
    "رمي": "رفع مميز", "تمي": "تنزيل مميز",
    "ق": "قفل", "ف": "فتح",
    "id": "ايدي", "كش": "كشف",
    "ر": "الرابط", "قو": "القوانين",
    "اذ": "اذاعة", "احص": "الاحصائيات",
    "كت": "كت تويت", "اسرع": "تسريع", "أسرع": "تسريع",
}

# ------------------------------------------------------------------------------
# قوالب كليشة الأيدي + نظام تغيير الأيدي التفاعلي
# ------------------------------------------------------------------------------
ID_TEMPLATES = [
    (
        "• ايديك : ( #id )\n"
        "• معرفك : ( @#username )\n"
        "• رتبتك : ( #rank )\n"
        "• رسائلك : ( #msgs )\n"
        "• نقاطك : ( #stast )\n"
        "• سحكاتك : ( #edit )\n"
        "• صورك : ( #photos )"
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
    (
        "تغيير الايدي\n"
        "= ⋮ UserName : #username\n"
        "= ⋮ Msgs : #msgs\n"
        "= ⋮ Photos : #photos\n"
        "= ⋮ ID : #id\n"
        "= ⋮ Auto : #auto\n"
        "= ⋮ Stast : #stast\n"
        "= ⋮ Edits : #edit\n"
        "= ⋮ Game : #game\n"
        "= ⋮ Contacts : #AddMem\n"
        "= ⋮ Description : #Description\n"
        "= ⋮ Bio : #Bio"
    ),
]

pending_id_wizard = {}

# ------------------------------------------------------------------------------
# بنوك الألعاب والتسلية العراقية
# ------------------------------------------------------------------------------
KAT_TWEET = [
    "شنو أكثر شي يخليك ترتاح نفسياً؟",
    "لو رجع بيك الزمن 5 سنين، شنو أول شي تغيره؟",
    "آخر مرة ضحكت بيها من گلبك شوكت؟",
    "أكبر غلطة سويتها بحياتك وتعلمت منها؟",
    "منو الشخص اللي ما تكدر تستغني عنه يوم واحد؟",
    "شنو أكثر صفة تكرهها بالناس؟",
    "لو تربح مليار دينار هسه، شنو أول شي تشتريه؟",
    "تفضل الصراحة الجارحة لو المجاملة؟",
    "شنو أغرب حلم شفته بحياتك؟",
    "شنو الموقف اللي خلاك تتغير 180 درجة؟",
]

SARAHA_LIST = [
    "بصراحة، تغار من أحد بالكروب؟",
    "بصراحة، كم مرة حبيت حب حقيقي؟",
    "بصراحة، جذبت على أهلك هذا الأسبوع؟",
    "بصراحة، لو خيروك بين الفلوس والحب شتختار؟",
    "بصراحة، عندك سر ما يعرفه غيرك؟",
    "بصراحة، منو أول شخص تفكر بيه قبل ما تنام؟",
    "بصراحة، راضي عن نفسك هالفترة؟",
]

EQAB_LIST = [
    "دز رسالة لآخر شخص بالخاص گله (مشتاقلك).",
    "اكتب اسمك بالمقلوب 3 مرات بالكروب.",
    "اعترف بشي سويته بالطفولة.",
    "گول نكتة عراقية قوية هسه.",
    "دز إيموجي عشوائي 10 مرات.",
    "غير بايو حسابك لمدة ساعة لكلمة (أنا تابع للزعيم).",
]

LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
    "لو خيروك: تسافر لأي دولة مجاناً لو تاخذ أحدث سيارة؟",
    "لو خيروك: تقرأ أفكار الناس لو تعرف المستقبل؟",
    "لو خيروك: ترجع للماضي لو تروح للمستقبل؟",
]

RIDDLES = [
    ("شيء يمشي بلا رجلين ويبكي بلا عينين، شنو هو؟", "الغيم"),
    ("مدينة عراقية يُلقبها أهلها بالفيحاء، شنو هي؟", "البصرة"),
    ("نهر يلتقي بدجلة في القرنة، شنو اسمه؟", "الفرات"),
    ("شيء كلما زاد نقص، شنو هو؟", "العمر"),
    ("بيت بلا أبواب ولا نوافذ، شنو هو؟", "بيت الشعر"),
]

PROVERBS = [
    "اللي ما يعرف للصگر يشويه.",
    "باب النجار مخلّع.",
    "أبو المثل گال: الحجاية بالمليان.",
    "على گد لحافك مد رجليك.",
    "اللي يريد الدح ما يگول أح.",
]

JOKES = [
    "مرة واحد راح للدكتور گله دكتور أنسى بسرعة، گله من شوكت؟ گله منو أنت؟ 😂",
    "محشش سألوه شنو أكثر شي تحبه بالشتاء؟ گال الصوبة لأنها دافية وماتحجي! 😅",
    "واحد اشترى ساعة ذكية، كل ما يباوع بيها تگله: روح اشتغل! 🤣",
]

FLAGS_QUIZ = [
    ("🇮🇶", "العراق"),
    ("🇪🇬", "مصر"),
    ("🇸🇦", "السعودية"),
    ("🇯🇴", "الأردن"),
    ("🇹🇷", "تركيا"),
    ("🇯🇵", "اليابان"),
]

FAST_WORDS = [
    "بغداد", "العراق", "برمجة", "تيليكرام", "الزعيم", "المعلم",
    "دجلة", "الفرات", "بصرة", "موصل", "كوت", "كربلاء", "حماية", "نجف", "أربيل",
]

FUN_RANKS = [
    "خبل", "ذكي", "ملك", "امير", "أمير", "اميره", "أميرة",
    "اسد", "أسد", "ذيب", "حلو", "حلوه", "اسطورة", "فخر", "كبد", "حبيب", "نفس",
]

# ذاكرة الألعاب والحماية الفورية
active_fast_game = {}
active_riddle_game = {}
active_flag_game = {}
active_whispers = {}
flood_tracker = defaultdict(list)
nuke_tracker = defaultdict(list)
pending_afk = {}
muted_chat_global = False
replies_enabled = defaultdict(lambda: True)


# ------------------------------------------------------------------------------
# دوال مساعدة
# ------------------------------------------------------------------------------
def mention_user(user) -> str:
    name = (getattr(user, "first_name", None) or "مستخدم").replace("[", "").replace("]", "")
    return f"[{name}](tg://user?id={user.id})"


def is_dev(user) -> bool:
    if not user:
        return False
    if DEV_ID and user.id == DEV_ID:
        return True
    username = getattr(user, "username", None)
    if username and username.lower() == DEV_USERNAME.lower():
        return True
    return False


def get_user_rank(chat_id: int, user) -> int:
    if not user:
        return 0
    if is_dev(user):
        return 9
    row = cur.execute(
        "SELECT rank_level FROM ranks WHERE chat_id=? AND user_id=?",
        (chat_id, user.id),
    ).fetchone()
    return row[0] if row else 0


def set_user_rank(chat_id: int, user_id: int, level: int):
    if level <= 0:
        cur.execute("DELETE FROM ranks WHERE chat_id=? AND user_id=?", (chat_id, user_id))
    else:
        cur.execute(
            "REPLACE INTO ranks (chat_id, user_id, rank_level) VALUES (?,?,?)",
            (chat_id, user_id, level),
        )
    db.commit()


def ensure_group(chat_id: int, title: str = ""):
    cur.execute(
        "INSERT OR IGNORE INTO groups (chat_id, title, active) VALUES (?,?,1)",
        (chat_id, title),
    )
    if title:
        cur.execute("UPDATE groups SET title=? WHERE chat_id=?", (title, chat_id))
    db.commit()


def get_group_cfg(chat_id: int) -> dict:
    ensure_group(chat_id)
    row = cur.execute(
        "SELECT title, active, welcome, rules, max_warns, warn_action, id_photo, anti_raid, "
        "anti_nuke, flood_limit, flood_window, banned_group, tag_name FROM groups WHERE chat_id=?",
        (chat_id,),
    ).fetchone()
    keys = [
        "title", "active", "welcome", "rules", "max_warns", "warn_action",
        "id_photo", "anti_raid", "anti_nuke", "flood_limit", "flood_window",
        "banned_group", "tag_name",
    ]
    return dict(zip(keys, row))


def add_stats(chat_id: int, user_id: int, msgs: int = 0, pts: int = 0, coins: int = 0):
    cur.execute(
        "INSERT INTO user_stats (chat_id, user_id, messages, points, coins, last_daily) "
        "VALUES (?,?,?,?,?,0) ON CONFLICT(chat_id, user_id) DO UPDATE SET "
        "messages = messages + ?, points = points + ?, coins = coins + ?",
        (chat_id, user_id, msgs, pts, coins, msgs, pts, coins),
    )
    db.commit()


def is_group_active(chat_id: int) -> bool:
    row = cur.execute("SELECT active, banned_group FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
    if not row:
        return False
    return row[0] == 1 and row[1] == 0


def get_id_template(chat_id: int) -> tuple:
    cur.execute(
        "INSERT OR IGNORE INTO id_templates (chat_id, template_idx, custom_template, banner_url, show_photo) "
        "VALUES (?,0,'','',1)",
        (chat_id,),
    )
    db.commit()
    row = cur.execute(
        "SELECT template_idx, custom_template, banner_url, show_photo FROM id_templates WHERE chat_id=?",
        (chat_id,),
    ).fetchone()
    return row if row else (0, "", "", 1)


def render_id_card(chat_id: int, sender, rank_name: str, msgs: int, pts: int, coins: int, edits: int, invited: int, photos_cnt: int, bio: str = "") -> str:
    idx, custom_tpl, _, _ = get_id_template(chat_id)
    tpl = custom_tpl.strip() if custom_tpl and custom_tpl.strip() else ID_TEMPLATES[idx % len(ID_TEMPLATES)]
    uname = getattr(sender, "username", None) or "لا يوجد"
    auto_val = "مفعل" if is_group_active(chat_id) else "معطل"
    replacements = {
        "#id": str(sender.id),
        "#username": uname,
        "#rank": rank_name,
        "#msgs": str(msgs),
        "#stast": str(pts),
        "#coins": str(coins),
        "#edit": str(edits),
        "#photos": str(photos_cnt),
        "#auto": auto_val,
        "#game": "تسريع/حزورة",
        "#AddMem": str(invited),
        "#Description": SOURCE_NAME,
        "#Bio": bio or "لا يوجد",
    }
    out = tpl
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def id_wizard_buttons(session_key: str):
    return [
        [Button.inline("( تأكيد )", f"idwiz:ok:{session_key}".encode()), Button.inline("( التالي )", f"idwiz:next:{session_key}".encode())],
        [Button.inline("( الغاء )", f"idwiz:cancel:{session_key}".encode())],
    ]


def get_lock(chat_id: int, lock_key: str) -> bool:
    row = cur.execute(
        "SELECT status FROM locks WHERE chat_id=? AND lock_type=?",
        (chat_id, lock_key),
    ).fetchone()
    return bool(row and row[0] == 1)


def set_lock(chat_id: int, lock_key: str, status: int):
    if lock_key == "all":
        for k in set(ALL_LOCKS.values()):
            if k != "all":
                cur.execute(
                    "REPLACE INTO locks (chat_id, lock_type, status) VALUES (?,?,?)",
                    (chat_id, k, status),
                )
    else:
        cur.execute(
            "REPLACE INTO locks (chat_id, lock_type, status) VALUES (?,?,?)",
            (chat_id, lock_key, status),
        )
    db.commit()


def resolve_alias(chat_id: int, text: str) -> str:
    parts = text.strip().split(maxsplit=1)
    if not parts:
        return text
    first = parts[0]
    rest = parts[1] if len(parts) > 1 else ""
    row = cur.execute(
        "SELECT full_cmd FROM aliases WHERE chat_id=? AND short_cmd=?",
        (chat_id, first),
    ).fetchone()
    if row:
        return f"{row[0]} {rest}".strip()
    if first in DEFAULT_ALIASES:
        return f"{DEFAULT_ALIASES[first]} {rest}".strip()
    return text.strip()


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


def help_buttons():
    return [
        [Button.url(DEV_TAG, f"https://t.me/{DEV_USERNAME}")],
        [Button.inline("• الحماية •", b"help_locks"), Button.inline("• الإدارة •", b"help_admin")],
        [Button.inline("• الرتب •", b"help_ranks"), Button.inline("• الألعاب •", b"help_games")],
        [Button.inline("• المطور •", b"help_dev"), Button.inline("• الاختصارات •", b"help_aliases")],
    ]


# ------------------------------------------------------------------------------
# أوامر الخاص (/start)
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def start_private(event):
    txt = (event.raw_text or "").strip()
    sender = await event.get_sender()
    if txt in ("/start", "start"):
        await event.reply(
            f"**{SOURCE_NAME}**\n{DEV_TAG}\n\nأضفني إلى مجموعتك وارفعني أدمن ثم أرسل: `تفعيل`",
            buttons=help_buttons(),
        )
        return
    if sender and is_dev(sender) and txt.startswith("اذاعة خاص "):
        body = txt[11:].strip()
        users = cur.execute("SELECT DISTINCT user_id FROM user_stats").fetchall()
        sent = 0
        for (uid,) in users:
            try:
                await client.send_message(uid, body)
                sent += 1
                await asyncio.sleep(0.25)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds)
            except Exception:
                pass
        await event.reply(f"تمت الإذاعة الخاصة إلى **{sent}** مستخدم 📩")


# ------------------------------------------------------------------------------
# الترحيب + حماية البوتات + مكافحة التفليش والهجوم + عداد الدعوات
# ------------------------------------------------------------------------------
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
            cur.execute(
                "INSERT INTO group_invites (chat_id, user_id, invited) VALUES (?,?,?) "
                "ON CONFLICT(chat_id, user_id) DO UPDATE SET invited = invited + ?",
                (chat_id, adder.id, len(users), len(users)),
            )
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
                    await event.reply(f"⛔ تم طرد {mention_user(u)} (محظور عام - السبب: {gban[0]})")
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

            if not get_lock(chat_id, "service"):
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
                    await client(EditAdminRequest(
                        chat_id, actor.id,
                        ChatBannedRights(until_date=None),
                        rank="",
                    ))
                    await client.send_message(chat_id, f"🛡️ تم سحب صلاحيات {mention_user(actor)} لحماية المجموعة من التفليش!")
                except Exception:
                    pass


# ------------------------------------------------------------------------------
# فحص الأقفال والكلمات الممنوعة
# ------------------------------------------------------------------------------
async def check_locks_and_delete(event, raw_text: str, user_id: int, cfg: dict) -> bool:
    chat_id = event.chat_id
    msg = event.message

    filters_rows = cur.execute("SELECT word FROM filters WHERE chat_id=?", (chat_id,)).fetchall()
    for (w,) in filters_rows:
        if w and w in raw_text:
            await msg.delete()
            return True

    if get_lock(chat_id, "chat"):
        await msg.delete(); return True
    if get_lock(chat_id, "forward") and msg.fwd_from:
        await msg.delete(); return True
    if get_lock(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", raw_text, re.I):
        await msg.delete(); return True
    if get_lock(chat_id, "usernames") and "@" in raw_text:
        await msg.delete(); return True
    if get_lock(chat_id, "mention") and msg.mentioned:
        await msg.delete(); return True
    if get_lock(chat_id, "photo") and msg.photo:
        await msg.delete(); return True
    if get_lock(chat_id, "video") and msg.video:
        await msg.delete(); return True
    if get_lock(chat_id, "voice") and msg.voice:
        await msg.delete(); return True
    if get_lock(chat_id, "audio") and msg.audio:
        await msg.delete(); return True
    if get_lock(chat_id, "sticker") and msg.sticker:
        await msg.delete(); return True
    if get_lock(chat_id, "animation") and msg.gif:
        await msg.delete(); return True
    if get_lock(chat_id, "document") and msg.document:
        await msg.delete(); return True
    if get_lock(chat_id, "contact") and msg.contact:
        await msg.delete(); return True
    if get_lock(chat_id, "location") and msg.geo:
        await msg.delete(); return True
    if get_lock(chat_id, "poll") and msg.poll:
        await msg.delete(); return True
    if get_lock(chat_id, "english") and re.search(r"[A-Za-z]{4,}", raw_text):
        await msg.delete(); return True
    if get_lock(chat_id, "arabic") and re.search(r"[\u0600-\u06FF]{4,}", raw_text):
        await msg.delete(); return True
    if get_lock(chat_id, "flood"):
        now = time.time()
        key = (chat_id, user_id)
        limit = int(cfg.get("flood_limit") or 4)
        window = float(cfg.get("flood_window") or 3.0)
        flood_tracker[key] = [t for t in flood_tracker[key] if now - t < window]
        flood_tracker[key].append(now)
        if len(flood_tracker[key]) >= limit:
            await msg.delete(); return True
    return False


# ------------------------------------------------------------------------------
# عداد السحكات / تعديل الرسائل
# ------------------------------------------------------------------------------
@client.on(events.MessageEdited(incoming=True, func=lambda e: e.is_group))
async def edited_counter(event):
    sender = await event.get_sender()
    if sender:
        cur.execute(
            "INSERT INTO user_edits (chat_id, user_id, edits) VALUES (?,?,1) "
            "ON CONFLICT(chat_id, user_id) DO UPDATE SET edits = edits + 1",
            (event.chat_id, sender.id),
        )
        db.commit()


# ------------------------------------------------------------------------------
# المحرك الرئيسي للمجموعات
# ------------------------------------------------------------------------------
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

    raw_text = (event.raw_text or "").strip()
    rank = get_user_rank(chat_id, sender)
    cmd_text = resolve_alias(chat_id, raw_text)
    cfg = get_group_cfg(chat_id)

    # فحص الحظر العام
    gban = cur.execute("SELECT reason FROM global_bans WHERE user_id=?", (sender.id,)).fetchone()
    if gban and not is_dev(sender):
        try:
            await client(EditBannedRequest(chat_id, sender.id, ChatBannedRights(until_date=None, view_messages=True)))
            await event.delete()
        except Exception:
            pass
        return

    # تفعيل / تعطيل البوت
    if cmd_text == "تفعيل":
        if rank >= 2 or is_dev(sender) or (await is_tg_admin(chat_id, sender.id)):
            cur.execute("UPDATE groups SET active=1, banned_group=0 WHERE chat_id=?", (chat_id,))
            db.commit()
            if not is_dev(sender) and rank < 5:
                set_user_rank(chat_id, sender.id, 5)
            await event.reply(f"تم التفعيل ✅\n**{SOURCE_NAME}**\n{DEV_TAG}")
        return

    if cfg["banned_group"] == 1 and not is_dev(sender):
        return
    if cfg["active"] != 1:
        return

    if cmd_text == "تعطيل" and rank >= 4:
        cur.execute("UPDATE groups SET active=0 WHERE chat_id=?", (chat_id,))
        db.commit()
        await event.reply("تم التعطيل ⛔")
        return

    # فحص كتم الدردشة العامة / المكتومين
    if muted_chat_global and rank < 2:
        try: await event.delete()
        except Exception: pass
        return

    muted = cur.execute("SELECT 1 FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
    if muted and rank < 2:
        try: await event.delete()
        except Exception: pass
        return

    # إلغاء AFK التلقائي عند العودة
    if sender.id in pending_afk:
        reason_afk = pending_afk.pop(sender.id)
        await event.reply(f"أهلاً بعودتك {mention_user(sender)} (كنت غائباً: {reason_afk})")

    # فحص الأقفال للأعضاء (أقل من مميز)
    if rank < 1:
        try:
            if await check_locks_and_delete(event, raw_text, sender.id, cfg):
                return
        except Exception:
            pass

    # ==================== إجابات الألعاب النشطة ====================
    if chat_id in active_fast_game and raw_text == active_fast_game[chat_id]:
        word = active_fast_game.pop(chat_id)
        add_stats(chat_id, sender.id, pts=10, coins=25)
        await event.reply(f"🎉 كفو {mention_user(sender)}! كتب **{word}** أولاً (+10 نقاط، +25 عملة) 🏆")
        return

    if chat_id in active_riddle_game and raw_text == active_riddle_game[chat_id]:
        ans = active_riddle_game.pop(chat_id)
        add_stats(chat_id, sender.id, pts=15, coins=40)
        await event.reply(f"🧠 صحيح! الجواب **{ans}** — فاز {mention_user(sender)} (+15 نقطة، +40 عملة)")
        return

    if chat_id in active_flag_game and raw_text == active_flag_game[chat_id]:
        country = active_flag_game.pop(chat_id)
        add_stats(chat_id, sender.id, pts=15, coins=40)
        await event.reply(f"🌍 ممتاز! العلم يعود لـ **{country}** — فاز {mention_user(sender)} (+15 نقطة)")
        return

    # ==================== الأوامر الشاملة والاختصارات ====================
    if cmd_text in ("الاوامر", "الأوامر", "مساعدة", "اوامر", "ترتيب الأوامر", "قائمة الاختصارات"):
        await event.reply(
            f"**{SOURCE_NAME}**\n{DEV_TAG}\n\n"
            "• الحماية: `قفل/فتح` (الروابط، المعرفات، التاج، التوجيه، الصور، الفيديو، الملصقات، التكرار، البوتات، الكل)\n"
            "• الإدارة: `حظر`، `طرد`، `كتم`، `تحذير`، `تثبيت`، `مسح`، `كتم الكل`، `الغاء كتم الكل`\n"
            "• الرتب: `رفع/تنزيل` (مميز، ادمن، مدير، منشئ، مالك)\n"
            "• الألعاب: `الالعاب`، `كت تويت`، `صراحة`، `عقاب`، `لو خيروك`، `حزورة`، `اعلام`، `امثال`، `نكتة`، `تسريع`، `راتب`، `تحويل`، `زواج`، `طلاق`، `همسة`",
            buttons=help_buttons(),
        )
        return

    if cmd_text in ("الالعاب", "الألعاب", "العاب", "التسلية", "تسليه"):
        await event.reply(
            "🎮 **الألعاب والتسلية الكاملة:**\n"
            "• `كت تويت` (`كت`) | `صراحة` | `عقاب` | `لو خيروك`\n"
            "• `حزورة` | `اعلام` | `امثال` | `نكتة`\n"
            "• `تسريع` (`اسرع`) | `نقاطي` | `المتصدرين` | `رصيدي` | `راتب` | `تحويل` (بالرد + رقم)\n"
            "• `نسبة الحب` | `نسبة الجمال` | `نسبة الذكاء` | `نسبة الخبال` | `نسبة الكشخة`\n"
            "• `زواج` | `طلاق` | `زوجتي` | `همسة` | `رفع` + لقب (`خبل`، `ذكي`، `ملك`، `اسد`...)\n"
            "• `معلومة` | `حظي` | `تغيير` | `سمايلات` | `مساهمة`"
        )
        return

    # ألعاب وتسلية
    if cmd_text == "كت تويت":
        await event.reply(f"💬 {random.choice(KAT_TWEET)}"); return
    if cmd_text in ("صراحة", "صراحه"):
        await event.reply(f"🔥 {random.choice(SARAHA_LIST)}"); return
    if cmd_text == "عقاب":
        await event.reply(f"😈 {random.choice(EQAB_LIST)}"); return
    if cmd_text == "لو خيروك":
        await event.reply(f"🤔 {random.choice(LO_KHAYAROK)}"); return
    if cmd_text in ("حزورة", "لغز"):
        q, a = random.choice(RIDDLES)
        active_riddle_game[chat_id] = a
        await event.reply(f"🧩 **حزورة:** {q}"); return
    if cmd_text in ("اعلام", "أعلام", "علم"):
        flag, country = random.choice(FLAGS_QUIZ)
        active_flag_game[chat_id] = country
        await event.reply(f"🏴 هذا علم أي دولة؟ {flag}"); return
    if cmd_text in ("امثال", "أمثال", "مثل"):
        await event.reply(f"📜 {random.choice(PROVERBS)}"); return
    if cmd_text in ("نكتة", "نكته", "نكت"):
        await event.reply(f"😂 {random.choice(JOKES)}"); return
    if cmd_text == "معلومة":
        await event.reply(f"💡 {random.choice(KAT_TWEET)}"); return
    if cmd_text == "حظي":
        await event.reply(f"🍀 حظك اليوم: **{random.randint(1, 100)}%**"); return
    if cmd_text in ("مساهمة", "مساهمه", "تفاعل"):
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        m, p, c = row if row else (0, 0, 100)
        await event.reply(f"📊 مساهمتك في المجموعة:\n• الرسائل: {m}\n• النقاط: {p}\n• العملات: {c}"); return
    if cmd_text == "سمايلات":
        await event.reply("🌹🔥⚡👑💎🎯🏆🛡️✨🎉❤️"); return
    if cmd_text == "تغيير":
        await event.reply(f"🔄 الاسم: **{sender.first_name or ''}** | اليوزر: @{sender.username or 'لا يوجد'}"); return
    if cmd_text == "تسريع":
        word = random.choice(FAST_WORDS)
        active_fast_game[chat_id] = word
        await event.reply(f"⚡ أسرع واحد يكتب: `{word}`"); return

    if cmd_text in ("نقاطي", "نقاط", "رصيدي"):
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        m, p, c = row if row else (0, 0, 100)
        await event.reply(f"🏅 {mention_user(sender)}\n• الرسائل: **{m}**\n• النقاط: **{p}**\n• العملات: **{c}**"); return

    if cmd_text in ("المتصدرين", "توب"):
        rows = cur.execute(
            "SELECT user_id, points FROM user_stats WHERE chat_id=? AND points > 0 ORDER BY points DESC LIMIT 10",
            (chat_id,),
        ).fetchall()
        if not rows:
            await event.reply("لا توجد نقاط مسجلة بعد."); return
        lines = ["🏆 **المتصدرين:**\n"] + [f"{i}. [{uid}](tg://user?id={uid}) — **{pts}**" for i, (uid, pts) in enumerate(rows, 1)]
        await event.reply("\n".join(lines)); return

    if cmd_text == "راتب":
        row = cur.execute("SELECT last_daily FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        last_d = row[0] if row else 0
        now = time.time()
        if now - last_d < 86400:
            rem = int((86400 - (now - last_d)) // 3600)
            await event.reply(f"⏳ استلمت راتبك، ارجع بعد **{rem}** ساعة."); return
        bonus = random.randint(50, 150)
        cur.execute("UPDATE user_stats SET coins = coins + ?, last_daily = ? WHERE chat_id=? AND user_id=?", (bonus, now, chat_id, sender.id))
        db.commit()
        await event.reply(f"💰 استلمت راتبك اليومي: **+{bonus}** عملة"); return

    if cmd_text.startswith("تحويل "):
        amt_s = cmd_text[6:].strip()
        reply = await event.get_reply_message()
        if amt_s.isdigit() and reply and reply.sender_id:
            amt = int(amt_s)
            if amt <= 0 or reply.sender_id == sender.id:
                return
            row = cur.execute("SELECT coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
            bal = row[0] if row else 0
            if bal < amt:
                await event.reply("❌ رصيدك غير كافٍ."); return
            add_stats(chat_id, sender.id, coins=-amt)
            add_stats(chat_id, reply.sender_id, coins=amt)
            await event.reply(f"💸 تم تحويل **{amt}** عملة إلى [{reply.sender_id}](tg://user?id={reply.sender_id})")
        return

    if cmd_text == "نسبة الحب":
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            other = await client.get_entity(reply.sender_id)
            await event.reply(f"❤️ {mention_user(sender)} + {mention_user(other)} = **{random.randint(1, 100)}%**")
        else:
            await event.reply("رد على رسالة الشخص أولاً.")
        return

    for label in ("نسبة الجمال", "نسبة الذكاء", "نسبة الخبال", "نسبة الكشخة"):
        if cmd_text == label:
            reply = await event.get_reply_message()
            target = await client.get_entity(reply.sender_id) if (reply and reply.sender_id) else sender
            await event.reply(f"✨ {label} لـ {mention_user(target)}: **{random.randint(1, 100)}%**")
            return

    if cmd_text == "زواج":
        reply = await event.get_reply_message()
        if not (reply and reply.sender_id):
            await event.reply("رد على رسالة الشخص أولاً."); return
        partner = await client.get_entity(reply.sender_id)
        if partner.id == sender.id:
            await event.reply("لا يمكن الزواج من نفسك."); return
        cur.execute("REPLACE INTO marriages (chat_id, user1, user2) VALUES (?,?,?)", (chat_id, sender.id, partner.id))
        db.commit()
        await event.reply(f"💍 تم عقد قران {mention_user(sender)} على {mention_user(partner)}"); return

    if cmd_text == "زوجتي":
        row = cur.execute("SELECT user2 FROM marriages WHERE chat_id=? AND user1=?", (chat_id, sender.id)).fetchone()
        if row:
            await event.reply(f"💍 زوجتك/شريكك: [{row[0]}](tg://user?id={row[0]})")
        else:
            await event.reply("أنت أعزب حالياً.")
        return

    if cmd_text == "طلاق":
        cur.execute("DELETE FROM marriages WHERE chat_id=? AND (user1=? OR user2=?)", (chat_id, sender.id, sender.id))
        db.commit()
        await event.reply(f"💔 تم الطلاق لـ {mention_user(sender)}"); return

    if cmd_text.startswith("همسة "):
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            target = await client.get_entity(reply.sender_id)
            wid = f"{chat_id}_{event.id}"
            active_whispers[wid] = (sender.id, target.id, cmd_text[5:].strip())
            await event.reply(
                f"💌 همسة إلى {mention_user(target)} من {mention_user(sender)}",
                buttons=[[Button.inline("🔒 عرض الهمسة", f"whisper:{wid}".encode())]],
            )
            try: await event.delete()
            except Exception: pass
        return

    if cmd_text.startswith("رفع "):
        title = cmd_text[4:].strip()
        reply = await event.get_reply_message()
        if title in FUN_RANKS and reply and reply.sender_id:
            target = await client.get_entity(reply.sender_id)
            cur.execute("REPLACE INTO fun_titles (chat_id, user_id, title) VALUES (?,?,?)", (chat_id, target.id, title))
            db.commit()
            await event.reply(f"تم رفع {mention_user(target)} إلى **{title}**"); return

    if cmd_text.startswith("م ") or cmd_text == "م":
        reason = cmd_text[1:].strip() or "مشغول"
        pending_afk[sender.id] = reason
        await event.reply(f"💤 تم تفعيل وضع الغياب لـ {mention_user(sender)} ({reason})"); return

    # ==================== المعلومات والأيدي + تغيير الايدي ====================
    if cmd_text in ("ايدي", "آيدي", "معلوماتي"):
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        cnt, pts, coins = row if row else (0, 0, 100)
        ed_row = cur.execute("SELECT edits FROM user_edits WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        edits = ed_row[0] if ed_row else 0
        inv_row = cur.execute("SELECT invited FROM group_invites WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        invited = inv_row[0] if inv_row else 0
        photos = []
        photos_cnt = 0
        try:
            photos = await client.get_profile_photos(sender.id, limit=10)
            photos_cnt = len(photos)
        except Exception:
            pass
        caption = render_id_card(chat_id, sender, RANK_NAMES.get(rank, "عضو"), cnt, pts, coins, edits, invited, photos_cnt)
        _, _, banner_url, show_photo = get_id_template(chat_id)
        if cfg["id_photo"] == 1 and show_photo == 1:
            try:
                if banner_url:
                    await event.reply(caption, file=banner_url)
                    return
                if photos:
                    buf = io.BytesIO()
                    await client.download_media(photos[0], file=buf)
                    buf.seek(0)
                    await event.reply(caption, file=buf)
                    return
            except Exception:
                pass
        await event.reply(caption); return

    if cmd_text == "تغيير الايدي" and rank >= 2:
        idx, _, _, _ = get_id_template(chat_id)
        skey = f"{chat_id}_{sender.id}_{event.id}"
        pending_id_wizard[skey] = {"chat_id": chat_id, "owner_id": sender.id, "idx": idx}
        preview = render_id_card(chat_id, sender, RANK_NAMES.get(rank, "عضو"), 3, 0, 100, 0, 0, 6)
        await event.reply(
            f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}",
            buttons=id_wizard_buttons(skey),
        )
        return

    if cmd_text.startswith("وضع كليشة الايدي ") and rank >= 3:
        tpl_txt = cmd_text[17:].strip()
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET custom_template=? WHERE chat_id=?", (tpl_txt, chat_id))
        db.commit()
        await event.reply("✅ تم حفظ كليشة الأيدي المخصصة."); return

    if cmd_text.startswith("وضع صورة الايدي ") and rank >= 3:
        url_p = cmd_text[16:].strip()
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET banner_url=?, show_photo=1 WHERE chat_id=?", (url_p, chat_id))
        db.commit()
        await event.reply("✅ تم تعيين صورة/بنر الأيدي."); return

    if cmd_text in ("قائمة الاوامر", "قائمة الأوامر", "الموسوي", "السورس"):
        await event.reply(
            f"📌 **{SOURCE_NAME}** ({DEV_TAG})\n"
            "• `تفعيل الايدي بالصوره` / `تعطيل الايدي بالصوره`\n"
            "• `تغيير الايدي` (معاينة + التالي + تأكيد + الغاء)\n"
            "• `وضع كليشة الايدي` | `وضع صورة الايدي`\n"
            "• `معلومات المجموعة` | `تصفية` | `قائمة الممنوعات` | `قائمة المكتومين`\n"
            "• `مساهمة` | `اضف امر اختصار=امر` | `حذف اختصار`\n"
            "• `منع` | `الغاء منع` | `تفعيل الطوارئ` | `نسخة احتياطية`"
        ); return

    if cmd_text == "معلومات المجموعة" and rank >= 2:
        try:
            full = await client(GetFullChannelRequest(chat_id))
            about = getattr(full.full_chat, "about", "") or "لا يوجد"
            members = getattr(full.full_chat, "participants_count", 0)
            await event.reply(
                f"ℹ️ **معلومات المجموعة:**\n• الاسم: {getattr(chat, 'title', '')}\n"
                f"• الآيدي: `{chat_id}`\n• الأعضاء: {members}\n• الوصف: {about}"
            )
        except Exception:
            await event.reply(f"ℹ️ الاسم: {getattr(chat, 'title', '')} | الآيدي: `{chat_id}`")
        return

    if cmd_text == "تصفية" and rank >= 3:
        removed = 0
        async for p in client.iter_participants(chat_id):
            if getattr(p, "deleted", False):
                try:
                    await client(EditBannedRequest(chat_id, p.id, ChatBannedRights(until_date=None, view_messages=True)))
                    removed += 1
                except Exception:
                    pass
        await event.reply(f"🧹 تم تنظيف **{removed}** حساب محذوف."); return

    if cmd_text == "قائمة الممنوعات" and rank >= 2:
        rows = cur.execute("SELECT word FROM filters WHERE chat_id=?", (chat_id,)).fetchall()
        txt_f = "، ".join(w[0] for w in rows) if rows else "لا يوجد"
        await event.reply(f"🚫 **الكلمات الممنوعة:** {txt_f}"); return

    if cmd_text == "قائمة المكتومين" and rank >= 2:
        rows = cur.execute("SELECT user_id FROM muted_users WHERE chat_id=?", (chat_id,)).fetchall()
        if not rows:
            await event.reply("لا يوجد مكتومون حالياً."); return
        lines = ["🔇 **المكتومون:**"] + [f"• [{uid}](tg://user?id={uid})" for (uid,) in rows]
        await event.reply("\n".join(lines)); return

    if cmd_text == "تفعيل الردود" and rank >= 3:
        replies_enabled[chat_id] = True; await event.reply("✅ تم تفعيل الردود."); return
    if cmd_text == "تعطيل الردود" and rank >= 3:
        replies_enabled[chat_id] = False; await event.reply("⛔ تم تعطيل الردود."); return

    if cmd_text == "تفعيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تفعيل صورة الأيدي ✅"); return
    if cmd_text == "تعطيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تعطيل صورة الأيدي ⛔"); return

    if cmd_text == "رتبتي":
        await event.reply(f"رتبتك: **{RANK_NAMES.get(rank, 'عضو')}**"); return

    if cmd_text.startswith("كشف"):
        target = await get_target_user(event, cmd_text.replace("كشف", "", 1)) or sender
        t_rank = get_user_rank(chat_id, target)
        await event.reply(f"• الاسم: {mention_user(target)}\n• الآيدي: `{target.id}`\n• الرتبة: {RANK_NAMES.get(t_rank, 'عضو')}"); return

    if cmd_text == "القوانين":
        await event.reply(f"📜 {cfg['rules']}"); return

    if cmd_text == "الرابط" and rank >= 2:
        try:
            invite = await client(ExportChatInviteRequest(chat_id))
            await event.reply(f"🔗 {invite.link}")
        except Exception:
            await event.reply("تحقق من صلاحيات البوت.")
        return

    if cmd_text == "الادمنية" and rank >= 2:
        rows = cur.execute("SELECT user_id, rank_level FROM ranks WHERE chat_id=? AND rank_level>=2", (chat_id,)).fetchall()
        if not rows:
            await event.reply("لا يوجد إداريون مرفوعون في قاعدة البيانات."); return
        lines = ["👮 **إداريو المجموعة:**"] + [f"• [{uid}](tg://user?id={uid}) — {RANK_NAMES.get(lvl, 'ادمن')}" for uid, lvl in rows]
        await event.reply("\n".join(lines)); return

    # ==================== الأقفال والفلترة ====================
    if cmd_text.startswith("قفل ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 1)
            await event.reply(f"تم قفل {item} 🔒")
        return

    if cmd_text.startswith("فتح ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 0)
            await event.reply(f"تم فتح {item} 🔓")
        return

    if cmd_text == "الاعدادات" and rank >= 2:
        locked_list = [k for k, v in ALL_LOCKS.items() if k != "الكل" and get_lock(chat_id, v)]
        await event.reply(
            f"⚙️ **إعدادات المجموعة:**\n"
            f"• حد التحذيرات: {cfg['max_warns']} ({cfg['warn_action']})\n"
            f"• التكرار: {cfg['flood_limit']} رسائل / {cfg['flood_window']}ث\n"
            f"• مكافحة التفليش: {'مفعل' if cfg['anti_nuke'] else 'معطل'}\n"
            f"• وضع الطوارئ: {'مفعل' if cfg['anti_raid'] else 'معطل'}\n"
            f"• الأقفال المفعلة: {', '.join(dict.fromkeys(locked_list)) or 'لا يوجد'}"
        ); return

    if cmd_text.startswith("منع ") and rank >= 3:
        w = cmd_text[4:].strip()
        cur.execute("REPLACE INTO filters (chat_id, word) VALUES (?,?)", (chat_id, w)); db.commit()
        await event.reply(f"تم منع الكلمة: `{w}` 🚫"); return

    if cmd_text.startswith("الغاء منع ") and rank >= 3:
        w = cmd_text[10:].strip()
        cur.execute("DELETE FROM filters WHERE chat_id=? AND word=?", (chat_id, w)); db.commit()
        await event.reply(f"تم إلغاء منع الكلمة: `{w}` ✅"); return

    if cmd_text.startswith("وضع تكرار ") and rank >= 3:
        parts = cmd_text[10:].strip().split()
        if parts and parts[0].isdigit():
            cur.execute("UPDATE groups SET flood_limit=? WHERE chat_id=?", (int(parts[0]), chat_id)); db.commit()
            await event.reply(f"تم ضبط حد التكرار إلى **{parts[0]}** رسائل ✅"); return

    if cmd_text == "تفعيل الطوارئ" and rank >= 4:
        cur.execute("UPDATE groups SET anti_raid=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🚨 تم تفعيل وضع الطوارئ"); return
    if cmd_text == "تعطيل الطوارئ" and rank >= 4:
        cur.execute("UPDATE groups SET anti_raid=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("✅ تم تعطيل وضع الطوارئ"); return

    # ==================== العقوبات والإدارة ====================
    if cmd_text == "كتم الكل" and rank >= 4:
        muted_chat_global = True; await event.reply("🔇 تم كتم الدردشة للجميع"); return
    if cmd_text == "الغاء كتم الكل" and rank >= 4:
        muted_chat_global = False; await event.reply("🔊 تم فتح الدردشة للجميع"); return

    if cmd_text.startswith("حظر") and rank >= 2:
        target = await get_target_user(event, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            try:
                await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                await event.reply(f"تم حظر {mention_user(target)} 🚫")
            except (UserAdminInvalidError, ChatAdminRequiredError):
                await event.reply("لا أستطيع حظر هذا العضو.")
        return

    if cmd_text.startswith("الغاء الحظر") and rank >= 2:
        target = await get_target_user(event, cmd_text[11:])
        if target:
            await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
            await event.reply(f"تم إلغاء حظر {mention_user(target)} ✅")
        return

    if cmd_text.startswith("طرد") and rank >= 2:
        target = await get_target_user(event, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
            await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
            await event.reply(f"تم طرد {mention_user(target)} 👋")
        return

    if cmd_text.startswith("كتم") and rank >= 2:
        target = await get_target_user(event, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id)); db.commit()
            await event.reply(f"تم كتم {mention_user(target)} 🔇")
        return

    if cmd_text.startswith("الغاء الكتم") and rank >= 2:
        target = await get_target_user(event, cmd_text[11:])
        if target:
            cur.execute("DELETE FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, target.id)); db.commit()
            await event.reply(f"تم إلغاء كتم {mention_user(target)} 🔊")
        return

    if cmd_text.startswith("تحذير") and rank >= 2:
        target = await get_target_user(event, cmd_text[5:])
        if target and get_user_rank(chat_id, target) < rank:
            row = cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
            new_c = (row[0] if row else 0) + 1
            limit_w = int(cfg["max_warns"] or 3)
            cur.execute("REPLACE INTO warns (chat_id, user_id, count) VALUES (?,?,?)", (chat_id, target.id, new_c)); db.commit()
            if new_c >= limit_w:
                cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
                if cfg["warn_action"] == "ban":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await event.reply(f"وصل {mention_user(target)} إلى الحد الأقصى للتحذيرات وتم حظره 🚫")
                else:
                    cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id))
                    await event.reply(f"وصل {mention_user(target)} إلى {limit_w}/{limit_w} تحذيرات وتم كتمه 🔇")
                db.commit()
            else:
                await event.reply(f"تحذير {mention_user(target)} ({new_c}/{limit_w}) ⚠️")
        return

    if cmd_text.startswith("مسح التحذيرات") and rank >= 2:
        target = await get_target_user(event, cmd_text[13:])
        if target:
            cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)); db.commit()
            await event.reply(f"تم مسح تحذيرات {mention_user(target)} ✅")
        return

    if cmd_text == "تثبيت" and rank >= 2:
        reply = await event.get_reply_message()
        if reply:
            await client.pin_message(chat_id, reply.id, notify=False)
            await event.reply("تم التثبيت 📌")
        return

    if cmd_text == "الغاء التثبيت" and rank >= 2:
        await client.unpin_message(chat_id)
        await event.reply("تم إلغاء التثبيت ✅"); return

    if cmd_text.startswith("مسح ") and rank >= 2:
        num_s = cmd_text[4:].strip()
        if num_s.isdigit():
            n = min(int(num_s), 100)
            msgs = await client.get_messages(chat_id, limit=n + 1)
            await client.delete_messages(chat_id, [m.id for m in msgs])
        return

    # الرتب
    rank_cmds = {
        "رفع مميز": (1, 2), "تنزيل مميز": (0, 2),
        "رفع ادمن": (2, 3), "تنزيل ادمن": (0, 3),
        "رفع مدير": (3, 4), "تنزيل مدير": (0, 4),
        "رفع منشئ": (4, 5), "تنزيل منشئ": (0, 5),
        "رفع مالك": (5, 6), "تنزيل مالك": (0, 6),
        "رفع مالك اساسي": (6, 7), "تنزيل مالك اساسي": (0, 7),
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl:
            target = await get_target_user(event, cmd_text[len(key):])
            if target:
                set_user_rank(chat_id, target.id, new_lvl)
                act = "رفع" if new_lvl > 0 else "تنزيل"
                await event.reply(f"تم {act} {mention_user(target)} إلى **{RANK_NAMES.get(new_lvl, 'عضو')}** ✅")
            return

    # الترحيب، القوانين، الملاحظات، الردود، الاختصارات
    if cmd_text.startswith("ضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[9:].strip(), chat_id)); db.commit()
        await event.reply("تم حفظ الترحيب ✅"); return
    if cmd_text.startswith("ضع قوانين ") and rank >= 3:
        cur.execute("UPDATE groups SET rules=? WHERE chat_id=?", (cmd_text[10:].strip(), chat_id)); db.commit()
        await event.reply("تم حفظ القوانين ✅"); return
    if cmd_text.startswith("اضف رد ") and rank >= 3 and "|" in cmd_text:
        trig, resp = cmd_text[7:].strip().split("|", 1)
        cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig.strip(), resp.strip())); db.commit()
        await event.reply(f"تم إضافة الرد: **{trig.strip()}** ✅"); return
    if cmd_text.startswith("حذف رد ") and rank >= 3:
        trig = cmd_text[7:].strip()
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, trig)); db.commit()
        await event.reply(f"تم حذف الرد: **{trig}** 🗑️"); return
    if (cmd_text.startswith("اضف اختصار ") or cmd_text.startswith("اضف امر ")) and rank >= 3 and "=" in cmd_text:
        raw_part = cmd_text.split(" ", 2)[2].strip()
        short_c, full_c = raw_part.split("=", 1)
        short_c, full_c = short_c.strip(), full_c.strip()
        cur.execute("REPLACE INTO aliases (chat_id, short_cmd, full_cmd) VALUES (?,?,?)", (chat_id, short_c, full_c)); db.commit()
        await event.reply(f"تم حفظ الاختصار `{short_c}` -> `{full_c}` ✅"); return
    if cmd_text.startswith("حذف اختصار ") and rank >= 3:
        short_c = cmd_text[12:].strip()
        cur.execute("DELETE FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, short_c)); db.commit()
        await event.reply(f"تم حذف الاختصار `{short_c}` 🗑️"); return
    if cmd_text.startswith("حفظ ملاحظة ") and rank >= 2 and "|" in cmd_text:
        n_name, n_txt = cmd_text[12:].strip().split("|", 1)
        cur.execute("REPLACE INTO notes (chat_id, name, content) VALUES (?,?,?)", (chat_id, n_name.strip(), n_txt.strip())); db.commit()
        await event.reply(f"تم حفظ الملاحظة **{n_name.strip()}** 📝"); return
    if cmd_text.startswith("ملاحظة "):
        n_name = cmd_text[7:].strip()
        row = cur.execute("SELECT content FROM notes WHERE chat_id=? AND name=?", (chat_id, n_name)).fetchone()
        if row:
            await event.reply(f"📝 {row[0]}"); return

    # ==================== أوامر المطور الأساسي ====================
    if is_dev(sender):
        if cmd_text == "الاحصائيات":
            g_cnt = cur.execute("SELECT COUNT(*) FROM groups WHERE active=1 AND banned_group=0").fetchone()[0]
            r_cnt = cur.execute("SELECT COUNT(*) FROM ranks").fetchone()[0]
            gb_cnt = cur.execute("SELECT COUNT(*) FROM global_bans").fetchone()[0]
            await event.reply(f"• المجموعات: {g_cnt}\n• الرتب: {r_cnt}\n• المحظورين عام: {gb_cnt}\n{DEV_TAG}"); return

        if cmd_text == "قائمة المحظورين عام":
            rows = cur.execute("SELECT user_id, reason FROM global_bans").fetchall()
            if not rows:
                await event.reply("لا يوجد محظورون عام حالياً."); return
            lines = ["⛔ **المحظورون عام:**"] + [f"• `{uid}` — {r}" for uid, r in rows]
            await event.reply("\n".join(lines)); return

        if cmd_text == "تصفير النقاط":
            cur.execute("UPDATE user_stats SET points=0 WHERE chat_id=?", (chat_id,)); db.commit()
            await event.reply("🔄 تم تصفير نقاط المجموعة."); return

        if cmd_text == "اعادة تشغيل":
            await event.reply("♻️ جاري إعادة تشغيل البوت...")
            os.execv(sys.executable, [sys.executable] + sys.argv)

        if cmd_text.startswith("اذاعة ") and len(cmd_text) > 6:
            groups = cur.execute("SELECT chat_id FROM groups WHERE active=1 AND banned_group=0").fetchall()
            sent = 0
            for (gid,) in groups:
                try:
                    await client.send_message(gid, cmd_text[6:].strip())
                    sent += 1
                    await asyncio.sleep(0.3)
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds)
                except Exception:
                    pass
            await event.reply(f"تمت الإذاعة إلى **{sent}** مجموعة 📢"); return

        if cmd_text.startswith("اضف رد عام ") and "|" in cmd_text:
            trig, resp = cmd_text[11:].strip().split("|", 1)
            cur.execute("REPLACE INTO global_replies (trigger, response) VALUES (?,?)", (trig.strip(), resp.strip())); db.commit()
            await event.reply(f"تم إضافة رد عام: **{trig.strip()}** 🌐"); return

        if cmd_text.startswith("حظر عام"):
            target = await get_target_user(event, cmd_text[8:])
            if target:
                cur.execute("REPLACE INTO global_bans (user_id, reason) VALUES (?,?)", (target.id, "مطور")); db.commit()
                await event.reply(f"⛔ تم حظر {mention_user(target)} عاماً."); return

        if cmd_text.startswith("الغاء حظر عام"):
            target = await get_target_user(event, cmd_text[14:])
            if target:
                cur.execute("DELETE FROM global_bans WHERE user_id=?", (target.id,)); db.commit()
                await event.reply(f"✅ تم فك الحظر العام عن {mention_user(target)}."); return

        if cmd_text == "حظر المجموعة":
            cur.execute("UPDATE groups SET banned_group=1 WHERE chat_id=?", (chat_id,)); db.commit()
            await event.reply("🚫 تم حظر المجموعة من استخدام البوت."); return

        if cmd_text == "الغاء حظر المجموعة":
            cur.execute("UPDATE groups SET banned_group=0, active=1 WHERE chat_id=?", (chat_id,)); db.commit()
            await event.reply("✅ تم فك الحظر عن المجموعة."); return

        if cmd_text == "نسخة احتياطية":
            data = {
                "groups": cur.execute("SELECT * FROM groups").fetchall(),
                "ranks": cur.execute("SELECT * FROM ranks").fetchall(),
                "replies": cur.execute("SELECT * FROM replies").fetchall(),
                "global_bans": cur.execute("SELECT * FROM global_bans").fetchall(),
            }
            buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
            buf.name = "birhm_backup.json"
            await event.reply("📦 نسخة احتياطية لقاعدة البيانات:", file=buf); return

    # الردود الخاصة والعامة
    if replies_enabled[chat_id]:
        reply_row = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
        if reply_row:
            await event.reply(reply_row[0]); return
        g_reply_row = cur.execute("SELECT response FROM global_replies WHERE trigger=?", (raw_text,)).fetchone()
        if g_reply_row:
            await event.reply(g_reply_row[0])


# ------------------------------------------------------------------------------
# أزرار الكولباك والهمسة وتغيير الأيدي
# ------------------------------------------------------------------------------
@client.on(events.CallbackQuery)
async def callbacks(event):
    data = event.data.decode("utf-8", errors="ignore")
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
            cur.execute("UPDATE id_templates SET template_idx=? WHERE chat_id=?", (sess["idx"], cid))
            db.commit()
            rk = get_user_rank(cid, sender_obj)
            preview = render_id_card(cid, sender_obj, RANK_NAMES.get(rk, "عضو"), 3, 0, 100, 0, 0, 6)
            await event.edit(
                f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender_obj)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}",
                buttons=id_wizard_buttons(skey),
            )
            return
        if action == "ok":
            cur.execute("UPDATE id_templates SET template_idx=?, custom_template='' WHERE chat_id=?", (sess["idx"], cid))
            db.commit()
            pending_id_wizard.pop(skey, None)
            await event.edit("✅ تم تعيين كليشة الأيدي بنجاح.")
            return
        if action == "cancel":
            pending_id_wizard.pop(skey, None)
            await event.edit("❌ تم إلغاء تغيير الأيدي.")
            return

    if data.startswith("whisper:"):
        wid = data.split(":", 1)[1]
        item = active_whispers.get(wid)
        if not item:
            await event.answer("انتهت صلاحية الهمسة.", alert=True); return
        from_id, to_id, txt_w = item
        if event.sender_id in (from_id, to_id):
            await event.answer(f"💌 {txt_w}", alert=True)
        else:
            await event.answer("هذه الهمسة ليست لك!", alert=True)
        return

    mapping = {
        "help_locks": "🔒 `قفل/فتح` (الروابط، المعرفات، التاج، التوجيه، الصور، الفيديو، الملصقات، التكرار، البوتات، الانجليزية، العربية، الكل) + `منع` / `الغاء منع`",
        "help_admin": "🛠️ `حظر`، `الغاء الحظر`، `طرد`، `كتم`، `الغاء الكتم`، `تحذير`، `مسح التحذيرات`، `تثبيت`، `مسح`، `كتم الكل`، `تفعيل الطوارئ`، `تصفية`",
        "help_ranks": "👑 `رفع/تنزيل` (مميز، ادمن، مدير، منشئ، مالك، مالك اساسي) + `الادمنية`",
        "help_games": "🎮 `كت تويت`، `صراحة`، `عقاب`، `لو خيروك`، `حزورة`، `اعلام`، `امثال`، `نكتة`، `تسريع`، `راتب`، `تحويل`، `زواج`، `طلاق`، `همسة`",
        "help_dev": "⚡ `الاحصائيات`، `اذاعة`، `اضف رد عام`، `حظر عام`، `الغاء حظر عام`، `قائمة المحظورين عام`، `حظر المجموعة`، `تصفير النقاط`، `اعادة تشغيل`، `نسخة احتياطية`",
        "help_aliases": "⚡ `تف`، `تع`، `ح`، `ط`، `ك`، `ق`، `ف`، `id`، `ر`، `م` (غياب) + `اضف امر قصير=كامل` / `حذف اختصار`",
    }
    if data in mapping:
        await event.edit(mapping[data], buttons=help_buttons())


async def main():
    threading.Thread(target=run_flask, daemon=True).start()
    if USE_USER_SESSION and SESSION:
        await client.start()
    else:
        await client.start(bot_token=BOT_TOKEN)
    me = await client.get_me()
    print(f"Bot running -> {me.username or me.first_name}")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
