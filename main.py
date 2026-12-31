import os
import re
import time
import random
import sqlite3
import asyncio
import tempfile
import shutil
from datetime import datetime
from flask import Flask
from threading import Thread
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.types import (
    DocumentAttributeSticker,
    DocumentAttributeAudio,
    MessageMediaPhoto,
    MessageMediaWebPage,
    MessageEntityUrl,
    MessageEntityTextUrl,
    ChannelParticipantsAdmins,
)

API_ID = int(os.getenv("API_ID", "2040"))
API_HASH = os.getenv("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SESSION = os.getenv("SESSION", "")
DEV_USERNAME = os.getenv("DEV_USERNAME", "C5_SC").lstrip("@")
BOT_USERNAME = os.getenv("BOT_USERNAME", "Brhm0_bot").lstrip("@")
PORT = int(os.getenv("PORT", "10000"))

LOCKS = [
    "القناة", "التوجيه", "الصور", "الرابط", "الفشار", "الدخول", "التكرار",
    "الشارحة", "الكلايش", "التعديل", "الفيديو", "الفارسية",
    "الانجليزية", "الإنجليزية", "المتحركات", "الملصقات", "الاشعارات",
    "الستوري", "التشويش", "الملصق المميز",
]

LOCK_ALIASES = {
    "القناة": ["القناة", "التوجيه"],
    "التوجيه": ["القناة", "التوجيه"],
    "الانجليزية": ["الانجليزية", "الإنجليزية"],
    "الإنجليزية": ["الانجليزية", "الإنجليزية"],
}

BAD_WORDS = [
    "كحبه", "قحبه", "عاهر", "منيوك", "شرموط", "كلب", "حمار", "يلعن", "طيز", "زب",
]
PERSIAN_RE = re.compile(r"[\u067e\u0686\u0698\u06a9\u06af\u06cc\u06f0-\u06f9]")
URL_RE = re.compile(r"(https?://|t\.me/|telegram\.me/|www\.|[a-z0-9-]+\.(com|net|org|io|me|gg|xyz|tv|ir|ru))", re.I)
ENG_RE = re.compile(r"[A-Za-z]{2,}")

ROASTS = [
    "شكلك إذا شفت إشعار بطارية 1% أخطر من إنذار حرب 😂",
    "أنت من الناس اللي تفتح الثلاجة وتقفلها كأنها شاشة جوال 🥶",
    "ذكاؤك يشتغل فقط وقت الامتحان... بس بعد ما تطلع من القاعة 😭",
]

QUESTIONS = [
    ("ما هي عاصمة العراق؟", "بغداد"),
    ("كم عدد كواكب المجموعة الشمسية؟", "8"),
    ("ما هو أسرع حيوان بري؟", "الفهد"),
    ("في أي قارة تقع مصر؟", "افريقيا"),
]

UNSCRAMBLE = [
    ("ب ر م ج ة", "برمجة"),
    ("ت ل ي ك ر ا م", "تيليكرام"),
    ("ع ر ا ق", "عراق"),
]

app = Flask(__name__)

@app.route("/")
def health():
    return "SHGHF OK", 200

def run_flask():
    app.run(host="0.0.0.0", port=PORT, use_reloader=False)

db = sqlite3.connect("city_bot.db", check_same_thread=False)
cur = db.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS locks (
    chat_id INTEGER,
    name TEXT,
    locked INTEGER DEFAULT 0,
    PRIMARY KEY (chat_id, name)
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS whispers (
    wid TEXT PRIMARY KEY,
    chat_id INTEGER,
    sender_id INTEGER,
    sender_name TEXT,
    target_id INTEGER,
    target_name TEXT,
    text TEXT DEFAULT ''
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS pending_whispers (
    sender_id INTEGER PRIMARY KEY,
    wid TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS banned_words (
    chat_id INTEGER,
    word TEXT,
    PRIMARY KEY (chat_id, word)
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS custom_cmds (
    chat_id INTEGER,
    cmd TEXT,
    reply TEXT,
    PRIMARY KEY (chat_id, cmd)
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS id_template (
    chat_id INTEGER PRIMARY KEY,
    template TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS scores (
    chat_id INTEGER,
    user_id INTEGER,
    name TEXT,
    points INTEGER DEFAULT 0,
    PRIMARY KEY (chat_id, user_id)
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS daily_activity (
    chat_id INTEGER,
    user_id INTEGER,
    day_key TEXT,
    name TEXT,
    username TEXT,
    msg_count INTEGER DEFAULT 0,
    PRIMARY KEY (chat_id, user_id, day_key)
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS trend_snapshots (
    chat_id INTEGER PRIMARY KEY,
    day_key TEXT,
    updated_at REAL,
    payload TEXT
)
""")
db.commit()

ACTIVE_TRIVIA: dict[int, tuple[str, str]] = {}
ACTIVE_MHAIBES: dict[int, int] = {}
ACTIVE_XO: dict[str, dict] = {}
FLOOD_TRACKER: dict[tuple[int, int], list[float]] = {}

def current_day_key() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 3 * 3600))

def add_points(chat_id: int, user_id: int, name: str, pts: int = 1):
    if not user_id:
        return
    cur.execute(
        "INSERT INTO scores(chat_id, user_id, name, points) VALUES(?,?,?,?) "
        "ON CONFLICT(chat_id, user_id) DO UPDATE SET name=excluded.name, points=scores.points+excluded.points",
        (chat_id, user_id, name, pts),
    )
    db.commit()

def record_message_activity(chat_id: int, user_id: int, name: str, username: str):
    if not user_id or user_id <= 0:
        return
    day_key = current_day_key()
    uname = (username or "").lstrip("@")
    cur.execute(
        "INSERT INTO daily_activity(chat_id, user_id, day_key, name, username, msg_count) VALUES(?,?,?,?,?,1) "
        "ON CONFLICT(chat_id, user_id, day_key) DO UPDATE SET "
        "name=excluded.name, "
        "username=CASE WHEN excluded.username != '' THEN excluded.username ELSE daily_activity.username END, "
        "msg_count=daily_activity.msg_count+1",
        (chat_id, user_id, day_key, name, uname),
    )
    db.commit()

def build_trend_text(chat_id: int) -> str:
    day_key = current_day_key()
    now = time.time()
    snap = cur.execute(
        "SELECT day_key, updated_at, payload FROM trend_snapshots WHERE chat_id=?",
        (chat_id,),
    ).fetchone()

    rows = cur.execute(
        "SELECT user_id, name, username, msg_count FROM daily_activity "
        "WHERE chat_id=? AND day_key=? ORDER BY msg_count DESC, user_id ASC LIMIT 10",
        (chat_id, day_key),
    ).fetchall()

    lines = []
    for i, (uid, name, uname, cnt) in enumerate(rows, start=1):
        handle = f"@{uname}" if uname else (name or f"id:{uid}")
        lines.append(f"{i}. {handle} — {cnt} رسالة")

    if not lines:
        payload = f"📈 ترند المجموعة اليومي ({day_key})\nلا يوجد تفاعل مسجل بعد اليوم."
    else:
        payload = (
            f"📈 ترند المجموعة اليومي ({day_key})\n"
            "أكثر 10 متفاعلين خلال 24 ساعة:\n"
            "------\n"
            + "\n".join(lines)
        )

    if not snap or snap[0] != day_key or (now - snap[1]) >= 86400:
        cur.execute(
            "INSERT INTO trend_snapshots(chat_id, day_key, updated_at, payload) VALUES(?,?,?,?) "
            "ON CONFLICT(chat_id) DO UPDATE SET day_key=excluded.day_key, updated_at=excluded.updated_at, payload=excluded.payload",
            (chat_id, day_key, now, payload),
        )
        db.commit()
        return payload

    return payload

def canonical_lock_names(name: str) -> list[str]:
    return LOCK_ALIASES.get(name, [name])

def is_locked(chat_id: int, name: str) -> bool:
    names = canonical_lock_names(name)
    placeholders = ",".join("?" for _ in names)
    row = cur.execute(
        f"SELECT 1 FROM locks WHERE chat_id=? AND name IN ({placeholders}) AND locked=1 LIMIT 1",
        (chat_id, *names),
    ).fetchone()
    return bool(row)

def set_lock(chat_id: int, name: str, val: int):
    for n in canonical_lock_names(name):
        cur.execute(
            "INSERT INTO locks(chat_id, name, locked) VALUES(?,?,?) "
            "ON CONFLICT(chat_id, name) DO UPDATE SET locked=excluded.locked",
            (chat_id, n, val),
        )
    db.commit()

def locks_text() -> str:
    shown = [
        "القناة", "الصور", "الرابط", "الفشار", "الدخول", "التكرار",
        "الشارحة", "الكلايش", "التعديل", "الفيديو", "الفارسية",
        "الانجليزية", "المتحركات", "الملصقات", "الاشعارات", "الستوري",
        "التشويش", "الملصق المميز",
    ]
    return (
        "الاوامر\n"
        "اوامر حماية العمدة الجديدة\n"
        "استخدم قفل وفتح التالي:\n"
        "------\n"
        + "\n".join(f"↩ {k}" for k in shown)
    )

def is_sticker_msg(msg) -> tuple[bool, bool]:
    if not msg:
        return False, False
    is_sticker = False
    is_premium = False
    if msg.document:
        for attr in msg.document.attributes:
            if isinstance(attr, DocumentAttributeSticker):
                is_sticker = True
        if getattr(msg.document, "mime_type", "") == "application/x-tgsticker" or msg.sticker:
            is_sticker = True
    if getattr(msg, "entities", None):
        for e in msg.entities:
            if type(e).__name__ == "MessageEntityCustomEmoji":
                is_premium = True
    return is_sticker, is_premium

def has_link(msg, text: str) -> bool:
    if URL_RE.search(text):
        return True
    if isinstance(msg.media, MessageMediaWebPage):
        return True
    if getattr(msg, "entities", None):
        for e in msg.entities:
            if isinstance(e, (MessageEntityUrl, MessageEntityTextUrl)):
                return True
    return False

def is_forwarded(msg) -> bool:
    return bool(getattr(msg, "fwd_from", None))

def is_spam_klaysha(text: str) -> bool:
    if len(text) >= 600:
        return True
    lines = text.splitlines()
    if len(lines) >= 25:
        return True
    return False

def is_flooding(chat_id: int, user_id: int) -> bool:
    now = time.time()
    key = (chat_id, user_id)
    arr = [t for t in FLOOD_TRACKER.get(key, []) if now - t <= 6]
    arr.append(now)
    FLOOD_TRACKER[key] = arr
    return len(arr) >= 6

def xo_buttons(gid: str, board: list[str]):
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx]
            label = val if val else "·"
            row.append(Button.inline(label, data=f"xo:{gid}:{idx}".encode()))
        rows.append(row)
    return rows

def check_xo_winner(board: list[str]):
    wins = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),
        (0, 3, 6), (1, 4, 7), (2, 5, 8),
        (0, 4, 8), (2, 4, 6),
    ]
    for a, b, c in wins:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(board):
        return "DRAW"
    return None

def _download_yt_audio_sync(query: str, out_dir: str) -> tuple[str | None, str]:
    try:
        import yt_dlp
    except Exception:
        return None, "مكتبة yt-dlp غير مثبتة (pip install yt-dlp)."

    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    search_target = query if query.startswith(("http://", "https://")) else f"ytsearch1:{query}"
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_target, download=True)
            if "entries" in info and info["entries"]:
                info = info["entries"][0]
            title = info.get("title") or query
            mp3_path = os.path.join(out_dir, f"{title}.mp3")
            if os.path.exists(mp3_path):
                return mp3_path, title
            for fname in os.listdir(out_dir):
                if fname.lower().endswith((".mp3", ".m4a", ".opus", ".ogg", ".wav")):
                    return os.path.join(out_dir, fname), title
            return None, "تعذر العثور على ملف الصوت بعد التحميل."
    except Exception as exc:
        return None, f"فشل جلب الصوت من يوتيوب: {exc}"

async def fetch_and_send_youtube_audio(chat_id: int, reply_to_id: int, query: str, status_msg):
    tmp_dir = tempfile.mkdtemp(prefix="yt_audio_")
    try:
        loop = asyncio.get_running_loop()
        audio_path, title = await loop.run_in_executor(None, _download_yt_audio_sync, query, tmp_dir)
        if not audio_path:
            await status_msg.edit(f"❌ {title}")
            return
        await client.send_file(
            chat_id,
            audio_path,
            reply_to=reply_to_id,
            caption=f"🎵 {title}",
            attributes=[DocumentAttributeAudio(duration=0, title=title[:64], performer="YouTube")],
        )
        try:
            await status_msg.delete()
        except Exception:
            pass
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

client = TelegramClient(StringSession(SESSION) if SESSION else "shghf_bot", API_ID, API_HASH)

_ADMIN_CACHE: dict[int, tuple[float, set[int]]] = {}

async def is_admin_or_owner(chat_id: int, user_id: int) -> bool:
    if not user_id:
        return False
    now = time.time()
    cached = _ADMIN_CACHE.get(chat_id)
    if cached and (now - cached[0]) < 120:
        return user_id in cached[1]
    admins: set[int] = set()
    try:
        async for p in client.iter_participants(chat_id, filter=ChannelParticipantsAdmins):
            if getattr(p, "id", None):
                admins.add(p.id)
    except Exception:
        return False
    _ADMIN_CACHE[chat_id] = (now, admins)
    return user_id in admins

@client.on(events.ChatAction)
async def handle_chat_actions(event):
    chat_id = event.chat_id
    if event.user_joined or event.user_added:
        if is_locked(chat_id, "الدخول"):
            try:
                await event.delete()
            except Exception:
                pass
    elif event.user_left or event.user_kicked:
        if is_locked(chat_id, "الاشعارات"):
            try:
                await event.delete()
            except Exception:
                pass

@client.on(events.NewMessage(incoming=True))
async def handle_all(event):
    msg = event.message
    text = (msg.raw_text or "").strip()
    chat_id = event.chat_id

    if event.is_private:
        if text.startswith("/start whisper_"):
            wid = text.split("whisper_", 1)[1].strip()
            row = cur.execute("SELECT wid FROM whispers WHERE wid=?", (wid,)).fetchone()
            if row:
                cur.execute(
                    "INSERT INTO pending_whispers(sender_id, wid) VALUES(?,?) "
                    "ON CONFLICT(sender_id) DO UPDATE SET wid=excluded.wid",
                    (event.sender_id, wid),
                )
                db.commit()
                await event.reply("✉️ أرسل الآن الكلام الذي تريد همسه، وسأضعه داخل الهمسة.")
            return

        pending = cur.execute("SELECT wid FROM pending_whispers WHERE sender_id=?", (event.sender_id,)).fetchone()
        if pending and not text.startswith("/"):
            wid = pending[0]
            cur.execute("UPDATE whispers SET text=? WHERE wid=?", (text, wid))
            cur.execute("DELETE FROM pending_whispers WHERE sender_id=?", (event.sender_id,))
            db.commit()
            w = cur.execute(
                "SELECT chat_id, sender_name, target_name FROM whispers WHERE wid=?",
                (wid,),
            ).fetchone()
            if w:
                w_chat_id, s_name, t_name = w
                try:
                    await client.send_message(
                        w_chat_id,
                        f"💌 همسة من {s_name} إلى {t_name}",
                        buttons=[[Button.inline("فتح الهمسة 🤫", data=f"open_w:{wid}".encode())]],
                    )
                except Exception:
                    pass
            await event.reply("✅ تم إرسال الهمسة بنجاح.")
            return

        if text == "/start":
            await event.reply("أهلاً بك في بوت الحماية SHGHF.")
        return

    sender = await event.get_sender()
    sender_id = event.sender_id or 0
    sender_name = getattr(sender, "first_name", None) or getattr(sender, "username", None) or str(sender_id)
    sender_username = getattr(sender, "username", None) or ""

    record_message_activity(chat_id, sender_id, sender_name, sender_username)

    exempt = await is_admin_or_owner(chat_id, sender_id)

    if not exempt:
        is_sticker, is_premium = is_sticker_msg(msg)
        if is_sticker and is_locked(chat_id, "الملصقات"):
            await msg.delete()
            return
        if is_premium and is_locked(chat_id, "الملصق المميز"):
            await msg.delete()
            return
        if is_forwarded(msg) and (is_locked(chat_id, "القناة") or is_locked(chat_id, "التوجيه")):
            await msg.delete()
            return
        if is_locked(chat_id, "الرابط") and has_link(msg, text):
            await msg.delete()
            return
        if is_locked(chat_id, "الصور") and isinstance(msg.media, MessageMediaPhoto):
            await msg.delete()
            return
        if is_locked(chat_id, "الفيديو") and bool(msg.video):
            await msg.delete()
            return
        if is_locked(chat_id, "المتحركات") and bool(msg.gif):
            await msg.delete()
            return
        if is_locked(chat_id, "الفارسية") and PERSIAN_RE.search(text):
            await msg.delete()
            return
        if is_locked(chat_id, "الانجليزية") and ENG_RE.search(text):
            await msg.delete()
            return
        if is_locked(chat_id, "الكلايش") and is_spam_klaysha(text):
            await msg.delete()
            return
        if is_locked(chat_id, "التكرار") and is_flooding(chat_id, sender_id):
            await msg.delete()
            return
        if is_locked(chat_id, "الفشار"):
            extra = [r[0] for r in cur.execute("SELECT word FROM banned_words WHERE chat_id=?", (chat_id,)).fetchall()]
            all_bad = BAD_WORDS + extra
            if any(w in text.lower() for w in all_bad):
                await msg.delete()
                return

    if chat_id in ACTIVE_TRIVIA and text and not text.startswith(("قفل ", "فتح ", "الاوامر")):
        ans = ACTIVE_TRIVIA[chat_id][1]
        if text.strip().lower() == ans.lower():
            del ACTIVE_TRIVIA[chat_id]
            add_points(chat_id, sender_id, sender_name, 5)
            await event.reply(f"🎉 أحسنت يا {sender_name}! الإجابة صحيحة (+5 نقاط).")
            return

    for lock_name in LOCKS:
        if text == f"قفل {lock_name}":
            set_lock(chat_id, lock_name, 1)
            await event.reply(f"تم قفل {lock_name} 🔒")
            return
        if text == f"فتح {lock_name}":
            set_lock(chat_id, lock_name, 0)
            await event.reply(f"تم فتح {lock_name} 🔓")
            return

    if text == "الاوامر":
        await event.reply(
            locks_text(),
            buttons=[
                [Button.inline("اعدادات المجموعة", b"menu_grp"), Button.inline("• قفل/فتح •", b"menu_locks")],
                [Button.inline("اعدادات البوت", b"menu_bot"), Button.inline("تفعيل/تعطيل", b"menu_toggle")],
                [Button.inline("اعدادات اخرى", b"menu_other")],
            ],
        )
        return

    if text == "اعلان البوت":
        await event.reply(f"اعلان البوت\n📣 بوت الحماية المتكامل - راسل المطور @{DEV_USERNAME}")
        return

    if text == "ترند":
        await event.reply(build_trend_text(chat_id))
        return

    if text == "ايدي":
        handle = f"@{sender_username}" if sender_username else "لا يوجد"
        await event.reply(f"🆔 الاسم: {sender_name}\n👤 اليوزر: {handle}\n🔢 الأيدي: `{sender_id}`")
        return

    if text in ("نجم", "نجم اليوم"):
        day_key = current_day_key()
        row = cur.execute(
            "SELECT name, username, msg_count FROM daily_activity "
            "WHERE chat_id=? AND day_key=? ORDER BY msg_count DESC LIMIT 1",
            (chat_id, day_key),
        ).fetchone()
        if row:
            handle = f"@{row[1]}" if row[1] else row[0]
            await event.reply(f"⭐ نجم اليوم: {handle} ({row[2]} رسالة)")
        else:
            await event.reply("⭐ لا يوجد تفاعل مسجل بعد اليوم.")
        return

    if text.startswith("حساب العمر "):
        yr = text.replace("حساب العمر ", "", 1).strip()
        if yr.isdigit() and 1900 <= int(yr) <= datetime.now().year:
            age = datetime.now().year - int(yr)
            await event.reply(f"🎂 عمرك تقريباً: {age} سنة.")
        else:
            await event.reply("اكتب: حساب العمر 2004")
        return

    if text == "بوسه":
        target = "المستخدم"
        if msg.is_reply:
            rep = await msg.get_reply_message()
            rep_s = await rep.get_sender()
            target = getattr(rep_s, "username", None) and f"@{rep_s.username}" or getattr(rep_s, "first_name", None) or target
        await event.reply(f"بوسه\n💋 أحلى بوسة لـ {target}")
        return

    if text == "هينة":
        target = f"@{sender_username}" if sender_username else sender_name
        if msg.is_reply:
            rep = await msg.get_reply_message()
            rep_s = await rep.get_sender()
            target = f"@{rep_s.username}" if getattr(rep_s, "username", None) else (getattr(rep_s, "first_name", None) or target)
        await event.reply(f"🔥 {target}: {random.choice(ROASTS)}")
        return

    if text == "زواج":
        if msg.is_reply:
            rep = await msg.get_reply_message()
            rep_s = await rep.get_sender()
            u1 = f"@{sender_username}" if sender_username else sender_name
            u2 = f"@{rep_s.username}" if getattr(rep_s, "username", None) else (getattr(rep_s, "first_name", None) or "شريك")
            await event.reply(f"💍 تم عقد قران {u1} و {u2} بنجاح!")
        else:
            await event.reply("رد على رسالة شخص واكتب: زواج")
        return

    if text == "نداء":
        if msg.is_reply:
            rep = await msg.get_reply_message()
            rep_s = await rep.get_sender()
            u2 = f"@{rep_s.username}" if getattr(rep_s, "username", None) else (getattr(rep_s, "first_name", None) or "عضو")
            await event.reply(f"📣 نداء عاجل إلى {u2}!")
        else:
            await event.reply("رد على رسالة شخص واكتب: نداء")
        return

    if text == "محيبس":
        hand = random.randint(1, 5)
        ACTIVE_MHAIBES[chat_id] = hand
        await event.reply(
            "✊ لعبة المحيبس! المحبس مخفي في إحدى اليدين (1 إلى 5):",
            buttons=[[Button.inline(str(i), data=f"mh:{i}".encode()) for i in range(1, 6)]],
        )
        return

    if text in ("اكس او", "xo"):
        gid = f"{chat_id}_{msg.id}"
        ACTIVE_XO[gid] = {
            "board": [""] * 9,
            "turn": "X",
            "p_x": sender_id,
            "p_o": 0,
            "names": {sender_id: sender_name},
        }
        await event.reply(
            f"❌⭕ لعبة اكس او!\nدور ❌: {sender_name}",
            buttons=xo_buttons(gid, ACTIVE_XO[gid]["board"]),
        )
        return

    if text == "تحدي":
        challenges = [
            "اكتب اسمك بالمقلوب خلال 10 ثواني.",
            "أرسل أكثر إيموجي يعبر عن مزاجك الآن.",
            "اكتب حكمة من 5 كلمات.",
        ]
        await event.reply(f"⚡ تحدي: {random.choice(challenges)}")
        return

    if text == "سؤال":
        q, a = random.choice(QUESTIONS)
        ACTIVE_TRIVIA[chat_id] = (q, a)
        await event.reply(f"❓ سؤال: {q}\nاكتب الإجابة مباشرة في المجموعة.")
        return

    if text == "فكك":
        scrambled, ans = random.choice(UNSCRAMBLE)
        ACTIVE_TRIVIA[chat_id] = (scrambled, ans)
        await event.reply(f"🧩 فكك الحروف: `{scrambled}`")
        return

    if text == "نقاطي":
        row = cur.execute("SELECT points FROM scores WHERE chat_id=? AND user_id=?", (chat_id, sender_id)).fetchone()
        pts = row[0] if row else 0
        await event.reply(f"🏆 نقاطك في المجموعة: {pts}")
        return

    if text == "توب النقاط":
        rows = cur.execute(
            "SELECT name, points FROM scores WHERE chat_id=? ORDER BY points DESC LIMIT 5",
            (chat_id,),
        ).fetchall()
        if not rows:
            await event.reply("لا توجد نقاط مسجلة بعد.")
        else:
            lines = "\n".join(f"{i+1}. {n} — {p}" for i, (n, p) in enumerate(rows))
            await event.reply(f"🏅 ترتيب النقاط:\n{lines}")
        return

    if text in ("همسه", "همسة"):
        target_id = 0
        target_name = "الجميع"
        if msg.is_reply:
            rep = await msg.get_reply_message()
            target_id = rep.sender_id or 0
            rep_s = await rep.get_sender()
            target_name = getattr(rep_s, "first_name", None) or str(target_id)
        wid = f"{chat_id}_{msg.id}_{random.randint(1000,9999)}"
        cur.execute(
            "INSERT INTO whispers(wid, chat_id, sender_id, sender_name, target_id, target_name, text) VALUES(?,?,?,?,?,?,?)",
            (wid, chat_id, sender_id, sender_name, target_id, target_name, ""),
        )
        db.commit()
        url = f"https://t.me/{BOT_USERNAME}?start=whisper_{wid}"
        await event.reply(
            f"💌 همسة من {sender_name} إلى {target_name}",
            buttons=[[Button.url("اكتب الهمسة ✍️", url)]],
        )
        return

    if text == "تغ":
        row = cur.execute("SELECT template FROM id_template WHERE chat_id=?", (chat_id,)).fetchone()
        tpl = row[0] if row else (
            "تغيير الايدي\n"
            f"↳ • USE @{DEV_USERNAME} - 🇮🇶.\n"
            "↳ • MSG ↕ 8 - 🇮🇶.\n"
            "↳ • STA @ 0 - 🇮🇶.\n"
            f"↳ • iD ↕ {sender_id} - 🇮🇶."
        )
        await event.reply(tpl, buttons=[[Button.url("oLeVer*", f"https://t.me/{DEV_USERNAME}")]])
        return

    if text.startswith("تغ "):
        tpl = text[3:].strip()
        cur.execute(
            "INSERT INTO id_template(chat_id, template) VALUES(?,?) "
            "ON CONFLICT(chat_id) DO UPDATE SET template=excluded.template",
            (chat_id, tpl),
        )
        db.commit()
        await event.reply("✅ تم تعيين كليشة الأيدي بنجاح.")
        return

    if text == "مسح قائمه المنع":
        cur.execute("DELETE FROM banned_words WHERE chat_id=?", (chat_id,))
        db.commit()
        await event.reply("✅ تم مسح قائمة المنع.")
        return

    if text == "يوتيوب" or text.startswith("يوتيوب "):
        query = text[len("يوتيوب"):].strip()
        if not query and msg.is_reply:
            rep = await msg.get_reply_message()
            query = (rep.raw_text or "").strip()
        if not query:
            await event.reply("اكتب: يوتيوب + اسم الأغنية أو الرابط")
            return
        status_msg = await event.reply(f"🎧 جاري جلب الصوت من يوتيوب: {query}")
        asyncio.create_task(fetch_and_send_youtube_audio(chat_id, msg.id, query, status_msg))
        return

    if text.startswith("اضف امر "):
        part = text[len("اضف امر "):]
        if "=" in part:
            k, v = [x.strip() for x in part.split("=", 1)]
            cur.execute(
                "INSERT INTO custom_cmds(chat_id, cmd, reply) VALUES(?,?,?) "
                "ON CONFLICT(chat_id, cmd) DO UPDATE SET reply=excluded.reply",
                (chat_id, k, v),
            )
            db.commit()
            await event.reply(f"✅ تم حفظ الأمر: {k}")
        return

    custom = cur.execute("SELECT reply FROM custom_cmds WHERE chat_id=? AND cmd=?", (chat_id, text)).fetchone()
    if custom:
        await event.reply(custom[0])

@client.on(events.MessageEdited(incoming=True))
async def handle_edit(event):
    if event.is_private:
        return
    sender_id = event.sender_id or 0
    if await is_admin_or_owner(event.chat_id, sender_id):
        return
    if is_locked(event.chat_id, "التعديل"):
        await event.message.delete()

@client.on(events.CallbackQuery)
async def handle_cb(event):
    data = event.data.decode("utf-8", errors="ignore")
    uid = event.sender_id
    sender = await event.get_sender()
    sname = getattr(sender, "first_name", None) or str(uid)

    if data.startswith("open_w:"):
        wid = data.split(":", 1)[1]
        row = cur.execute("SELECT sender_id, target_id, text FROM whispers WHERE wid=?", (wid,)).fetchone()
        if not row:
            await event.answer("الهمسة غير موجودة.", alert=True)
            return
        s_id, t_id, w_text = row
        if uid == s_id or (t_id != 0 and uid == t_id):
            await event.answer(w_text or "لم يُكتب نص بعد.", alert=True)
        else:
            await event.answer("هذه الهمسة ليست لك!", alert=True)
        return

    if data.startswith("mh:"):
        guess = int(data.split(":", 1)[1])
        ans = ACTIVE_MHAIBES.get(event.chat_id)
        if ans is None:
            await event.answer("انتهت الجولة، اكتب محيبس لبدء جولة جديدة.", alert=True)
            return
        if guess == ans:
            del ACTIVE_MHAIBES[event.chat_id]
            add_points(event.chat_id, uid, sname, 3)
            await event.edit(f"🎉 كفو يا {sname}! المحبس كان في اليد {ans} (+3 نقاط).")
        else:
            await event.answer("❌ خطأ! حاول بيد أخرى.", alert=False)
        return

    if data.startswith("xo:"):
        _, gid, idx_s = data.split(":")
        idx = int(idx_s)
        game = ACTIVE_XO.get(gid)
        if not game:
            await event.answer("انتهت اللعبة.", alert=True)
            return
        board = game["board"]
        if board[idx]:
            await event.answer("المربع مشغول.", alert=False)
            return
        turn = game["turn"]
        if turn == "X" and uid != game["p_x"]:
            await event.answer("الدور للاعب X فقط.", alert=False)
            return
        if turn == "O":
            if game["p_o"] == 0 and uid != game["p_x"]:
                game["p_o"] = uid
                game["names"][uid] = sname
            elif uid != game["p_o"]:
                await event.answer("الدور للاعب O فقط.", alert=False)
                return
        board[idx] = turn
        win = check_xo_winner(board)
        if win == "DRAW":
            del ACTIVE_XO[gid]
            await event.edit("🤝 تعادل في لعبة اكس او!", buttons=xo_buttons(gid, board))
            return
        if win in ("X", "O"):
            winner_id = game["p_x"] if win == "X" else game["p_o"]
            winner_name = game["names"].get(winner_id, sname)
            add_points(event.chat_id, winner_id, winner_name, 4)
            del ACTIVE_XO[gid]
            await event.edit(f"🏆 فاز {winner_name} ({win}) في اكس او (+4 نقاط)!", buttons=xo_buttons(gid, board))
            return
        game["turn"] = "O" if turn == "X" else "X"
        next_label = "⭕" if game["turn"] == "O" else "❌"
        await event.edit(f"دور {next_label}", buttons=xo_buttons(gid, board))
        return

    if data == "menu_locks":
        status = "\n".join(f"{k}: {'🔒' if is_locked(event.chat_id, k) else '🔓'}" for k in LOCKS)
        await event.answer("حالة الأقفال معروضة في الرسالة.")
        await event.respond(status)
        return

    if data in ("menu_grp", "menu_bot", "menu_toggle", "menu_other"):
        await event.answer("تم فتح القائمة.", alert=False)
        await event.respond(f"⚙️ قائمة {data} جاهزة للاستخدام.")

async def main():
    if not BOT_TOKEN and not SESSION:
        raise RuntimeError("Missing BOT_TOKEN or SESSION")
    Thread(target=run_flask, daemon=True).start()
    if SESSION:
        await client.start()
    else:
        await client.start(bot_token=BOT_TOKEN)
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
