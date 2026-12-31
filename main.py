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
from pyrogram import Client, filters
from pyrogram.types import (
    Message,
    ChatPermissions,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
from pyrogram.errors import FloodWait, UserAdminInvalid, ChatAdminRequired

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
# عميل البوت
# ------------------------------------------------------------------------------
USE_USER_SESSION = os.getenv("USE_USER_SESSION", "0") == "1"

if USE_USER_SESSION and SESSION:
    app = Client(
        "birhm_user_session",
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=SESSION,
        in_memory=True,
    )
else:
    app = Client(
        "birhm_protection_bot",
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        in_memory=True,
    )

# ------------------------------------------------------------------------------
# قاعدة البيانات (SQLite)
# ------------------------------------------------------------------------------
DB_PATH = "birhm_data.db"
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
    "غير بايو حسابك لمدة ساعة لكلمة (أنا تابع للزعيم).",
    "گول نكتة عراقية قوية هسه.",
    "دز إيموجي عشوائي 10 مرات.",
]

LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
    "لو خيروك: تسافر لأي دولة مجاناً لو تاخذ أحدث سيارة؟",
    "لو خيروك: تقرأ أفكار الناس لو تعرف المستقبل؟",
    "لو خيروك: ترجع للماضي لو تروح للمستقبل؟",
]

FAST_WORDS = [
    "بغداد", "العراق", "برمجة", "تيليكرام",
    "الزعيم", "المعلم", "دجلة", "الفرات", "بصرة", "موصل", "كوت", "كربلاء",
    "حماية", "مجموعة", "سيارة", "تكنولوجيا", "بطيخ", "نخل", "كهرباء",
]

FUN_RANKS = [
    "خبل", "ذكي", "ملك", "امير", "أمير", "اميره", "أميرة",
    "كلب", "بزونه", "اسد", "أسد", "ذيب", "حلو", "حلوه",
    "تايجر", "اسطورة", "أسطورة", "فخر", "كبد", "حبيب", "نفس",
]

active_fast_game = {}
active_whispers = {}
flood_tracker = defaultdict(list)

# ------------------------------------------------------------------------------
# دوال مساعدة
# ------------------------------------------------------------------------------
def is_dev(user) -> bool:
    if not user:
        return False
    if DEV_ID and user.id == DEV_ID:
        return True
    if user.username and user.username.lower() == DEV_USERNAME.lower():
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

async def get_target_user(client: Client, msg: Message, arg: str = ""):
    if msg.reply_to_message and msg.reply_to_message.from_user:
        return msg.reply_to_message.from_user
    if arg:
        target = arg.strip().split()[0]
        try:
            return await client.get_users(int(target) if target.isdigit() else target)
        except Exception:
            return None
    return None

def dev_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(DEV_TAG, url=f"https://t.me/{DEV_USERNAME}")],
        [InlineKeyboardButton("• أوامر الحماية •", callback_data="help_locks"),
         InlineKeyboardButton("• أوامر الإدارة •", callback_data="help_admin")],
        [InlineKeyboardButton("• أوامر الرتب •", callback_data="help_ranks"),
         InlineKeyboardButton("• الاختصارات •", callback_data="help_aliases")],
        [InlineKeyboardButton("• الألعاب والتسلية •", callback_data="help_games")],
    ])

# ------------------------------------------------------------------------------
# أوامر الخاص (/start)
# ------------------------------------------------------------------------------
@app.on_message(filters.private & filters.command("start"))
async def start_private(client: Client, msg: Message):
    await msg.reply_text(
        f"**{SOURCE_NAME}**\n{DEV_TAG}\n\nأضفني إلى مجموعتك وارفعني أدمن ثم أرسل: `تفعيل`",
        reply_markup=dev_keyboard(),
    )

# ------------------------------------------------------------------------------
# الترحيب بالأعضاء الجدد + حماية البوتات
# ------------------------------------------------------------------------------
@app.on_message(filters.group & filters.new_chat_members)
async def on_new_members(client: Client, msg: Message):
    chat_id = msg.chat.id
    if not is_group_active(chat_id):
        return
    adder_rank = get_user_rank(chat_id, msg.from_user)
    for member in msg.new_chat_members:
        if member.is_bot and get_lock(chat_id, "bots") and adder_rank < 3:
            try:
                await client.ban_chat_member(chat_id, member.id)
                await msg.reply_text(f"تم طرد البوت {member.mention} 🔒")
            except Exception:
                pass
            continue
        row = cur.execute("SELECT welcome FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
        welcome_text = row[0] if row else "أهلاً بك {name} في {title}"
        await msg.reply_text(welcome_text.format(name=member.mention, title=msg.chat.title))

# ------------------------------------------------------------------------------
# المحرك الرئيسي للمجموعات
# ------------------------------------------------------------------------------
@app.on_message(filters.group, group=1)
async def group_engine(client: Client, msg: Message):
    chat_id = msg.chat.id
    user = msg.from_user
    if not user:
        return

    cur.execute(
        "INSERT INTO user_stats (chat_id, user_id, messages, points) VALUES (?,?,1,0) "
        "ON CONFLICT(chat_id, user_id) DO UPDATE SET messages = messages + 1",
        (chat_id, user.id),
    )
    db.commit()

    raw_text = (msg.text or msg.caption or "").strip()
    rank = get_user_rank(chat_id, user)
    cmd_text = resolve_alias(chat_id, raw_text)

    if cmd_text == "تفعيل":
        if rank >= 2 or is_dev(user) or (await is_tg_admin(client, chat_id, user.id)):
            cur.execute(
                "INSERT INTO groups (chat_id, title, active) VALUES (?,?,1) "
                "ON CONFLICT(chat_id) DO UPDATE SET active=1, title=?",
                (chat_id, msg.chat.title, msg.chat.title),
            )
            db.commit()
            if not is_dev(user) and rank < 5:
                set_user_rank(chat_id, user.id, 5)
            await msg.reply_text(f"تم التفعيل ✅\n**{SOURCE_NAME}**\n{DEV_TAG}")
        return

    if not is_group_active(chat_id):
        return

    if cmd_text == "تعطيل" and rank >= 4:
        cur.execute("UPDATE groups SET active=0 WHERE chat_id=?", (chat_id,))
        db.commit()
        await msg.reply_text("تم التعطيل ⛔")
        return

    muted = cur.execute(
        "SELECT 1 FROM muted_users WHERE chat_id=? AND user_id=?",
        (chat_id, user.id),
    ).fetchone()
    if muted and rank < 2:
        await _safe_del(msg)
        return

    if rank < 1:
        if await check_locks_and_delete(chat_id, msg, raw_text, user.id):
            return

    if chat_id in active_fast_game and raw_text == active_fast_game[chat_id]:
        word = active_fast_game.pop(chat_id)
        add_points(chat_id, user.id, 10)
        await msg.reply_text(f"🎉 كفو {user.mention}! أول واحد كتب **{word}** (+10 نقاط) 🏆")
        return

    if cmd_text in ("الالعاب", "الألعاب", "العاب", "التسلية", "تسليه"):
        await msg.reply_text(
            "🎮 **الألعاب والتسلية:**\n\n"
            "• `كت تويت` / `كت`\n"
            "• `صراحة`\n"
            "• `عقاب`\n"
            "• `لو خيروك`\n"
            "• `تسريع` / `اسرع` (+10 نقاط)\n"
            "• `نقاطي` / `المتصدرين`\n"
            "• `نسبة الحب` / `نسبة الجمال` / `نسبة الذكاء` / `نسبة الخبال`\n"
            "• `زواج` / `طلاق`\n"
            "• `همسة`\n"
            "• `رفع` + لقب"
        )
        return

    if cmd_text in ("كت تويت", "كت"):
        await msg.reply_text(f"💬 {random.choice(KAT_TWEET)}")
        return
    if cmd_text in ("صراحة", "صراحه"):
        await msg.reply_text(f"🔥 {random.choice(SARAHA_LIST)}")
        return
    if cmd_text == "عقاب":
        await msg.reply_text(f"😈 {random.choice(EQAB_LIST)}")
        return
    if cmd_text == "لو خيروك":
        await msg.reply_text(f"🤔 {random.choice(LO_KHAYAROK)}")
        return
    if cmd_text in ("تسريع", "اسرع", "أسرع"):
        word = random.choice(FAST_WORDS)
        active_fast_game[chat_id] = word
        await msg.reply_text(f"⚡ أسرع واحد يكتب: `{word}`")
        return
    if cmd_text in ("نقاطي", "نقاط"):
        row = cur.execute("SELECT points FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, user.id)).fetchone()
        await msg.reply_text(f"🏅 نقاطك: **{row[0] if row else 0}**")
        return
    if cmd_text in ("المتصدرين", "توب"):
        rows = cur.execute(
            "SELECT user_id, points FROM user_stats WHERE chat_id=? AND points > 0 ORDER BY points DESC LIMIT 10",
            (chat_id,),
        ).fetchall()
        if not rows:
            await msg.reply_text("لا توجد نقاط مسجلة بعد.")
            return
        lines = ["🏆 **المتصدرين:**\n"]
        for idx, (uid, pts) in enumerate(rows, 1):
            lines.append(f"{idx}. [{uid}](tg://user?id={uid}) — **{pts}**")
        await msg.reply_text("\n".join(lines))
        return
    if cmd_text == "نسبة الحب":
        if msg.reply_to_message and msg.reply_to_message.from_user:
            other = msg.reply_to_message.from_user
            await msg.reply_text(f"❤️ {user.mention} + {other.mention} = **{random.randint(1, 100)}%**")
        else:
            await msg.reply_text("رد على رسالة الشخص أولاً.")
        return
    for label in ("نسبة الجمال", "نسبة الذكاء", "نسبة الخبال", "نسبة الكشخة"):
        if cmd_text == label:
            target = msg.reply_to_message.from_user if (msg.reply_to_message and msg.reply_to_message.from_user) else user
            await msg.reply_text(f"✨ {label} لـ {target.mention}: **{random.randint(1, 100)}%**")
            return
    if cmd_text == "زواج":
        if not (msg.reply_to_message and msg.reply_to_message.from_user):
            await msg.reply_text("رد على رسالة الشخص أولاً.")
            return
        partner = msg.reply_to_message.from_user
        if partner.id == user.id:
            await msg.reply_text("لا يمكن الزواج من نفسك.")
            return
        cur.execute("REPLACE INTO marriages (chat_id, user1, user2) VALUES (?,?,?)", (chat_id, user.id, partner.id))
        db.commit()
        await msg.reply_text(f"💍 تم عقد قران {user.mention} على {partner.mention}")
        return
    if cmd_text == "طلاق":
        cur.execute("DELETE FROM marriages WHERE chat_id=? AND (user1=? OR user2=?)", (chat_id, user.id, user.id))
        db.commit()
        await msg.reply_text(f"💔 تم الطلاق لـ {user.mention}")
        return
    if cmd_text.startswith("همسة ") and msg.reply_to_message and msg.reply_to_message.from_user:
        whisper_text = cmd_text[5:].strip()
        target = msg.reply_to_message.from_user
        wid = f"{chat_id}_{msg.id}"
        active_whispers[wid] = (user.id, target.id, whisper_text)
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔒 عرض الهمسة", callback_data=f"whisper:{wid}")]])
        await msg.reply_text(f"💌 همسة إلى {target.mention} من {user.mention}", reply_markup=kb)
        await _safe_del(msg)
        return
    if cmd_text.startswith("رفع ") and msg.reply_to_message and msg.reply_to_message.from_user:
        title = cmd_text[4:].strip()
        if title in FUN_RANKS:
            target = msg.reply_to_message.from_user
            cur.execute("REPLACE INTO fun_titles (chat_id, user_id, title) VALUES (?,?,?)", (chat_id, target.id, title))
            db.commit()
            await msg.reply_text(f"تم رفع {target.mention} إلى **{title}**")
            return

    if cmd_text in ("الاوامر", "الأوامر", "مساعدة", "اوامر"):
        await msg.reply_text(f"**{SOURCE_NAME}**\n{DEV_TAG}", reply_markup=dev_keyboard())
        return
    if cmd_text in ("ايدي", "آيدي", "معلوماتي"):
        row = cur.execute("SELECT messages, points FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, user.id)).fetchone()
        count, pts = (row[0], row[1]) if row else (0, 0)
        uname = f"@{user.username}" if user.username else "لا يوجد"
        await msg.reply_text(
            f"• الاسم: {user.mention}\n• اليوزر: {uname}\n• الآيدي: `{user.id}`\n"
            f"• الرتبة: {RANK_NAMES.get(rank, 'عضو')}\n• الرسائل: {count}\n• النقاط: {pts}"
        )
        return
    if cmd_text == "رتبتي":
        await msg.reply_text(f"رتبتك: **{RANK_NAMES.get(rank, 'عضو')}**")
        return
    if cmd_text.startswith("كشف"):
        target = await get_target_user(client, msg, cmd_text.replace("كشف", "", 1)) or user
        t_rank = get_user_rank(chat_id, target)
        await msg.reply_text(f"• الاسم: {target.mention}\n• الآيدي: `{target.id}`\n• الرتبة: {RANK_NAMES.get(t_rank, 'عضو')}")
        return
    if cmd_text == "القوانين":
        row = cur.execute("SELECT rules FROM groups WHERE chat_id=?", (chat_id,)).fetchone()
        await msg.reply_text(f"📜 {row[0]}")
        return
    if cmd_text == "الرابط" and rank >= 2:
        try:
            link = await client.export_chat_invite_link(chat_id)
            await msg.reply_text(f"🔗 {link}")
        except Exception:
            await msg.reply_text("تحقق من صلاحيات البوت.")
        return
    if cmd_text.startswith("قفل ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 1)
            await msg.reply_text(f"تم قفل {item} 🔒")
        return
    if cmd_text.startswith("فتح ") and rank >= 2:
        item = cmd_text[4:].strip()
        if item in ALL_LOCKS:
            set_lock(chat_id, ALL_LOCKS[item], 0)
            await msg.reply_text(f"تم فتح {item} 🔓")
        return
    if cmd_text.startswith("حظر") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            try:
                await client.ban_chat_member(chat_id, target.id)
                await msg.reply_text(f"تم حظر {target.mention} 🚫")
            except (UserAdminInvalid, ChatAdminRequired):
                await msg.reply_text("لا أستطيع حظر هذا العضو.")
        return
    if cmd_text.startswith("الغاء الحظر") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[11:])
        if target:
            await client.unban_chat_member(chat_id, target.id)
            await msg.reply_text(f"تم إلغاء حظر {target.mention} ✅")
        return
    if cmd_text.startswith("طرد") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            await client.ban_chat_member(chat_id, target.id)
            await client.unban_chat_member(chat_id, target.id)
            await msg.reply_text(f"تم طرد {target.mention} 👋")
        return
    if cmd_text.startswith("كتم") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[3:])
        if target and get_user_rank(chat_id, target) < rank:
            cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id))
            db.commit()
            await msg.reply_text(f"تم كتم {target.mention} 🔇")
        return
    if cmd_text.startswith("الغاء الكتم") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[11:])
        if target:
            cur.execute("DELETE FROM muted_users WHERE chat_id=? AND user_id=?", (chat_id, target.id))
            db.commit()
            await msg.reply_text(f"تم إلغاء كتم {target.mention} 🔊")
        return
    if cmd_text.startswith("تقييد") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[5:])
        if target and get_user_rank(chat_id, target) < rank:
            await client.restrict_chat_member(chat_id, target.id, ChatPermissions())
            await msg.reply_text(f"تم تقييد {target.mention} ⛓️")
        return
    if cmd_text.startswith("الغاء التقييد") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[13:])
        if target:
            await client.restrict_chat_member(
                chat_id, target.id,
                ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True),
            )
            await msg.reply_text(f"تم إلغاء تقييد {target.mention} ✅")
        return
    if cmd_text.startswith("تحذير") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[5:])
        if target and get_user_rank(chat_id, target) < rank:
            row = cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
            new_count = (row[0] if row else 0) + 1
            cur.execute("REPLACE INTO warns (chat_id, user_id, count) VALUES (?,?,?)", (chat_id, target.id, new_count))
            db.commit()
            if new_count >= 3:
                cur.execute("REPLACE INTO muted_users (chat_id, user_id) VALUES (?,?)", (chat_id, target.id))
                cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
                db.commit()
                await msg.reply_text(f"وصل {target.mention} إلى 3/3 تحذيرات وتم كتمه 🔇")
            else:
                await msg.reply_text(f"تحذير {target.mention} ({new_count}/3) ⚠️")
        return
    if cmd_text.startswith("مسح التحذيرات") and rank >= 2:
        target = await get_target_user(client, msg, cmd_text[13:])
        if target:
            cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
            db.commit()
            await msg.reply_text(f"تم مسح تحذيرات {target.mention} ✅")
        return
    if cmd_text == "تثبيت" and msg.reply_to_message and rank >= 2:
        await msg.reply_to_message.pin(disable_notification=True)
        await msg.reply_text("تم التثبيت 📌")
        return
    if cmd_text == "الغاء التثبيت" and rank >= 2:
        await client.unpin_all_chat_messages(chat_id)
        await msg.reply_text("تم إلغاء التثبيت ✅")
        return
    if cmd_text.startswith("مسح ") and rank >= 2:
        num_str = cmd_text[4:].strip()
        if num_str.isdigit():
            n = min(int(num_str), 100)
            await client.delete_messages(chat_id, list(range(msg.id - n, msg.id + 1)))
        return

    rank_cmds = {
        "رفع مميز": (1, 2), "تنزيل مميز": (0, 2),
        "رفع ادمن": (2, 3), "تنزيل ادمن": (0, 3),
        "رفع مدير": (3, 4), "تنزيل مدير": (0, 4),
        "رفع منشئ": (4, 5), "تنزيل منشئ": (0, 5),
        "رفع مالك": (5, 6), "تنزيل مالك": (0, 6),
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl:
            target = await get_target_user(client, msg, cmd_text[len(key):])
            if target:
                set_user_rank(chat_id, target.id, new_lvl)
                action = "رفع" if new_lvl > 0 else "تنزيل"
                await msg.reply_text(f"تم {action} {target.mention} إلى **{RANK_NAMES.get(new_lvl, 'عضو')}** ✅")
            return

    if cmd_text.startswith("ضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[9:].strip(), chat_id))
        db.commit()
        await msg.reply_text("تم حفظ الترحيب ✅")
        return
    if cmd_text.startswith("ضع قوانين ") and rank >= 3:
        cur.execute("UPDATE groups SET rules=? WHERE chat_id=?", (cmd_text[10:].strip(), chat_id))
        db.commit()
        await msg.reply_text("تم حفظ القوانين ✅")
        return
    if cmd_text.startswith("اضف رد ") and rank >= 3 and "|" in cmd_text:
        trig, resp = cmd_text[7:].strip().split("|", 1)
        cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig.strip(), resp.strip()))
        db.commit()
        await msg.reply_text(f"تم إضافة الرد: **{trig.strip()}** ✅")
        return
    if cmd_text.startswith("حذف رد ") and rank >= 3:
        trig = cmd_text[7:].strip()
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, trig))
        db.commit()
        await msg.reply_text(f"تم حذف الرد: **{trig}** 🗑️")
        return

    if is_dev(user):
        if cmd_text == "الاحصائيات":
            g_cnt = cur.execute("SELECT COUNT(*) FROM groups WHERE active=1").fetchone()[0]
            r_cnt = cur.execute("SELECT COUNT(*) FROM ranks").fetchone()[0]
            await msg.reply_text(f"• المجموعات: {g_cnt}\n• الرتب: {r_cnt}\n{DEV_TAG}")
            return
        if cmd_text.startswith("اذاعة ") and len(cmd_text) > 6:
            text_b = cmd_text[6:].strip()
            groups = cur.execute("SELECT chat_id FROM groups WHERE active=1").fetchall()
            sent = 0
            for (gid,) in groups:
                try:
                    await client.send_message(gid, text_b)
                    sent += 1
                    await asyncio.sleep(0.3)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                except Exception:
                    pass
            await msg.reply_text(f"تمت الإذاعة إلى **{sent}** مجموعة 📢")
            return

    reply_row = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
    if reply_row:
        await msg.reply_text(reply_row[0])

# ------------------------------------------------------------------------------
# فحص الأقفال
# ------------------------------------------------------------------------------
async def check_locks_and_delete(chat_id: int, msg: Message, text: str, user_id: int) -> bool:
    if get_lock(chat_id, "chat"):
        await _safe_del(msg); return True
    if get_lock(chat_id, "forward") and msg.forward_date:
        await _safe_del(msg); return True
    if get_lock(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", text, re.I):
        await _safe_del(msg); return True
    if get_lock(chat_id, "usernames") and "@" in text:
        await _safe_del(msg); return True
    if get_lock(chat_id, "photo") and msg.photo:
        await _safe_del(msg); return True
    if get_lock(chat_id, "video") and msg.video:
        await _safe_del(msg); return True
    if get_lock(chat_id, "voice") and msg.voice:
        await _safe_del(msg); return True
    if get_lock(chat_id, "audio") and msg.audio:
        await _safe_del(msg); return True
    if get_lock(chat_id, "sticker") and msg.sticker:
        await _safe_del(msg); return True
    if get_lock(chat_id, "animation") and msg.animation:
        await _safe_del(msg); return True
    if get_lock(chat_id, "document") and msg.document:
        await _safe_del(msg); return True
    if get_lock(chat_id, "contact") and msg.contact:
        await _safe_del(msg); return True
    if get_lock(chat_id, "location") and msg.location:
        await _safe_del(msg); return True
    if get_lock(chat_id, "poll") and msg.poll:
        await _safe_del(msg); return True
    if get_lock(chat_id, "flood"):
        now = time.time()
        key = (chat_id, user_id)
        flood_tracker[key] = [t for t in flood_tracker[key] if now - t < 3.0]
        flood_tracker[key].append(now)
        if len(flood_tracker[key]) >= 4:
            await _safe_del(msg); return True
    return False

async def _safe_del(msg: Message):
    try:
        await msg.delete()
    except Exception:
        pass

async def is_tg_admin(client: Client, chat_id: int, user_id: int) -> bool:
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status.name in ("OWNER", "ADMINISTRATOR")
    except Exception:
        return False

# ------------------------------------------------------------------------------
# الأزرار التفاعلية والهمسة
# ------------------------------------------------------------------------------
@app.on_callback_query()
async def callbacks(client: Client, cq: CallbackQuery):
    data = cq.data
    if data.startswith("whisper:"):
        wid = data.split(":", 1)[1]
        item = active_whispers.get(wid)
        if not item:
            await cq.answer("انتهت صلاحية الهمسة.", show_alert=True)
            return
        from_id, to_id, text_w = item
        if cq.from_user.id in (from_id, to_id):
            await cq.answer(f"💌 {text_w}", show_alert=True)
        else:
            await cq.answer("هذه الهمسة ليست لك!", show_alert=True)
        return

    if data == "help_locks":
        txt = "🔒 `قفل/فتح` (الروابط، المعرفات، التوجيه، الصور، الفيديو، الملصقات، التكرار، البوتات، الكل)"
    elif data == "help_admin":
        txt = "🛠️ `حظر` (`ح`)، `طرد` (`ط`)، `كتم` (`ك`)، `تقييد` (`تق`)، `تحذير` (`انذار`)، `تثبيت` (`ت`)، `مسح` (`م`)"
    elif data == "help_ranks":
        txt = "👑 `رفع/تنزيل` (مميز، ادمن، مدير، منشئ، مالك)"
    elif data == "help_aliases":
        txt = "⚡ `تف`، `تع`، `ح`، `ط`، `ك`، `ق`، `ف`، `id`، `ر`"
    elif data == "help_games":
        txt = "🎮 `كت تويت`، `صراحة`، `عقاب`، `لو خيروك`، `تسريع`، `نقاطي`، `المتصدرين`، `نسبة الحب`، `زواج`، `طلاق`، `همسة`"
    else:
        return
    await cq.message.edit_text(txt, reply_markup=dev_keyboard())

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    app.start()
    me = app.get_me()
    print(f"Bot running -> {me.username or me.first_name}")
    asyncio.get_event_loop().run_forever()
