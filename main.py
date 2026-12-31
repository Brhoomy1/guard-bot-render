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
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SESSION = os.getenv("SESSION", "")
DEV_USERNAME = os.getenv("DEV_USERNAME", "C5_SC").lstrip("@")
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
client = TelegramClient(
    StringSession(SESSION if (USE_USER_SESSION and SESSION) else ""),
    API_ID,
    API_HASH,
)

# ------------------------------------------------------------------------------
# قاعدة البيانات (SQLite)
# ------------------------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", "birhm_full.db")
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
            welcome TEXT DEFAULT 'أهلاً بك يا {name} في مجموعة {title} 🌹',
            rules TEXT DEFAULT 'يرجى الالتزام بقوانين المجموعة واحترام الجميع.',
            max_warns INTEGER DEFAULT 3,
            warn_action TEXT DEFAULT 'mute',
            id_photo INTEGER DEFAULT 1,
            replies_enabled INTEGER DEFAULT 1,
            anti_raid INTEGER DEFAULT 0,
            anti_nuke INTEGER DEFAULT 1,
            flood_limit INTEGER DEFAULT 4,
            flood_window REAL DEFAULT 3.0,
            banned_group INTEGER DEFAULT 0,
            tag_name TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS locks (
            chat_id INTEGER, lock_type TEXT, status INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, lock_type)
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
# الثوابت والقوالب
# ------------------------------------------------------------------------------
RANK_NAMES = {
    0: "العضو",
    1: "المميز",
    2: "الادمن",
    3: "المدير",
    4: "المنشئ",
    5: "المنشئ الاساسي",
    6: "المالك",
    7: "المطور",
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

# الاختصارات المطلوبة تحديداً + اختصارات الحماية الأساسية
DEFAULT_ALIASES = {
    "م": "رفع مميز",
    "اد": "رفع ادمن",
    "مد": "رفع مدير",
    "من": "رفع منشئ",
    "اس": "رفع منشئ اساسي",
    "مط": "رفع مطور",
    "تف": "تفعيل", "تع": "تعطيل",
    "ح": "حظر", "غح": "الغاء الحظر", "فح": "الغاء الحظر",
    "ط": "طرد", "ك": "كتم", "غك": "الغاء الكتم", "فك": "الغاء الكتم",
    "تق": "تقييد", "غتق": "الغاء التقييد",
    "انذار": "تحذير", "محذ": "مسح التحذيرات",
    "ت": "تثبيت", "غت": "الغاء التثبيت",
    "مس": "مسح",
    "ق": "قفل", "ف": "فتح",
    "id": "ايدي", "ايدي": "ايدي", "كش": "كشف",
    "ر": "الرابط", "قو": "القوانين",
    "اذ": "اذاعة", "احص": "الاحصائيات",
    "كت": "كت تويت", "اسرع": "تسريع", "أسرع": "تسريع",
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
    "شنو أكثر شي يخليك ترتاح نفسياً؟", "لو رجع بيك الزمن 5 سنين، شنو أول شي تغيره؟",
    "آخر مرة ضحكت بيها من گلبك شوكت؟", "أكبر غلطة سويتها بحياتك وتعلمت منها؟",
    "منو الشخص اللي ما تكدر تستغني عنه يوم واحد؟", "شنو أكثر صفة تكرهها بالناس؟",
    "لو تربح مليار دينار هسه، شنو أول شي تشتريه؟", "تفضل الصراحة الجارحة لو المجاملة؟",
]
SARAHA_LIST = [
    "بصراحة، تغار من أحد بالكروب؟", "بصراحة، كم مرة حبيت حب حقيقي؟",
    "بصراحة، جذبت على أهلك هذا الأسبوع؟", "بصراحة، لو خيروك بين الفلوس والحب شتختار؟",
    "بصراحة، عندك سر ما يعرفه غيرك؟", "بصراحة، منو أول شخص تفكر بيه قبل ما تنام؟",
]
EQAB_LIST = [
    "دز رسالة لآخر شخص بالخاص گله (مشتاقلك).", "اكتب اسمك بالمقلوب 3 مرات بالكروب.",
    "اعترف بشي سويته بالطفولة.", "گول نكتة عراقية قوية هسه.",
    "دز إيموجي عشوائي 10 مرات.",
]
LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
    "لو خيروك: تسافر لأي دولة مجاناً لو تاخذ أحدث سيارة؟",
    "لو خيروك: تقرأ أفكار الناس لو تعرف المستقبل؟",
]
RIDDLES = [
    ("شيء يمشي بلا رجلين ويبكي بلا عينين، شنو هو؟", "الغيم"),
    ("مدينة عراقية يُلقبها أهلها بالفيحاء، شنو هي؟", "البصرة"),
    ("نهر يلتقي بدجلة في القرنة، شنو اسمه؟", "الفرات"),
    ("شيء كلما زاد نقص، شنو هو؟", "العمر"),
]
PROVERBS = ["اللي ما يعرف للصگر يشويه.", "باب النجار مخلّع.", "على گد لحافك مد رجليك."]
JOKES = [
    "مرة واحد راح للدكتور گله دكتور أنسى بسرعة، گله من شوكت؟ گله منو أنت؟ 😂",
    "محشش سألوه شنو أكثر شي تحبه بالشتاء؟ گال الصوبة لأنها دافية وماتحجي! 😅",
]
FLAGS_QUIZ = [("🇮🇶", "العراق"), ("🇪🇬", "مصر"), ("🇸🇦", "السعودية"), ("🇯🇴", "الأردن"), ("🇹🇷", "تركيا")]
FAST_WORDS = ["بغداد", "العراق", "برمجة", "تيليكرام", "دجلة", "الفرات", "بصرة", "موصل", "كربلاء", "نجف"]
FUN_RANKS = ["خبل", "ذكي", "ملك", "امير", "أمير", "اميره", "أميرة", "اسد", "أسد", "ذيب", "حلو", "حلوه", "اسطورة", "فخر"]

active_fast_game = {}
active_riddle_game = {}
active_flag_game = {}
active_whispers = {}
pending_id_wizard = {}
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
        INSERT INTO user_stats (chat_id, user_id, messages, points, coins, last_daily)
        VALUES (?,?,?,?,?,0)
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
    tpl_row = get_id_template(chat_id)
    custom = (tpl_row["custom_template"] or "").strip()
    tpl = custom if custom else ID_TEMPLATES[tpl_row["template_idx"] % len(ID_TEMPLATES)]
    cfg = get_group_cfg(chat_id)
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
        "#Description": SOURCE_NAME,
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


def resolve_alias(chat_id: int, text: str) -> str:
    clean = normalize_text(text)
    if not clean:
        return ""
    exact = cur.execute("SELECT full_cmd FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, clean)).fetchone()
    if exact:
        return exact["full_cmd"]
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


def help_buttons():
    return [
        [Button.url(DEV_TAG, f"https://t.me/{DEV_USERNAME}")],
        [Button.inline("• الحماية •", b"help_locks"), Button.inline("• الإدارة •", b"help_admin")],
        [Button.inline("• الرتب •", b"help_ranks"), Button.inline("• الألعاب •", b"help_games")],
        [Button.inline("• المطور •", b"help_dev"), Button.inline("• الاختصارات •", b"help_aliases")],
    ]


# ------------------------------------------------------------------------------
# الخاص: قائمة التحديثات للمطور الأساسي @C5_SC
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def start_private(event):
    txt = (event.raw_text or "").strip()
    clean = normalize_text(txt)
    sender = await event.get_sender()

    if clean in ("/start", "start"):
        await event.reply(
            f"**{SOURCE_NAME}**\n{DEV_TAG}\n\nأضفني إلى مجموعتك وارفعني أدمن ثم أرسل: `تفعيل`",
            buttons=help_buttons(),
        )
        return

    if not sender or not is_dev(sender):
        return

    if clean in ("التحديثات", "تحديثات", "قائمة التحديثات"):
        rows = cur.execute("SELECT name, kind, active FROM updates_log ORDER BY created_at DESC").fetchall()
        if not rows:
            await event.reply(
                "📋 **قائمة التحديثات فارغة حالياً.**\n\n"
                "أوامر الإضافة من الخاص:\n"
                "• `اضف تحديث الاسم | alias | م2=رفع مميز`\n"
                "• `اضف تحديث الاسم | reply | سلام=وعليكم السلام`\n"
                "• `اضف تحديث الاسم | code | <كود بايثون>`\n"
                "• `تطبيق تحديث الاسم` | `حذف تحديث الاسم` | `تصدير التحديثات`"
            )
            return
        lines = [f"• `{r['name']}` ({r['kind']}) — {'مفعل' if r['active'] else 'معطل'}" for r in rows]
        await event.reply("📋 **قائمة التحديثات:**\n" + "\n".join(lines))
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
        cur.execute(
            "REPLACE INTO updates_log (name, kind, payload, active, created_at) VALUES (?,?,?,1,?)",
            (name, kind, payload, time.time()),
        )
        db.commit()
        apply_saved_updates()
        await event.reply(f"✅ تم حفظ وتطبيق التحديث `{name}` ({kind})")
        return

    if clean.startswith("تطبيق تحديث "):
        name = clean[len("تطبيق تحديث "):].strip()
        row = cur.execute("SELECT name, kind, payload FROM updates_log WHERE name=?", (name,)).fetchone()
        if not row:
            # دعم إرسال كود مباشر بعد الأمر
            if event.file and event.file.name and event.file.name.endswith((".py", ".txt")):
                data = await event.download_media(bytes)
                code_str = data.decode("utf-8", errors="ignore")
                cur.execute(
                    "REPLACE INTO updates_log (name, kind, payload, active, created_at) VALUES (?,?,?,1,?)",
                    (name, "code", code_str, time.time()),
                )
                db.commit()
                apply_saved_updates()
                await event.reply(f"✅ تم حفظ وتطبيق تحديث الملف `{name}`")
                return
            await event.reply("❌ لم يتم العثور على تحديث بهذا الاسم.")
            return
        cur.execute("UPDATE updates_log SET active=1 WHERE name=?", (name,))
        db.commit()
        apply_saved_updates()
        await event.reply(f"✅ تم تفعيل وتطبيق التحديث `{name}`")
        return

    if clean.startswith("حذف تحديث "):
        name = clean[len("حذف تحديث "):].strip()
        cur.execute("DELETE FROM updates_log WHERE name=?", (name,))
        db.commit()
        await event.reply(f"🗑️ تم حذف التحديث `{name}`")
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

    checks = [
        get_lock(chat_id, "chat"),
        get_lock(chat_id, "forward") and msg.fwd_from,
        get_lock(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", raw_text, re.I),
        get_lock(chat_id, "usernames") and "@" in raw_text,
        get_lock(chat_id, "mention") and msg.mentioned,
        get_lock(chat_id, "photo") and msg.photo,
        get_lock(chat_id, "video") and msg.video,
        get_lock(chat_id, "voice") and msg.voice,
        get_lock(chat_id, "audio") and msg.audio,
        get_lock(chat_id, "sticker") and msg.sticker,
        get_lock(chat_id, "animation") and msg.gif,
        get_lock(chat_id, "document") and msg.document,
        get_lock(chat_id, "contact") and msg.contact,
        get_lock(chat_id, "location") and msg.geo,
        get_lock(chat_id, "poll") and msg.poll,
        get_lock(chat_id, "english") and re.search(r"[A-Za-z]{4,}", raw_text),
        get_lock(chat_id, "arabic") and re.search(r"[\u0600-\u06FF]{4,}", raw_text),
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
            await event.reply(f"تم التفعيل ✅\n**{SOURCE_NAME}**\n{DEV_TAG}")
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

    # إجابات الألعاب النشطة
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

    # القوائم
    if cmd_text in ("الاوامر", "الأوامر", "مساعدة", "اوامر", "ترتيب الأوامر", "قائمة الاختصارات"):
        await event.reply(
            f"**{SOURCE_NAME}**\n{DEV_TAG}\n\n"
            "• الرتب: `م` (مميز)، `اد` (ادمن)، `مد` (مدير)، `من` (منشئ)، `اس` (منشئ اساسي)، `مط` (مطور)\n"
            "• الحماية: `قفل/فتح`، `منع`، `الغاء منع`، `قائمة الممنوعات`، `تفعيل الطوارئ`\n"
            "• الإدارة: `حظر`، `طرد`، `كتم`، `تقييد`، `تحذير`، `تثبيت`، `مس`، `تصفية`، `كتم الكل`\n"
            "• الأيدي: `ايدي`، `تغيير الايدي`، `تفعيل الايدي بالصوره`، `تعطيل الايدي بالصوره`\n"
            "• التحديثات (من الخاص لـ @C5_SC): `التحديثات`، `اضف تحديث`، `تطبيق تحديث`",
            buttons=help_buttons(),
        ); return

    if cmd_text == "الاختصارات":
        base = "\n".join(f"• `{k}` -> `{v}`" for k, v in DEFAULT_ALIASES.items())
        rows = cur.execute("SELECT short_cmd, full_cmd FROM aliases WHERE chat_id=?", (chat_id,)).fetchall()
        custom = "\n".join(f"• `{r['short_cmd']}` -> `{r['full_cmd']}`" for r in rows)
        await event.reply(f"⚡ **الاختصارات:**\n{base}" + (f"\n\n**مخصصة:**\n{custom}" if custom else "")); return

    if cmd_text in ("الالعاب", "الألعاب", "العاب", "التسلية", "تسليه"):
        await event.reply(
            "🎮 **الألعاب والتسلية:**\n"
            "`كت تويت` | `صراحة` | `عقاب` | `لو خيروك` | `حزورة` | `اعلام` | `امثال` | `نكتة`\n"
            "`تسريع` | `نقاطي` | `المتصدرين` | `راتب` | `تحويل` | `زواج` | `طلاق` | `همسة` | `مساهمة`"
        ); return

    simple_replies = {
        "كت تويت": f"💬 {random.choice(KAT_TWEET)}",
        "صراحة": f"🔥 {random.choice(SARAHA_LIST)}", "صراحه": f"🔥 {random.choice(SARAHA_LIST)}",
        "عقاب": f"😈 {random.choice(EQAB_LIST)}",
        "لو خيروك": f"🤔 {random.choice(LO_KHAYAROK)}",
        "امثال": f"📜 {random.choice(PROVERBS)}", "أمثال": f"📜 {random.choice(PROVERBS)}",
        "نكتة": f"😂 {random.choice(JOKES)}", "نكته": f"😂 {random.choice(JOKES)}",
        "معلومة": f"💡 {random.choice(KAT_TWEET)}",
        "حظي": f"🍀 حظك اليوم: **{random.randint(1, 100)}%**",
        "سمايلات": "🌹🔥⚡👑💎🎯🏆🛡️✨🎉❤️",
        "تغيير": f"🔄 الاسم: **{sender.first_name or ''}** | اليوزر: @{sender.username or 'لا يوجد'}",
    }
    if cmd_text in simple_replies:
        await event.reply(simple_replies[cmd_text]); return

    if cmd_text in ("حزورة", "لغز"):
        q, a = random.choice(RIDDLES); active_riddle_game[chat_id] = a
        await event.reply(f"🧩 **حزورة:** {q}"); return
    if cmd_text in ("اعلام", "أعلام", "علم"):
        flag, country = random.choice(FLAGS_QUIZ); active_flag_game[chat_id] = country
        await event.reply(f"🏴 هذا علم أي دولة؟ {flag}"); return
    if cmd_text == "تسريع":
        word = random.choice(FAST_WORDS); active_fast_game[chat_id] = word
        await event.reply(f"⚡ أسرع واحد يكتب: `{word}`"); return

    if cmd_text in ("نقاطي", "نقاط", "رصيدي", "مساهمة", "مساهمه", "تفاعل"):
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        m, p, c = (row["messages"], row["points"], row["coins"]) if row else (0, 0, 100)
        await event.reply(f"🏅 {mention_user(sender)}\n• الرسائل: **{m}**\n• النقاط: **{p}**\n• العملات: **{c}**"); return

    if cmd_text in ("المتصدرين", "توب"):
        rows = cur.execute("SELECT user_id, points FROM user_stats WHERE chat_id=? AND points>0 ORDER BY points DESC LIMIT 10", (chat_id,)).fetchall()
        if not rows:
            await event.reply("لا توجد نقاط مسجلة بعد."); return
        await event.reply("🏆 **المتصدرين:**\n" + "\n".join(f"{i}. [{r['user_id']}](tg://user?id={r['user_id']}) — **{r['points']}**" for i, r in enumerate(rows, 1))); return

    if cmd_text == "راتب":
        row = cur.execute("SELECT last_daily FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        now = time.time()
        if row and now - row["last_daily"] < 86400:
            await event.reply(f"⏳ استلمت راتبك، ارجع بعد **{int((86400 - (now - row['last_daily'])) // 3600)}** ساعة."); return
        bonus = random.randint(50, 150)
        cur.execute("UPDATE user_stats SET coins=coins+?, last_daily=? WHERE chat_id=? AND user_id=?", (bonus, now, chat_id, sender.id)); db.commit()
        await event.reply(f"💰 استلمت راتبك اليومي: **+{bonus}** عملة"); return

    if cmd_text.startswith("تحويل "):
        amt_s = cmd_text[6:].strip()
        reply = await event.get_reply_message()
        if amt_s.isdigit() and reply and reply.sender_id and reply.sender_id != sender.id:
            amt = int(amt_s)
            row = cur.execute("SELECT coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
            if not row or row["coins"] < amt:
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
            await event.reply(f"✨ {label} لـ {mention_user(target)}: **{random.randint(1, 100)}%**"); return

    if cmd_text == "زواج":
        reply = await event.get_reply_message()
        if reply and reply.sender_id and reply.sender_id != sender.id:
            partner = await client.get_entity(reply.sender_id)
            cur.execute("REPLACE INTO marriages (chat_id, user1, user2) VALUES (?,?,?)", (chat_id, sender.id, partner.id)); db.commit()
            await event.reply(f"💍 تم عقد قران {mention_user(sender)} على {mention_user(partner)}")
        return
    if cmd_text == "زوجتي":
        row = cur.execute("SELECT user2 FROM marriages WHERE chat_id=? AND user1=?", (chat_id, sender.id)).fetchone()
        await event.reply(f"💍 زوجتك/شريكك: [{row['user2']}](tg://user?id={row['user2']})" if row else "أنت أعزب حالياً."); return
    if cmd_text == "طلاق":
        cur.execute("DELETE FROM marriages WHERE chat_id=? AND (user1=? OR user2=?)", (chat_id, sender.id, sender.id)); db.commit()
        await event.reply(f"💔 تم الطلاق لـ {mention_user(sender)}"); return

    if cmd_text.startswith("همسة "):
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            target = await client.get_entity(reply.sender_id)
            wid = f"{chat_id}_{event.id}"
            active_whispers[wid] = (sender.id, target.id, cmd_text[5:].strip())
            await event.reply(f"💌 همسة إلى {mention_user(target)} من {mention_user(sender)}", buttons=[[Button.inline("🔒 عرض الهمسة", f"whisper:{wid}".encode())]])
            try: await event.delete()
            except Exception: pass
        return

    if cmd_text.startswith("رفع ") and cmd_text[4:].strip() in FUN_RANKS:
        title = cmd_text[4:].strip()
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            target = await client.get_entity(reply.sender_id)
            cur.execute("REPLACE INTO fun_titles (chat_id, user_id, title) VALUES (?,?,?)", (chat_id, target.id, title)); db.commit()
            await event.reply(f"تم رفع {mention_user(target)} إلى **{title}**"); return

    if cmd_text.startswith("م ") or cmd_text == "م":
        # إذا كان هناك رد على عضو واستُخدمت "م" كاختصار لرفع مميز تُعالج في قسم الرتب أدناه
        reply = await event.get_reply_message()
        if not reply:
            pending_afk[sender.id] = cmd_text[1:].strip() or "مشغول"
            await event.reply(f"💤 تم تفعيل وضع الغياب لـ {mention_user(sender)} ({pending_afk[sender.id]})"); return

    # الأيدي وتغيير الايدي (صورة خاصة بكل عضو تتغير حسب العضو)
    if cmd_text in ("ايدي", "آيدي", "معلوماتي") or cmd_text.startswith("ايدي "):
        target = await get_target_user(event, cmd_text[4:] if cmd_text.startswith("ايدي ") else "") or sender
        t_rank = get_user_rank(chat_id, target)
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        cnt, pts, coins = (row["messages"], row["points"], row["coins"]) if row else (0, 0, 100)
        ed = cur.execute("SELECT edits FROM user_edits WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        inv = cur.execute("SELECT invited FROM group_invites WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
        photos = []
        try:
            photos = await client.get_profile_photos(target.id, limit=10)
        except Exception:
            pass
        caption = render_id_card(
            chat_id, target, RANK_NAMES.get(t_rank, "العضو"),
            cnt, pts, coins, ed["edits"] if ed else 0, inv["invited"] if inv else 0, len(photos),
        )
        tpl_row = get_id_template(chat_id)
        id_btn = [[Button.url("oLeVer*", f"https://t.me/{DEV_USERNAME}")]]
        if cfg["id_photo"] == 1 and tpl_row["show_photo"] == 1:
            try:
                if photos:
                    buf = io.BytesIO()
                    await client.download_media(photos[0], file=buf); buf.seek(0)
                    await event.reply(caption, file=buf, buttons=id_btn); return
                if tpl_row["banner_url"]:
                    await event.reply(caption, file=tpl_row["banner_url"], buttons=id_btn); return
            except Exception:
                pass
        await event.reply(caption, buttons=id_btn); return

    if cmd_text == "تغيير الايدي" and rank >= 2:
        tpl_row = get_id_template(chat_id)
        skey = f"{chat_id}_{sender.id}_{event.id}"
        pending_id_wizard[skey] = {"chat_id": chat_id, "owner_id": sender.id, "idx": tpl_row["template_idx"]}
        preview = render_id_card(chat_id, sender, RANK_NAMES.get(rank, "العضو"), 5, 0, 100, 0, 0, 6)
        await event.reply(f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}", buttons=id_wizard_buttons(skey)); return

    if cmd_text.startswith("وضع كليشة الايدي ") and rank >= 3:
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET custom_template=? WHERE chat_id=?", (cmd_text[17:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ كليشة الأيدي المخصصة."); return

    if cmd_text.startswith("وضع صورة الايدي ") and rank >= 3:
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET banner_url=?, show_photo=1 WHERE chat_id=?", (cmd_text[16:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم تعيين صورة/بنر الأيدي."); return

    if cmd_text == "تفعيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تفعيل صورة الأيدي ✅"); return
    if cmd_text == "تعطيل الايدي بالصوره" and rank >= 3:
        cur.execute("UPDATE groups SET id_photo=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("تم تعطيل صورة الأيدي ⛔"); return

    # إعدادات الترحيب والقوانين
    if cmd_text == "تفعيل الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome_enabled=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("✅ تم تفعيل الترحيب."); return
    if cmd_text == "تعطيل الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome_enabled=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("⛔ تم تعطيل الترحيب."); return
    if cmd_text.startswith("وضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[11:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ رسالة الترحيب."); return
    if cmd_text.startswith("وضع قوانين ") and rank >= 3:
        cur.execute("UPDATE groups SET rules=? WHERE chat_id=?", (cmd_text[11:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ قوانين المجموعة."); return

    # النداء / تاك
    if cmd_text in ("النداء", "تاك") and rank >= 2:
        mentions = []
        async for p in client.iter_participants(chat_id, limit=25):
            if not getattr(p, "bot", False) and not getattr(p, "deleted", False):
                mentions.append(mention_user(p))
        if mentions:
            await event.reply("📣 **نداء الأعضاء:**\n" + " ".join(mentions))
        return

    # إدارة وقوائم
    if cmd_text == "معلومات المجموعة" and rank >= 2:
        try:
            full = await client(GetFullChannelRequest(chat_id))
            await event.reply(f"ℹ️ {getattr(chat, 'title', '')} | `{chat_id}` | أعضاء: {getattr(full.full_chat, 'participants_count', 0)}")
        except Exception:
            await event.reply(f"ℹ️ {getattr(chat, 'title', '')} | `{chat_id}`")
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
        await event.reply("🚫 **الممنوعات:** " + ("، ".join(r["word"] for r in rows) if rows else "لا يوجد")); return

    if cmd_text == "قائمة المكتومين" and rank >= 2:
        rows = cur.execute("SELECT user_id FROM muted_users WHERE chat_id=?", (chat_id,)).fetchall()
        await event.reply("🔇 **المكتومون:**\n" + "\n".join(f"• [{r['user_id']}](tg://user?id={r['user_id']})" for r in rows) if rows else "لا يوجد مكتومون."); return

    if cmd_text == "تفعيل الردود" and rank >= 3:
        cur.execute("UPDATE groups SET replies_enabled=1 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("✅ تم تفعيل الردود."); return
    if cmd_text == "تعطيل الردود" and rank >= 3:
        cur.execute("UPDATE groups SET replies_enabled=0 WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("⛔ تم تعطيل الردود."); return

    if cmd_text == "رتبتي":
        await event.reply(f"رتبتك: **{RANK_NAMES.get(rank, 'العضو')}**"); return
    if cmd_text.startswith("كشف"):
        target = await get_target_user(event, cmd_text.replace("كشف", "", 1)) or sender
        await event.reply(f"• الاسم: {mention_user(target)}\n• الآيدي: `{target.id}`\n• الرتبة: {RANK_NAMES.get(get_user_rank(chat_id, target), 'العضو')}"); return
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
        await event.reply("👮 **الإداريون:**\n" + "\n".join(f"• [{r['user_id']}](tg://user?id={r['user_id']}) — {RANK_NAMES.get(r['rank_level'], 'الادمن')}" for r in rows) if rows else "لا يوجد إداريون."); return

    # الأقفال والفلترة
    if cmd_text.startswith("قفل ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 1); await event.reply(f"تم قفل {item} 🔒")
        return
    if cmd_text.startswith("فتح ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 0); await event.reply(f"تم فتح {item} 🔓")
        return
    if cmd_text.startswith("منع ") and rank >= 3:
        cur.execute("REPLACE INTO filters (chat_id, word) VALUES (?,?)", (chat_id, cmd_text[4:].strip())); db.commit()
        await event.reply("تم منع الكلمة 🚫"); return
    if cmd_text.startswith("الغاء منع ") and rank >= 3:
        cur.execute("DELETE FROM filters WHERE chat_id=? AND word=?", (chat_id, cmd_text[10:].strip())); db.commit()
        await event.reply("تم إلغاء المنع ✅"); return
    if cmd_text in ("تفعيل الطوارئ", "تعطيل الطوارئ") and rank >= 4:
        val = 1 if cmd_text.startswith("تفعيل") else 0
        cur.execute("UPDATE groups SET anti_raid=? WHERE chat_id=?", (val, chat_id)); db.commit()
        await event.reply("🚨 تم التفعيل" if val else "✅ تم التعطيل"); return

    # العقوبات
    if cmd_text == "كتم الكل" and rank >= 4:
        muted_chat_global = True; await event.reply("🔇 تم كتم الدردشة للجميع"); return
    if cmd_text == "الغاء كتم الكل" and rank >= 4:
        muted_chat_global = False; await event.reply("🔊 تم فتح الدردشة للجميع"); return

    for prefix, action in [
        ("الغاء الحظر", "unban"), ("الغاء الكتم", "unmute"),
        ("الغاء التقييد", "unrestrict"), ("تقييد", "restrict"),
        ("حظر", "ban"), ("طرد", "kick"), ("كتم", "mute"),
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

    if cmd_text.startswith("تحذير") and rank >= 2:
        target = await get_target_user(event, cmd_text[5:])
        if target and get_user_rank(chat_id, target) < rank:
            row = cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
            new_c = (row["count"] if row else 0) + 1
            limit_w = int(cfg["max_warns"] or 3)
            if new_c >= limit_w:
                cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
                cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id)); db.commit()
                await event.reply(f"وصل {mention_user(target)} إلى {limit_w}/{limit_w} تحذيرات وتم كتمه 🔇")
            else:
                cur.execute("REPLACE INTO warns (chat_id, user_id, count) VALUES (?,?,?)", (chat_id, target.id, new_c)); db.commit()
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
            await client.pin_message(chat_id, reply.id, notify=False); await event.reply("تم التثبيت 📌")
        return
    if cmd_text == "الغاء التثبيت" and rank >= 2:
        await client.unpin_message(chat_id); await event.reply("تم إلغاء التثبيت ✅"); return
    if cmd_text.startswith("مسح ") and rank >= 2 and cmd_text[4:].strip().isdigit():
        n = min(int(cmd_text[4:].strip()), 100)
        msgs = await client.get_messages(chat_id, limit=n + 1)
        await client.delete_messages(chat_id, [m.id for m in msgs]); return

    # الرتب (م / اد / مد / من / اس / مط)
    rank_cmds = {
        "رفع مميز": (1, 2), "تنزيل مميز": (0, 2),
        "رفع ادمن": (2, 3), "تنزيل ادمن": (0, 3),
        "رفع مدير": (3, 4), "تنزيل مدير": (0, 4),
        "رفع منشئ": (4, 5), "تنزيل منشئ": (0, 5),
        "رفع منشئ اساسي": (5, 6), "تنزيل منشئ اساسي": (0, 6),
        "رفع مالك": (6, 7), "تنزيل مالك": (0, 7),
        "رفع مطور": (7, 9), "تنزيل مطور": (0, 9),
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl:
            target = await get_target_user(event, cmd_text[len(key):])
            if target:
                set_user_rank(chat_id, target.id, new_lvl)
                await event.reply(f"تم {'رفع' if new_lvl else 'تنزيل'} {mention_user(target)} إلى **{RANK_NAMES.get(new_lvl, 'العضو')}** ✅")
            return

    # الاختصارات والردود والملاحظات
    if (cmd_text.startswith("اضف اختصار ") or cmd_text.startswith("اضف امر ")) and rank >= 3 and "=" in cmd_text:
        short_c, full_c = [x.strip() for x in cmd_text.split(" ", 2)[2].split("=", 1)]
        cur.execute("REPLACE INTO aliases (chat_id, short_cmd, full_cmd) VALUES (?,?,?)", (chat_id, short_c, full_c)); db.commit()
        await event.reply(f"تم حفظ الاختصار `{short_c}` -> `{full_c}` ✅"); return
    if cmd_text.startswith("حذف اختصار ") and rank >= 3:
        cur.execute("DELETE FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, cmd_text[12:].strip())); db.commit()
        await event.reply("تم حذف الاختصار 🗑️"); return
    if cmd_text.startswith("اضف رد ") and rank >= 3 and "|" in cmd_text:
        trig, resp = [x.strip() for x in cmd_text[7:].split("|", 1)]
        cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig, resp)); db.commit()
        await event.reply(f"تم إضافة الرد: **{trig}** ✅"); return
    if cmd_text.startswith("حذف رد ") and rank >= 3:
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, cmd_text[7:].strip())); db.commit()
        await event.reply("تم حذف الرد 🗑️"); return
    if cmd_text.startswith("حفظ ملاحظة ") and rank >= 2 and "|" in cmd_text:
        n_name, n_txt = [x.strip() for x in cmd_text[12:].split("|", 1)]
        cur.execute("REPLACE INTO notes (chat_id, name, content) VALUES (?,?,?)", (chat_id, n_name, n_txt)); db.commit()
        await event.reply(f"تم حفظ الملاحظة **{n_name}** 📝"); return
    if cmd_text.startswith("ملاحظة "):
        row = cur.execute("SELECT content FROM notes WHERE chat_id=? AND name=?", (chat_id, cmd_text[7:].strip())).fetchone()
        if row: await event.reply(f"📝 {row['content']}"); return

    # أوامر المطور
    if is_dev(sender):
        if cmd_text == "الاحصائيات":
            g = cur.execute("SELECT COUNT(*) AS c FROM groups WHERE active=1 AND banned_group=0").fetchone()["c"]
            r = cur.execute("SELECT COUNT(*) AS c FROM ranks").fetchone()["c"]
            gb = cur.execute("SELECT COUNT(*) AS c FROM global_bans").fetchone()["c"]
            u = cur.execute("SELECT COUNT(*) AS c FROM updates_log WHERE active=1").fetchone()["c"]
            await event.reply(f"• المجموعات: {g}\n• الرتب: {r}\n• المحظورين عام: {gb}\n• التحديثات النشطة: {u}\n{DEV_TAG}"); return
        if cmd_text == "قائمة المحظورين عام":
            rows = cur.execute("SELECT user_id, reason FROM global_bans").fetchall()
            await event.reply("⛔ **المحظورون عام:**\n" + "\n".join(f"• `{r['user_id']}` — {r['reason']}" for r in rows) if rows else "لا يوجد."); return
        if cmd_text == "تصفير النقاط":
            cur.execute("UPDATE user_stats SET points=0 WHERE chat_id=?", (chat_id,)); db.commit()
            await event.reply("🔄 تم تصفير نقاط المجموعة."); return
        if cmd_text == "اعادة تشغيل":
            await event.reply("♻️ جاري إعادة التشغيل...")
            os.execv(sys.executable, [sys.executable] + sys.argv)
        if cmd_text.startswith("اذاعة ") and len(cmd_text) > 6:
            groups = cur.execute("SELECT chat_id FROM groups WHERE active=1 AND banned_group=0").fetchall()
            sent = 0
            for g in groups:
                try:
                    await client.send_message(g["chat_id"], cmd_text[6:].strip()); sent += 1; await asyncio.sleep(0.3)
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds)
                except Exception:
                    pass
            await event.reply(f"تمت الإذاعة إلى **{sent}** مجموعة 📢"); return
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
        if cmd_text == "نسخة احتياطية":
            data = {
                "groups": [dict(r) for r in cur.execute("SELECT * FROM groups").fetchall()],
                "ranks": [dict(r) for r in cur.execute("SELECT * FROM ranks").fetchall()],
                "replies": [dict(r) for r in cur.execute("SELECT * FROM replies").fetchall()],
                "global_bans": [dict(r) for r in cur.execute("SELECT * FROM global_bans").fetchall()],
                "updates_log": [dict(r) for r in cur.execute("SELECT * FROM updates_log").fetchall()],
            }
            buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
            buf.name = "birhm_backup.json"
            await event.reply("📦 نسخة احتياطية:", file=buf); return

    # الردود المخصصة
    if cfg["replies_enabled"] == 1:
        r = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
        if r: await event.reply(r["response"]); return
        gr = cur.execute("SELECT response FROM global_replies WHERE trigger=?", (raw_text,)).fetchone()
        if gr: await event.reply(gr["response"])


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

    mapping = {
        "help_locks": "🔒 `قفل/فتح` + `منع` / `الغاء منع` / `قائمة الممنوعات`",
        "help_admin": "🛠️ `حظر`، `طرد`، `كتم`، `تقييد`، `تحذير`، `تثبيت`، `مس`، `تصفية`، `كتم الكل`، `النداء`",
        "help_ranks": "👑 `م` (مميز)، `اد` (ادمن)، `مد` (مدير)، `من` (منشئ)، `اس` (منشئ اساسي)، `مط` (مطور)",
        "help_games": "🎮 `كت تويت`، `صراحة`، `عقاب`، `لو خيروك`، `حزورة`، `اعلام`، `تسريع`، `راتب`، `تحويل`، `زواج`، `همسة`",
        "help_dev": "⚡ `التحديثات`، `اضف تحديث`، `تطبيق تحديث`، `اذاعة`، `حظر عام`، `نسخة احتياطية`",
        "help_aliases": "⚡ `م`، `اد`، `مد`، `من`، `اس`، `مط`، `تف`، `تع`، `ح`، `ط`، `ك`، `ق`، `ف`، `id`، `ر`",
    }
    if data in mapping:
        await event.edit(mapping[data], buttons=help_buttons())


async def main():
    if not BOT_TOKEN and not (USE_USER_SESSION and SESSION):
        raise RuntimeError("يرجى تعيين BOT_TOKEN أو SESSION في متغيرات البيئة.")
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
