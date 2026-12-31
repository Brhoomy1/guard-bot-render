# ==============================================================================
#                        تطوير بِࢪهمِ اެݪ جَبِؤࢪ
#                        DEv :~  @C5_SC
# ==============================================================================
import os
import re
import time
import random
import sqlite3
import asyncio
import threading
from collections import defaultdict
from flask import Flask
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.types import ChatBannedRights, ChannelParticipantsAdmins
from telethon.tl.functions.channels import EditBannedRequest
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
# قاعدة البيانات (SQLite)
# ------------------------------------------------------------------------------
DB_PATH = "birhm_telethon.db"
db = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = db.cursor()


def init_db():
    cur.execute("""CREATE TABLE IF NOT EXISTS groups (
        chat_id INTEGER PRIMARY KEY,
        title TEXT,
        active INTEGER DEFAULT 1,
        welcome TEXT DEFAULT 'أهلاً بك يا {name} في مجموعة {title} 🌹',
        rules TEXT DEFAULT 'يرجى الالتزام بقوانين المجموعة واحترام الجميع.',
        max_warns INTEGER DEFAULT 3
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
    cur.execute("""CREATE TABLE IF NOT EXISTS aliases (
        chat_id INTEGER,
        short_cmd TEXT,
        full_cmd TEXT,
        PRIMARY KEY (chat_id, short_cmd)
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS user_stats (
        chat_id INTEGER,
        user_id INTEGER,
        messages INTEGER DEFAULT 0,
        points INTEGER DEFAULT 0,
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
    db.commit()


init_db()

# ------------------------------------------------------------------------------
# الرتب والأقفال والاختصارات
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
    "التوجيه": "forward", "توجيه": "forward",
    "الصور": "photo", "صور": "photo",
    "الفيديو": "video", "فيديو": "video",
    "البصمات": "voice", "بصمات": "voice",
    "الصوت": "audio", "صوت": "audio",
    "الملصقات": "sticker", "ملصقات": "sticker",
    "المتحركة": "animation", "متحركة": "animation", "متحركه": "animation",
    "الملفات": "document", "ملفات": "document",
    "الجهات": "contact", "جهات": "contact",
    "الموقع": "location", "موقع": "location",
    "التكرار": "flood", "تكرار": "flood",
    "الدردشة": "chat", "الدردشه": "chat", "الشات": "chat",
    "البوتات": "bots", "بوتات": "bots",
    "الاستفتاء": "poll", "استفتاء": "poll",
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
}

# ------------------------------------------------------------------------------
# بيانات الألعاب والتسلية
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
]

SARAHA_LIST = [
    "بصراحة، تغار من أحد بالكروب؟",
    "بصراحة، كم مرة حبيت حب حقيقي؟",
    "بصراحة، جذبت على أهلك هذا الأسبوع؟",
    "بصراحة، لو خيروك بين الفلوس والحب شتختار؟",
    "بصراحة، عندك سر ما يعرفه غيرك؟",
]

EQAB_LIST = [
    "دز رسالة لآخر شخص بالخاص گله (مشتاقلك).",
    "اكتب اسمك بالمقلوب 3 مرات بالكروب.",
    "اعترف بشي سويته بالطفولة.",
    "گول نكتة عراقية قوية هسه.",
]

LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
    "لو خيروك: تقرأ أفكار الناس لو تعرف المستقبل؟",
]

FAST_WORDS = [
    "بغداد", "العراق", "برمجة", "تيليكرام", "الزعيم", "المعلم",
    "دجلة", "الفرات", "بصرة", "موصل", "كوت", "كربلاء", "حماية",
]

FUN_RANKS = [
    "خبل", "ذكي", "ملك", "امير", "أمير", "اميره", "أميرة",
    "اسد", "أسد", "ذيب", "حلو", "حلوه", "اسطورة", "فخر",
]

active_fast_game = {}
active_whispers = {}
flood_tracker = defaultdict(list)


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


def add_points(chat_id: int, user_id: int, pts: int):
    cur.execute(
        "INSERT INTO user_stats (chat_id, user_id, messages, points) VALUES (?,?,0,?) "
        "ON CONFLICT(chat_id, user_id) DO UPDATE SET points = points + ?",
        (chat_id, user_id, pts, pts),
    )
    db.commit()


def is_group_active(chat_id: int) -> bool:
    row = cur.execute("SELECT active FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
    return bool(row and row[0] == 1)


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
    ]


# ------------------------------------------------------------------------------
# أوامر الخاص (/start)
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def start_private(event):
    if event.raw_text.strip() in ("/start", "start"):
        await event.reply(
            f"**{SOURCE_NAME}**\n{DEV_TAG}\n\nأضفني إلى مجموعتك وارفعني أدمن ثم أرسل: `تفعيل`",
            buttons=help_buttons(),
        )


# ------------------------------------------------------------------------------
# الترحيب وحماية البوتات
# ------------------------------------------------------------------------------
@client.on(events.ChatAction)
async def chat_action_handler(event):
    if not event.is_group:
        return
    chat_id = event.chat_id
    if not is_group_active(chat_id):
        return
    if event.user_joined or event.user_added:
        users = await event.get_users()
        adder = await event.get_added_by()
        adder_rank = get_user_rank(chat_id, adder)
        chat = await event.get_chat()
        for u in users:
            if getattr(u, "bot", False) and get_lock(chat_id, "bots") and adder_rank < 3:
                try:
                    await client(EditBannedRequest(
                        chat_id, u.id,
                        ChatBannedRights(until_date=None, view_messages=True),
                    ))
                    await event.reply(f"تم طرد البوت {mention_user(u)} 🔒")
                except Exception:
                    pass
                continue
            row = cur.execute("SELECT welcome FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
            w_text = row[0] if row else "أهلاً بك {name} في {title}"
            await event.reply(w_text.format(name=mention_user(u), title=getattr(chat, "title", "")))


# ------------------------------------------------------------------------------
# فحص الأقفال
# ------------------------------------------------------------------------------
async def check_locks_and_delete(event, raw_text: str, user_id: int) -> bool:
    chat_id = event.chat_id
    msg = event.message
    if get_lock(chat_id, "chat"):
        await msg.delete(); return True
    if get_lock(chat_id, "forward") and msg.fwd_from:
        await msg.delete(); return True
    if get_lock(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", raw_text, re.I):
        await msg.delete(); return True
    if get_lock(chat_id, "usernames") and "@" in raw_text:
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
    if get_lock(chat_id, "flood"):
        now = time.time()
        key = (chat_id, user_id)
        flood_tracker[key] = [t for t in flood_tracker[key] if now - t < 3.0]
        flood_tracker[key].append(now)
        if len(flood_tracker[key]) >= 4:
            await msg.delete(); return True
    return False


# ------------------------------------------------------------------------------
# المحرك الرئيسي للمجموعات
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
async def group_engine(event):
    chat_id = event.chat_id
    sender = await event.get_sender()
    if not sender:
        return

    cur.execute(
        "INSERT INTO user_stats (chat_id, user_id, messages, points) VALUES (?,?,1,0) "
        "ON CONFLICT(chat_id, user_id) DO UPDATE SET messages = messages + 1",
        (chat_id, sender.id),
    )
    db.commit()

    raw_text = (event.raw_text or "").strip()
    rank = get_user_rank(chat_id, sender)
    cmd_text = resolve_alias(chat_id, raw_text)

    if cmd_text == "تفعيل":
        if rank >= 2 or is_dev(sender) or (await is_tg_admin(chat_id, sender.id)):
            chat = await event.get_chat()
            title = getattr(chat, "title", "")
            cur.execute(
                "INSERT INTO groups (chat_id, title, active) VALUES (?,?,1) "
                "ON CONFLICT(chat_id) DO UPDATE SET active=1, title=?",
                (chat_id, title, title),
            )
            db.commit()
            if not is_dev(sender) and rank < 5:
                set_user_rank(chat_id, sender.id, 5)
            await event.reply(f"تم التفعيل ✅\n**{SOURCE_NAME}**\n{DEV_TAG}")
        return

    if not is_group_active(chat_id):
        return

    if cmd_text == "تعطيل" and rank >= 4:
        cur.execute("UPDATE groups SET active=0 WHERE chat_id=?", (chat_id,))
        db.commit()
        await event.reply("تم التعطيل ⛔")
        return

    muted = cur.execute(
        "SELECT 1 FROM muted_users WHERE chat_id=? AND user_id=?",
        (chat_id, sender.id),
    ).fetchone()
    if muted and rank < 2:
        try:
            await event.delete()
        except Exception:
            pass
        return

    if rank < 1:
        try:
            if await check_locks_and_delete(event, raw_text, sender.id):
                return
        except Exception:
            pass

    # لعبة التسريع
    if chat_id in active_fast_game and raw_text == active_fast_game[chat_id]:
        word = active_fast_game.pop(chat_id)
        add_points(chat_id, sender.id, 10)
        await event.reply(f"🎉 كفو {mention_user(sender)}! أول واحد كتب **{word}** (+10 نقاط) 🏆")
        return

    # الألعاب والتسلية
    if cmd_text in ("الالعاب", "الألعاب", "العاب", "التسلية", "تسليه"):
        await event.reply(
            "🎮 **الألعاب والتسلية:**\n"
            "• `كت تويت` / `كت`\n• `صراحة`\n• `عقاب`\n• `لو خيروك`\n"
            "• `تسريع` / `اسرع` (+10 نقاط)\n• `نقاطي` / `المتصدرين`\n"
            "• `نسبة الحب` / `نسبة الجمال` / `نسبة الذكاء` / `نسبة الخبال`\n"
            "• `زواج` / `طلاق`\n• `همسة`\n• `رفع` + لقب"
        )
        return
    if cmd_text in ("كت تويت", "كت"):
        await event.reply(f"💬 {random.choice(KAT_TWEET)}"); return
    if cmd_text in ("صراحة", "صراحه"):
        await event.reply(f"🔥 {random.choice(SARAHA_LIST)}"); return
    if cmd_text == "عقاب":
        await event.reply(f"😈 {random.choice(EQAB_LIST)}"); return
    if cmd_text == "لو خيروك":
        await event.reply(f"🤔 {random.choice(LO_KHAYAROK)}"); return
    if cmd_text in ("تسريع", "اسرع", "أسرع"):
        word = random.choice(FAST_WORDS)
        active_fast_game[chat_id] = word
        await event.reply(f"⚡ أسرع واحد يكتب: `{word}`"); return
    if cmd_text in ("نقاطي", "نقاط"):
        row = cur.execute("SELECT points FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        await event.reply(f"🏅 نقاطك: **{row[0] if row else 0}**"); return
    if cmd_text in ("المتصدرين", "توب"):
        rows = cur.execute(
            "SELECT user_id, points FROM user_stats WHERE chat_id=? AND points > 0 ORDER BY points DESC LIMIT 10",
            (chat_id,),
        ).fetchall()
        if not rows:
            await event.reply("لا توجد نقاط مسجلة بعد."); return
        lines = ["🏆 **المتصدرين:**\n"] + [f"{i}. [{uid}](tg://user?id={uid}) — **{pts}**" for i, (uid, pts) in enumerate(rows, 1)]
        await event.reply("\n".join(lines)); return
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
            try:
                await event.delete()
            except Exception:
                pass
        return
    if cmd_text.startswith("رفع "):
        title = cmd_text[4:].strip()
        reply = await event.get_reply_message()
        if title in FUN_RANKS and reply and reply.sender_id:
            target = await client.get_entity(reply.sender_id)
            cur.execute("REPLACE INTO fun_titles (chat_id, user_id, title) VALUES (?,?,?)", (chat_id, target.id, title))
            db.commit()
            await event.reply(f"تم رفع {mention_user(target)} إلى **{title}**"); return

    # الأوامر والمعلومات
    if cmd_text in ("الاوامر", "الأوامر", "مساعدة", "اوامر"):
        await event.reply(f"**{SOURCE_NAME}**\n{DEV_TAG}", buttons=help_buttons()); return
    if cmd_text in ("ايدي", "آيدي", "معلوماتي"):
        row = cur.execute("SELECT messages, points FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        cnt, pts = (row[0], row[1]) if row else (0, 0)
        uname = f"@{sender.username}" if getattr(sender, "username", None) else "لا يوجد"
        await event.reply(
            f"• الاسم: {mention_user(sender)}\n• اليوزر: {uname}\n• الآيدي: `{sender.id}`\n"
            f"• الرتبة: {RANK_NAMES.get(rank, 'عضو')}\n• الرسائل: {cnt}\n• النقاط: {pts}"
        ); return
    if cmd_text == "رتبتي":
        await event.reply(f"رتبتك: **{RANK_NAMES.get(rank, 'عضو')}**"); return
    if cmd_text.startswith("كشف"):
        target = await get_target_user(event, cmd_text.replace("كشف", "", 1)) or sender
        t_rank = get_user_rank(chat_id, target)
        await event.reply(f"• الاسم: {mention_user(target)}\n• الآيدي: `{target.id}`\n• الرتبة: {RANK_NAMES.get(t_rank, 'عضو')}"); return
    if cmd_text == "القوانين":
        row = cur.execute("SELECT rules FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
        await event.reply(f"📜 {row[0]}"); return
    if cmd_text == "الرابط" and rank >= 2:
        try:
            invite = await client(ExportChatInviteRequest(chat_id))
            await event.reply(f"🔗 {invite.link}")
        except Exception:
            await event.reply("تحقق من صلاحيات البوت.")
        return

    # قفل وفتح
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

    # العقوبات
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
            cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id))
            db.commit()
            await event.reply(f"تم كتم {mention_user(target)} 🔇")
        return
    if cmd_text.startswith("الغاء الكتم") and rank >= 2:
        target = await get_target_user(event, cmd_text[11:])
        if target:
            cur.execute("DELETE FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, target.id))
            db.commit()
            await event.reply(f"تم إلغاء كتم {mention_user(target)} 🔊")
        return
    if cmd_text.startswith("تحذير") and rank >= 2:
        target = await get_target_user(event, cmd_text[5:])
        if target and get_user_rank(chat_id, target) < rank:
            row = cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
            new_c = (row[0] if row else 0) + 1
            cur.execute("REPLACE INTO warns (chat_id, user_id, count) VALUES (?,?,?)", (chat_id, target.id, new_c))
            db.commit()
            if new_c >= 3:
                cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id))
                cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
                db.commit()
                await event.reply(f"وصل {mention_user(target)} إلى 3/3 تحذيرات وتم كتمه 🔇")
            else:
                await event.reply(f"تحذير {mention_user(target)} ({new_c}/3) ⚠️")
        return
    if cmd_text == "تثبيت" and rank >= 2:
        reply = await event.get_reply_message()
        if reply:
            await client.pin_message(chat_id, reply.id, notify=False)
            await event.reply("تم التثبيت 📌")
        return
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
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl:
            target = await get_target_user(event, cmd_text[len(key):])
            if target:
                set_user_rank(chat_id, target.id, new_lvl)
                act = "رفع" if new_lvl > 0 else "تنزيل"
                await event.reply(f"تم {act} {mention_user(target)} إلى **{RANK_NAMES.get(new_lvl, 'عضو')}** ✅")
            return

    # إعدادات وردود
    if cmd_text.startswith("ضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[9:].strip(), chat_id))
        db.commit(); await event.reply("تم حفظ الترحيب ✅"); return
    if cmd_text.startswith("ضع قوانين ") and rank >= 3:
        cur.execute("UPDATE groups SET rules=? WHERE chat_id=?", (cmd_text[10:].strip(), chat_id))
        db.commit(); await event.reply("تم حفظ القوانين ✅"); return
    if cmd_text.startswith("اضف رد ") and rank >= 3 and "|" in cmd_text:
        trig, resp = cmd_text[7:].strip().split("|", 1)
        cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig.strip(), resp.strip()))
        db.commit(); await event.reply(f"تم إضافة الرد: **{trig.strip()}** ✅"); return
    if cmd_text.startswith("حذف رد ") and rank >= 3:
        trig = cmd_text[7:].strip()
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, trig))
        db.commit(); await event.reply(f"تم حذف الرد: **{trig}** 🗑️"); return

    # المطور
    if is_dev(sender):
        if cmd_text == "الاحصائيات":
            g_cnt = cur.execute("SELECT COUNT(*) FROM groups WHERE active=1").fetchone()[0]
            r_cnt = cur.execute("SELECT COUNT(*) FROM ranks").fetchone()[0]
            await event.reply(f"• المجموعات: {g_cnt}\n• الرتب: {r_cnt}\n{DEV_TAG}"); return
        if cmd_text.startswith("اذاعة ") and len(cmd_text) > 6:
            groups = cur.execute("SELECT chat_id FROM groups WHERE active=1").fetchall()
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

    reply_row = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
    if reply_row:
        await event.reply(reply_row[0])


# ------------------------------------------------------------------------------
# أزرار الكولباك والهمسة
# ------------------------------------------------------------------------------
@client.on(events.CallbackQuery)
async def callbacks(event):
    data = event.data.decode("utf-8", errors="ignore")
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
        "help_locks": "🔒 `قفل/فتح` (الروابط، المعرفات، التوجيه، الصور، الفيديو، الملصقات، التكرار، البوتات، الكل)",
        "help_admin": "🛠️ `حظر` (`ح`)، `طرد` (`ط`)، `كتم` (`ك`)، `تحذير` (`انذار`)، `تثبيت` (`ت`)، `مسح` (`م`)",
        "help_ranks": "👑 `رفع/تنزيل` (مميز، ادمن، مدير، منشئ، مالك)",
        "help_games": "🎮 `كت تويت`، `صراحة`، `عقاب`، `لو خيروك`، `تسريع`، `نقاطي`، `المتصدرين`، `نسبة الحب`، `زواج`، `طلاق`، `همسة`",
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
