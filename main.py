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
import tempfile
import shutil
import threading
from collections import defaultdict
from flask import Flask
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.types import ChatBannedRights, ChannelParticipantsAdmins, DocumentAttributeAudio
from telethon.tl.functions.channels import EditBannedRequest, EditAdminRequest, GetFullChannelRequest
from telethon.tl.functions.messages import ExportChatInviteRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.errors import FloodWaitError, UserAdminInvalidError, ChatAdminRequiredError, MessageNotModifiedError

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

BOT_REPLIES = [
    "سم طال عمرك",
    "تفضل عمري",
    "وياك ياروحي",
    "اسمعك حياتي",
    "احجي شعندك",
    "شتريد",
]

BAD_WORDS = [
    "كحبه", "قحبه", "منيوك", "زبي", "طيزي", "كس امك", "ابن الكحبه",
    "عرص", "ديوث", "شرموط", "شرموطه", "لوطي", "مخنث", "كساختك",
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
            id_enabled INTEGER DEFAULT 1,
            global_id_enabled INTEGER DEFAULT 1,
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
            tag_global_enabled INTEGER DEFAULT 1,
            kickme_enabled INTEGER DEFAULT 1,
            promote_enabled INTEGER DEFAULT 1,
            ban_enabled INTEGER DEFAULT 1,
            strict_ban_enabled INTEGER DEFAULT 0,
            kick_enabled INTEGER DEFAULT 1,
            mute_enabled INTEGER DEFAULT 1,
            who_added_enabled INTEGER DEFAULT 1,
            youtube_enabled INTEGER DEFAULT 1,
            clean_enabled INTEGER DEFAULT 1,
            links_enabled INTEGER DEFAULT 1,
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
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS message_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_msg_logs_chat_time ON message_logs(chat_id, created_at);
        CREATE TABLE IF NOT EXISTS fun_lists (
            chat_id INTEGER,
            category TEXT,
            user_id INTEGER,
            PRIMARY KEY (chat_id, category, user_id)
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
        CREATE TABLE IF NOT EXISTS whispers (
            wid TEXT PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            from_id INTEGER NOT NULL,
            to_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS added_by (
            chat_id INTEGER,
            user_id INTEGER,
            adder_id INTEGER,
            PRIMARY KEY (chat_id, user_id)
        );
    """)
    new_cols = [
        ("id_enabled", "INTEGER DEFAULT 1"),
        ("global_id_enabled", "INTEGER DEFAULT 1"),
        ("tag_global_enabled", "INTEGER DEFAULT 1"),
        ("kickme_enabled", "INTEGER DEFAULT 1"),
        ("promote_enabled", "INTEGER DEFAULT 1"),
        ("strict_ban_enabled", "INTEGER DEFAULT 0"),
        ("who_added_enabled", "INTEGER DEFAULT 1"),
        ("youtube_enabled", "INTEGER DEFAULT 1"),
        ("clean_enabled", "INTEGER DEFAULT 1"),
        ("links_enabled", "INTEGER DEFAULT 1"),
    ]
    existing = {r["name"] for r in cur.execute("PRAGMA table_info(groups)").fetchall()}
    for col, cdef in new_cols:
        if col not in existing:
            cur.execute(f"ALTER TABLE groups ADD COLUMN {col} {cdef}")
    db.commit()


init_db()

# ------------------------------------------------------------------------------
# الرتب والأقفال والاختصارات وقوائم التسلية الخاصة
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

FUN_PROMO_MAP = {
    "رفع مطي": ("donkey", "الامطايه", "🫏"),
    "رف مطي": ("donkey", "الامطايه", "🫏"),
    "رفع هايشه": ("cow", "الهوايش", "🐄"),
    "رفع صخل": ("goat", "الصخول", "🐐"),
    "رفع خنزير": ("pig", "الخنازير", "🐖"),
    "رفع منغولي": ("mongol", "المنغوليين", "🤪"),
    "رفع اثول": ("fool", "الاثوليه", "🥴"),
    "رفع عفطي": ("afati", "العفطيه", "🤡"),
    "رفع غبي": ("stupid", "الاغبياء", "🧠"),
    "رفع طلي": ("ram", "الطليان", "🐏"),
    "رفع خبل": ("crazy", "الخبول", "🤯"),
    "رفع فاهي": ("bland", "الفاهين", "😐"),
}

FUN_LIST_TITLES = {cat: (title, ico) for cat, title, ico in FUN_PROMO_MAP.values()}

ALL_LOCKS = {
    "القناة": "channel", "قناة": "channel",
    "الصور": "photo", "صور": "photo",
    "الرابط": "links", "الروابط": "links", "روابط": "links",
    "الفشار": "badwords", "فشار": "badwords",
    "الدخول": "entry", "الاشعارات": "service",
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
    ("marry", "زواج/زوجني"), ("love", "نسبة الحب"), ("luck", "حظي"),
    ("iq", "ذكائي"), ("horoscope", "برجي"), ("poem", "شعر/دارمي"),
    ("joke", "نكتة"), ("advice", "نصيحة"), ("fact", "هل تعلم"),
    ("rate", "تقييم/شخصيتي"), ("ship", "توافق"), ("slap", "كف/طراق"),
    ("hug", "حضن"), ("compliment", "غزل/مدح"), ("proverb", "مثل عراقي"),
    ("donkey", "الامطايه"), ("cow", "الهوايش"), ("goat", "الصخول"),
    ("pig", "الخنازير"), ("mongol", "المنغوليين"), ("fool", "الاثوليه"),
    ("afati", "العفطيه"), ("stupid", "الاغبياء"), ("ram", "الطليان"),
    ("crazy", "الخبول"), ("bland", "الفاهين"),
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
    ("meanings", "معاني"), ("math", "رياضيات"), ("dice", "نرد"),
]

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
    "رزله": "هينة",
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
    "نرد": "نرد",
    "دارمي": "دارمي",
    "شعر": "شعر",
    "نكتة": "نكتة",
    "نكته": "نكتة",
    "غزل": "غزل",
    "مدح": "غزل",
    "حضن": "حضن",
    "كف": "كف",
    "طراق": "كف",
    "مثل": "مثل",
    "نصيحة": "نصيحة",
    "نصيحه": "نصيحة",
    "هل تعلم": "هل تعلم",
    "حظي": "حظي",
    "ذكائي": "ذكائي",
    "شخصيتي": "شخصيتي",
    "توافق": "توافق",
    "نسبة الحب": "نسبة الحب",
    "الصديق": "الصديق",
    "صديقي": "الصديق",
    "طلاق": "طلاق",
    "تحدي": "تحدي",
    "اتحداك": "اتحداك",
    "عواصم": "عواصم",
    "تفكيك": "تفكيك",
    "العكس": "العكس",
    "مختلف": "مختلف",
    "معاني": "معاني",
    "المليون": "المليون",
    "رياضيات": "رياضيات",
    "حجرة": "حجرة",
    "روليت": "روليت",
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

# ------------------------------------------------------------------------------
# قوائم التسلية والألعاب
# ------------------------------------------------------------------------------
KAT_TWEET = [
    "شنو أكثر شي يخليك ترتاح نفسياً؟",
    "لو رجع بيك الزمن 5 سنين، شنو أول شي تغيره؟",
    "آخر مرة ضحكت بيها من گلبك شوكت؟",
    "أكبر غلطة سويتها بحياتك وتعلمت منها؟",
    "شخص مستحيل تنسى معروفه وياك؟",
    "أكلة عراقية مستحيل تمل منها؟",
]
SARAHA_LIST = [
    "بصراحة، تغار من أحد بالكروب؟",
    "بصراحة، كم مرة حبيت حب حقيقي؟",
    "بصراحة، لو خيروك بين الفلوس والحب شتختار؟",
    "بصراحة، آخر رسالة دزيتها ولمنو جانت؟",
    "بصراحة، شنو الصفة اللي تكرهها بنفسك؟",
]
LO_KHAYAROK = [
    "لو خيروك: تعيش بدون نت سنة لو بدون تليفون شهر؟",
    "لو خيروك: تصير غني بس وحيد لو فقير بس محاط بالناس؟",
    "لو خيروك: تسافر لأي دولة بالعالم لو تاخذ سيارة أحلامك؟",
    "لو خيروك: تاكل باجة كل يوم لو تشرب چاي بدون شكر سنة؟",
]
RIDDLES = [
    ("شيء يمشي بلا رجلين ويبكي بلا عينين، شنو هو؟", "الغيم"),
    ("مدينة عراقية يُلقبها أهلها بالفيحاء، شنو هي؟", "البصرة"),
    ("نهر يلتقي بدجلة في القرنة، شنو اسمه؟", "الفرات"),
    ("ما هو الشيء الذي يكتب ولا يقرأ؟", "القلم"),
    ("ما هو الشيء الذي كلما أخذت منه كبر؟", "الحفرة"),
    ("له أسنان ولا يعض، شنو هو؟", "المشط"),
]
FLAGS_QUIZ = [
    ("🇮🇶", "العراق"), ("🇪🇬", "مصر"), ("🇸🇦", "السعودية"),
    ("🇯🇴", "الأردن"), ("🇸🇾", "سوريا"), ("🇱🇧", "لبنان"),
    ("🇰🇼", "الكويت"), ("🇶🇦", "قطر"), ("🇦🇪", "الإمارات"),
]
CAPITALS_QUIZ = [
    ("العراق", "بغداد"), ("مصر", "القاهرة"), ("السعودية", "الرياض"),
    ("الأردن", "عمان"), ("سوريا", "دمشق"), ("لبنان", "بيروت"),
    ("الكويت", "الكويت"), ("قطر", "الدوحة"), ("الإمارات", "ابوظبي"),
    ("اليابان", "طوكيو"), ("فرنسا", "باريس"), ("إيطاليا", "روما"),
]
MEANINGS_QUIZ = [
    ("الليث", "الاسد"), ("الغضنفر", "الاسد"), ("الهزبر", "الاسد"),
    ("الفيحاء", "البصرة"), ("الحدباء", "الموصل"), ("النجف الأشرف", "النجف"),
    ("اليم", "البحر"), ("الثريا", "النجم"),
]
MILLION_QUIZ = [
    ("ما هو أكبر محيط في العالم؟", "الهادئ"),
    ("كم عدد قارات العالم؟", "7"),
    ("من هو مؤسس علم الجبر؟", "الخوارزمي"),
    ("ما هي عملة العراق الرسمية؟", "الدينار"),
    ("أين تقع الأهرامات؟", "مصر"),
]
FAST_WORDS = ["بغداد", "العراق", "برمجة", "تيليكرام", "دجلة", "الفرات", "بصرة", "موصل", "كركوك", "اربيل"]
DIFF_QUIZ = [
    ("🍎 🍎 🍎 🍏 🍎", "🍏"),
    ("⚽ ⚽ 🏀 ⚽ ⚽", "🏀"),
    ("😀 😀 😀 😅 😀", "😅"),
    ("🐱 🐱 🐶 🐱 🐱", "🐶"),
]
DUA_LIST = [
    "اللهم ارزقنا راحة البال وسعة الرزق.",
    "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة.",
    "اللهم احفظنا ووفقنا لكل خير واجعل القادم أجمل.",
    "اللهم اشرح صدورنا ويسر أمورنا.",
]
QUOTE_LIST = [
    "كن لنفسك سنداً، فالعالم لا يقف على أحد.",
    "الهدوء لغة الأقوياء.",
    "لا تتوقف عندما تتعب، توقف عندما تنتهي.",
    "البساطة قمة الأناقة.",
]
POEMS_LIST = [
    "يمه الدنيا دارت بيّه وگلت يهون\nوتالي طلع تعبي گدامهم ميهون",
    "لا تشكي للناس جرحاً أنت صاحبه\nلا يؤلم الجرح إلا من به ألمُ",
    "أريدك دوم سالم يا غالي\nوتظل ضحكتك مرسومة ابالي",
    "على گد المحبة انطيك روحي\nوإذا تزعل، عليّ تكثر جروحي",
]
JOKES_LIST = [
    "واحد گال لأبوه: يابه أريد أتزوج وحدة ذكية. گاله: روح لك أنت غبي ما تقبل بيك 😂",
    "محشش سألوه: شنو الفرق بين الصيف والشتاء؟ گال: بالصيف نحتر وبالشتاء نبرد 😅",
    "واحد راح للدكتور گاله: دكتور أنسى هواية. گاله: من شوكت؟ گاله: شنو من شوكت؟ 😂",
    "طالب سأله الأستاذ: ليش متأخر؟ گاله: حلمت أسافر وراحت عليّ النومة 😆",
]
ROAST_LIST = [
    "روح اشرب مي وارجع 😂",
    "خفف علينا يا ملك الكيبورد 💀",
    "أنت تحتاج تحديث نسخة مو بس رد 😅",
    "سوالفك تنفع تشتغل بيها بودكاست نوم 😴",
    "ترا الشبكة ضعيفة مو بس عندك، حتى بأفكارك 🤣",
]
COMPLIMENT_LIST = [
    "وجودك بالكروب ينطي طاقة إيجابية حلوة 🌹",
    "أخلاقك وذوقك يشهد إلهن الكل ✨",
    "ضحكتك تسوى الدنيا وما بيها 😊",
    "والله إنك ذهب أصلي ما ينباع 💎",
]
PROVERBS_LIST = [
    "الباب اللي يجيك منه الريح سده واستريح.",
    "مد رجليك على گد لحافك.",
    "اللي يگلك مالي شغل، هو أول واحد يشتغل.",
    "الجمل ما يشوف حدبته.",
    "عصفور باليد ولا عشرة على الشجرة.",
]
ADVICE_LIST = [
    "نام زين، اشرب مي، ولا تخلي أحد يأثر على نفسيتك.",
    "اختار الناس اللي تفرح لفرحك مو بس توگف بمصيبتك.",
    "الوقت اللي تضيعه على أشياء تافهة ما يرجع.",
    "تعلم مهارة جديدة اليوم تنفعك باچر.",
]
FACTS_LIST = [
    "هل تعلم أن قلب الأخطبوط يحتوي على 3 قلوب؟",
    "هل تعلم أن العسل هو الطعام الوحيد الذي لا يفسد أبداً؟",
    "هل تعلم أن العراق يُعرف تاريخياً باسم بلاد الرافدين؟",
    "هل تعلم أن الفضاء صامت تماماً لأنه لا يوجد هواء لنقل الصوت؟",
]
CHALLENGE_LIST = [
    "تحدي: اكتب 3 جمل بدون استخدام حرف الألف (أ/ا)!",
    "تحدي: غيّر اسمك بالكروب لمدة ساعة إلى (أستاذ التحديات)!",
    "تحدي: مدح أول شخص يكتب بعدك برسالة لطيفة!",
    "تحدي: اكتب اسم 5 مدن عراقية برسالة وحدة خلال 10 ثواني!",
]
DARE_LIST = [
    "اتحداك تگول آخر شي بحثت عنه بالإنترنت!",
    "اتحداك ترسل آخر إيموجي استخدمته 5 مرات!",
    "اتحداك تكتب رسالة حلوة لشخص غالي عليك!",
]
HOROSCOPE_LIST = [
    ("الحمل ♈", "يومك فيه أخبار حلوة، خليك متفائل."),
    ("الثور ♉", "هدوءك اليوم هو سر نجاحك."),
    ("الجوزاء ♊", "مكالمة أو رسالة رح تفرحك."),
    ("السرطان ♋", "ركّز على أولوياتك وتجنب الجدال."),
    ("الأسد ♌", "ثقتك بنفسك تلفت الانتباه."),
    ("العذراء ♍", "ترتيب يومك يسهّل عليك كل شي."),
    ("الميزان ♎", "توازنك يخلصك من موقف محرج."),
    ("العقرب ♏", "حدسك قوي اليوم، اسمعله."),
    ("القوس ♐", "طاقة إيجابية وتغيير جو جميل."),
    ("الجدي ♑", "جهدك ما يضيع، القادم أحسن."),
    ("الدلو ♒", "فكرة جديدة تفتحلك باب خير."),
    ("الحوت ♓", "الراحة النفسية أهم من أي شي."),
]

active_games = {}
active_riddle_game = {}
active_flag_game = {}
active_fast_game = {}
xo_games = {}
pending_whispers = {}
pending_id_wizard = {}
awaiting_custom_id = set()
pending_reply_wizard = {}
pending_alias_wizard = {}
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


def is_xo_trigger(raw_text: str, cmd_text: str) -> bool:
    t = normalize_text(raw_text).lower()
    c = normalize_text(cmd_text).lower()
    return t in ("اكس او", "أكس او", "xo") or c in ("اكس او", "أكس او", "xo")


def mention_user(user) -> str:
    name = (getattr(user, "first_name", None) or "مستخدم").replace("[", "").replace("]", "")
    return f"[{name}](tg://user?id={user.id})"


def cache_user_profile(user):
    if not user or not getattr(user, "id", None):
        return
    uname = (getattr(user, "username", None) or "").strip()
    fname = (getattr(user, "first_name", None) or "").strip()
    cur.execute("""
        INSERT INTO user_profiles (user_id, username, first_name)
        VALUES (?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = CASE WHEN ? != '' THEN ? ELSE username END,
            first_name = CASE WHEN ? != '' THEN ? ELSE first_name END
    """, (user.id, uname, fname, uname, uname, fname, fname))
    db.commit()


async def format_user_username_or_ref(user_id: int) -> str:
    row = cur.execute("SELECT username, first_name FROM user_profiles WHERE user_id=?", (user_id,)).fetchone()
    if row and row["username"]:
        return f"@{row['username'].lstrip('@')}"
    try:
        ent = await client.get_entity(user_id)
        cache_user_profile(ent)
        if getattr(ent, "username", None):
            return f"@{ent.username.lstrip('@')}"
        fname = (getattr(ent, "first_name", None) or "").strip()
        if fname:
            return f"[{fname}](tg://user?id={user_id})"
    except Exception:
        pass
    if row and row["first_name"]:
        return f"[{row['first_name']}](tg://user?id={user_id})"
    return f"`{user_id}`"


def record_message_log(chat_id: int, user_id: int):
    now = time.time()
    cutoff = now - 86400.0
    cur.execute("INSERT INTO message_logs (chat_id, user_id, created_at) VALUES (?,?,?)", (chat_id, user_id, now))
    cur.execute("DELETE FROM message_logs WHERE created_at < ?", (cutoff - 3600.0,))
    db.commit()


def get_trend_24h(chat_id: int, limit: int = 10):
    cutoff = time.time() - 86400.0
    rows = cur.execute("""
        SELECT user_id, COUNT(*) AS cnt
        FROM message_logs
        WHERE chat_id=? AND created_at >= ?
        GROUP BY user_id
        ORDER BY cnt DESC
        LIMIT ?
    """, (chat_id, cutoff, limit)).fetchall()
    return [(r["user_id"], r["cnt"]) for r in rows]


def check_xo_winner(board):
    lines = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),
        (0, 3, 6), (1, 4, 7), (2, 5, 8),
        (0, 4, 8), (2, 4, 6),
    ]
    for a, b, c in lines:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(board):
        return "DRAW"
    return None


def build_xo_board_buttons(gid: str, board, locked: bool = False):
    rows = []
    for r in range(3):
        row_btns = []
        for c in range(3):
            idx = r * 3 + c
            cell = board[idx]
            label = "❌" if cell == "X" else ("⭕" if cell == "O" else "⬜")
            data = b"xo:noop" if (locked or cell) else f"xo:move:{gid}:{idx}".encode()
            row_btns.append(Button.inline(label, data))
        rows.append(row_btns)
    return rows


def save_whisper(wid: str, chat_id: int, from_id: int, to_id: int, message: str):
    cur.execute(
        "REPLACE INTO whispers (wid, chat_id, from_id, to_id, message, created_at) VALUES (?,?,?,?,?,?)",
        (wid, chat_id, from_id, to_id, message, time.time()),
    )
    db.commit()


def get_whisper(wid: str):
    return cur.execute("SELECT * FROM whispers WHERE wid=?", (wid,)).fetchone()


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
    elif global_tpl and cfg.get("global_id_enabled", 1) == 1:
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


def _resolve_cookies_file() -> str | None:
    env_path = os.getenv("YT_COOKIES_FILE", "").strip()
    if env_path and os.path.exists(env_path):
        return env_path
    cookies_txt = os.getenv("YT_COOKIES", "").strip()
    if cookies_txt:
        fd, path = tempfile.mkstemp(prefix="yt_cookies_", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(cookies_txt)
        return path
    return None


def _download_yt_audio_sync(query: str, out_dir: str) -> tuple[str | None, str]:
    try:
        import yt_dlp
    except Exception:
        return None, "مكتبة yt-dlp غير مثبتة."

    cookie_path = _resolve_cookies_file()
    cleanup_cookie = bool(cookie_path and not os.getenv("YT_COOKIES_FILE"))
    try:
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
        if cookie_path:
            ydl_opts["cookiefile"] = cookie_path

        target = query if query.startswith(("http://", "https://")) else f"ytsearch1:{query}"
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(target, download=True)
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
        return None, str(exc)
    finally:
        if cleanup_cookie and cookie_path and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except Exception:
                pass


async def send_youtube_audio(chat_id: int, reply_to_id: int, query: str, status_msg):
    tmp_dir = tempfile.mkdtemp(prefix="yt_audio_")
    try:
        loop = asyncio.get_running_loop()
        audio_path, title = await loop.run_in_executor(None, _download_yt_audio_sync, query, tmp_dir)
        if not audio_path:
            try:
                await status_msg.edit(f"❌ فشل جلب الصوت من يوتيوب: {title}")
            except MessageNotModifiedError:
                pass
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


async def get_target_user(event, arg: str = ""):
    reply = await event.get_reply_message()
    if reply and reply.sender_id:
        try:
            ent = await client.get_entity(reply.sender_id)
            cache_user_profile(ent)
            return ent
        except Exception:
            return None
    if arg:
        target = arg.strip().split()[0]
        try:
            ent = await client.get_entity(int(target) if target.isdigit() else target)
            cache_user_profile(ent)
            return ent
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
        "لعرض أوامر حماية المجموعة، مثل قفل الصور، الروابط، الفيديو، الدخول، الفشار، وغيرها من وسائل التحكم الأمنية.\n\n"
        "• تفعيل / تعطيل 🌀\n"
        "لعرض أوامر تفعيل أو تعطيل ميزات البوت، مثل الترحيب، الايدي، الردود، الكتم، الحظر، التحشيش، اليوتيوب، وغيرها.\n\n"
        "• إعدادات المجموعة 🔨\n"
        "لعرض أوامر إدارة المجموعة، مثل تغيير الايدي، تعيين رابط، حذف الرتب، اعدادات التسلية والألعاب والمضاد.\n\n"
        "• إعدادات البوت ⚙️\n"
        "لعرض أوامر إعداد وتخصيص البوت، مثل البوتات، اعلان البوت، قائمة المنع، نجم اليوم، وغيرها.\n\n"
        "• إعدادات أخرى 🛠️\n"
        "لعرض أوامر إضافية مفيدة، مثل رابط الحذف، رتبتي، اسمي، ردود المدير، وحذف الرتب المتقدمة."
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
        "↱ الستوري\n↱ التشويش\n↱ الملصق المميز\n↱ التوجيه\n↱ المعرفات\n"
        "↱ التاج\n↱ البصمات\n↱ الصوت\n↱ الملفات\n↱ الجهات\n↱ الموقع\n"
        "↱ البوتات\n↱ الدردشة\n↱ الكل"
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
    for i in range(0, len(FUN_ITEMS), 2):
        row = []
        for key, label in FUN_ITEMS[i:i + 2]:
            mark = "✓" if is_fun_enabled(chat_id, key) else "✕"
            row.append(Button.inline(f"{label} {mark}", f"fun_t:{key}".encode()))
        rows.append(row)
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
# الخاص: الهمسة + قائمة التحديثات للمطور الأساسي @C5_SC
# ------------------------------------------------------------------------------
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def private_handler(event):
    txt = (event.raw_text or "").strip()
    clean = normalize_text(txt)
    sender = await event.get_sender()
    if sender:
        cache_user_profile(sender)

    if sender and sender.id in pending_whispers and not clean.startswith("/"):
        req = pending_whispers.pop(sender.id)
        if not txt:
            await event.reply("❌ اكتب نص الهمسة بشكل صحيح.")
            return
        wid = f"w_{req['chat_id']}_{sender.id}_{int(time.time() * 1000)}"
        save_whisper(wid, req["chat_id"], sender.id, req["to_id"], txt)
        try:
            to_user = await client.get_entity(req["to_id"])
            cache_user_profile(to_user)
            to_mention = mention_user(to_user)
        except Exception:
            to_mention = f"`{req['to_id']}`"
        await client.send_message(
            req["chat_id"],
            f"💌 همسة من {mention_user(sender)} إلى {to_mention}:",
            buttons=[[Button.inline("فتح الهمسة 🤫", f"whisper:{wid}".encode())]],
        )
        await event.reply("✅ تم إرسال همستك إلى المجموعة بنجاح.")
        return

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
        cache_user_profile(sender)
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
        for u in users:
            cache_user_profile(u)
        adder = await event.get_added_by()
        if adder:
            cache_user_profile(adder)
        if adder and event.user_added:
            cur.execute("""
                INSERT INTO group_invites (chat_id, user_id, invited) VALUES (?,?,?)
                ON CONFLICT(chat_id, user_id) DO UPDATE SET invited = invited + ?
            """, (chat_id, adder.id, len(users), len(users)))
            for u in users:
                cur.execute("REPLACE INTO added_by (chat_id, user_id, adder_id) VALUES (?,?,?)", (chat_id, u.id, adder.id))
            db.commit()
        adder_rank = get_user_rank(chat_id, adder)
        chat = await event.get_chat()

        if get_lock(chat_id, "entry") and adder_rank < 2:
            for u in users:
                if not getattr(u, "is_self", False):
                    try:
                        await client(EditBannedRequest(chat_id, u.id, ChatBannedRights(until_date=None, view_messages=True)))
                        await client(EditBannedRequest(chat_id, u.id, ChatBannedRights(until_date=None)))
                    except Exception:
                        pass
            try:
                await event.delete()
            except Exception:
                pass
            return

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

    if cfg.get("night_mode") == 1:
        hour = time.localtime().tm_hour
        if 0 <= hour < 6:
            await msg.delete(); return True

    if get_lock(chat_id, "badwords") and raw_text:
        low = raw_text.lower()
        if any(w in low for w in BAD_WORDS):
            await msg.delete(); return True

    if msg.photo and get_lock(chat_id, "photo") and not is_anti_media_allowed(chat_id, "photo"):
        await msg.delete(); return True
    if msg.fwd_from and get_lock(chat_id, "forward") and not is_anti_media_allowed(chat_id, "forward"):
        await msg.delete(); return True
    if msg.contact and get_lock(chat_id, "contact") and not is_anti_media_allowed(chat_id, "contact"):
        await msg.delete(); return True
    if msg.document and get_lock(chat_id, "document") and not is_anti_media_allowed(chat_id, "document"):
        await msg.delete(); return True
    if msg.audio and get_lock(chat_id, "audio") and not is_anti_media_allowed(chat_id, "audio"):
        await msg.delete(); return True
    if msg.voice and get_lock(chat_id, "voice"):
        await msg.delete(); return True
    if msg.gif and get_lock(chat_id, "animation") and not is_anti_media_allowed(chat_id, "animation"):
        await msg.delete(); return True
    if msg.video and get_lock(chat_id, "video") and not is_anti_media_allowed(chat_id, "video"):
        await msg.delete(); return True
    if getattr(msg, "video_note", None) and get_lock(chat_id, "video") and not is_anti_media_allowed(chat_id, "videonote"):
        await msg.delete(); return True
    if msg.sticker and get_lock(chat_id, "sticker") and not is_anti_media_allowed(chat_id, "sticker"):
        await msg.delete(); return True
    if msg.geo and get_lock(chat_id, "location"):
        await msg.delete(); return True
    if getattr(msg, "story", None) and get_lock(chat_id, "story") and not is_anti_media_allowed(chat_id, "story"):
        await msg.delete(); return True
    if getattr(msg, "web_preview", None) and get_lock(chat_id, "links") and not is_anti_media_allowed(chat_id, "webpage"):
        await msg.delete(); return True
    if getattr(msg, "buttons", None) and get_lock(chat_id, "noise") and not is_anti_media_allowed(chat_id, "buttons"):
        await msg.delete(); return True

    has_spoiler = False
    if msg.entities:
        for ent in msg.entities:
            if type(ent).__name__ == "MessageEntitySpoiler":
                has_spoiler = True
                break

    checks = [
        get_lock(chat_id, "chat"),
        get_lock(chat_id, "channel") and getattr(msg, "post", False) and not is_anti_media_allowed(chat_id, "channel_post"),
        get_lock(chat_id, "links") and not is_anti_media_allowed(chat_id, "links") and bool(re.search(r"(https?://|t\.me/|www\.)", raw_text, re.I)),
        get_lock(chat_id, "usernames") and "@" in raw_text,
        get_lock(chat_id, "mention") and msg.mentioned,
        get_lock(chat_id, "longmsg") and len(raw_text) > 800,
        get_lock(chat_id, "spoiler") and has_spoiler,
        get_lock(chat_id, "noise") and bool(re.search(r"([a-zA-Z0-9\u0600-\u06FF])\1{7,}", raw_text)),
        get_lock(chat_id, "persian") and bool(re.search(r"[پچژگیک]", raw_text)),
        get_lock(chat_id, "english") and bool(re.search(r"[A-Za-z]{4,}", raw_text)),
    ]
    if any(checks):
        await msg.delete(); return True

    if get_lock(chat_id, "flood"):
        now = time.time()
        key = (chat_id, user_id)
        flood_tracker[key] = [t for t in flood_tracker[key] if now - t < float(cfg["flood_window"] or 3.0)]
        flood_tracker[key].append(now)
        if len(flood_tracker[key]) >= int(cfg["flood_limit"] or 4):
            await msg.delete()
            return True
    return False


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
async def group_engine(event):
    global muted_chat_global
    chat_id = event.chat_id
    sender = await event.get_sender()
    if not sender:
        return

    cache_user_profile(sender)
    chat = await event.get_chat()
    ensure_group(chat_id, getattr(chat, "title", ""))
    add_stats(chat_id, sender.id, msgs=1)
    record_message_log(chat_id, sender.id)

    raw_text = normalize_text(event.raw_text)
    rank = get_user_rank(chat_id, sender)
    cmd_text = resolve_alias(chat_id, raw_text)
    cfg = get_group_cfg(chat_id)

    # --------------------------------------------------------------------------
    # معالجات الحوار التفاعلي (اضف رد / اضف امر / تعين الايدي)
    # --------------------------------------------------------------------------
    wiz_key = (chat_id, sender.id)

    if wiz_key in awaiting_custom_id and rank >= 2:
        awaiting_custom_id.discard(wiz_key)
        get_id_template(chat_id)
        cur.execute("UPDATE id_templates SET custom_template=? WHERE chat_id=?", (event.raw_text or "", chat_id))
        db.commit()
        await event.reply("✅ تم تعيين كليشة الايدي بنجاح.")
        return

    if wiz_key in pending_reply_wizard and rank >= 3:
        st = pending_reply_wizard[wiz_key]
        if raw_text in ("الغاء", "إلغاء", "/cancel"):
            pending_reply_wizard.pop(wiz_key, None)
            await event.reply("❌ تم إلغاء إضافة الرد.")
            return
        if st["step"] == "ask_name":
            if not raw_text:
                await event.reply("❌ اكتب اسم الرد بشكل صحيح.")
                return
            st["trigger"] = raw_text
            st["step"] = "ask_response"
            await event.reply("ماذا تريد ان يكون الرد")
            return
        if st["step"] == "ask_response":
            resp_val = (event.raw_text or "").strip()
            if not resp_val:
                await event.reply("❌ اكتب نص الرد بشكل صحيح.")
                return
            trig = st["trigger"]
            pending_reply_wizard.pop(wiz_key, None)
            cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig, resp_val))
            db.commit()
            await event.reply(f"✅ تم حفظ الرد: **{trig}**")
            return

    if wiz_key in pending_alias_wizard and rank >= 3:
        st = pending_alias_wizard[wiz_key]
        if raw_text in ("الغاء", "إلغاء", "/cancel"):
            pending_alias_wizard.pop(wiz_key, None)
            await event.reply("❌ تم إلغاء إضافة الأمر.")
            return
        if st["step"] == "ask_full":
            if not raw_text:
                await event.reply("❌ اكتب الأمر الأصلي بشكل صحيح.")
                return
            st["full_cmd"] = raw_text
            st["step"] = "ask_short"
            await event.reply("ماذا تريد ان يكون الامر المختصر")
            return
        if st["step"] == "ask_short":
            short_c = raw_text
            if not short_c:
                await event.reply("❌ اكتب الأمر المختصر بشكل صحيح.")
                return
            full_c = st["full_cmd"]
            pending_alias_wizard.pop(wiz_key, None)
            cur.execute("REPLACE INTO aliases (chat_id, short_cmd, full_cmd) VALUES (?,?,?)", (chat_id, short_c, full_c))
            db.commit()
            await event.reply(f"✅ تم حفظ الأمر `{short_c}` كبديل لـ `{full_c}`")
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

    # --------------------------------------------------------------------------
    # أوامر التفعيل والتعطيل
    # --------------------------------------------------------------------------
    toggle_map = {
        "تفعيل الردود": ("replies_enabled", 1, "✅ تم تفعيل الردود."),
        "تعطيل الردود": ("replies_enabled", 0, "⛔ تم تعطيل الردود."),
        "تفعيل الكتم": ("mute_enabled", 1, "✅ تم تفعيل الكتم."),
        "تعطيل الكتم": ("mute_enabled", 0, "⛔ تم تعطيل الكتم."),
        "تفعيل الحظر": ("ban_enabled", 1, "✅ تم تفعيل الحظر."),
        "تعطيل الحظر": ("ban_enabled", 0, "⛔ تم تعطيل الحظر."),
        "تفعيل الحظر المحدد": ("strict_ban_enabled", 1, "✅ تم تفعيل الحظر المحدد."),
        "تعطيل الحظر المحدد": ("strict_ban_enabled", 0, "⛔ تم تعطيل الحظر المحدد."),
        "تفعيل الطرد": ("kick_enabled", 1, "✅ تم تفعيل الطرد."),
        "تعطيل الطرد": ("kick_enabled", 0, "⛔ تم تعطيل الطرد."),
        "تفعيل الوضع الليلي": ("night_mode", 1, "🌙 تم تفعيل الوضع الليلي (12 ص - 6 ص)."),
        "تعطيل الوضع الليلي": ("night_mode", 0, "☀️ تم تعطيل الوضع الليلي."),
        "تفعيل الهمسة": ("whisper_enabled", 1, "✅ تم تفعيل الهمسة."),
        "تعطيل الهمسة": ("whisper_enabled", 0, "⛔ تم تعطيل الهمسة."),
        "تفعيل ردود البوت": ("bot_replies", 1, "✅ تم تفعيل ردود البوت."),
        "تعطيل ردود البوت": ("bot_replies", 0, "⛔ تم تعطيل ردود البوت."),
        "تفعيل المضاد": ("anti_nuke", 1, "🛡️ تم تفعيل المضاد."),
        "تعطيل المضاد": ("anti_nuke", 0, "⛔ تم تعطيل المضاد."),
        "تفعيل الترحيب": ("welcome_enabled", 1, "✅ تم تفعيل الترحيب."),
        "تعطيل الترحيب": ("welcome_enabled", 0, "⛔ تم تعطيل الترحيب."),
        "تفعيل الترحيب الثانوي": ("welcome2_enabled", 1, "✅ تم تفعيل الترحيب الثانوي."),
        "تعطيل الترحيب الثانوي": ("welcome2_enabled", 0, "⛔ تم تعطيل الترحيب الثانوي."),
        "تفعيل الايدي": ("id_enabled", 1, "✅ تم تفعيل الأيدي."),
        "تعطيل الايدي": ("id_enabled", 0, "⛔ تم تعطيل الأيدي."),
        "تفعيل الايدي العام": ("global_id_enabled", 1, "✅ تم تفعيل الأيدي العام."),
        "تعطيل الايدي العام": ("global_id_enabled", 0, "⛔ تم تعطيل الأيدي العام."),
        "تفعيل الايدي بالصوره": ("id_photo", 1, "✅ تم تفعيل صورة الأيدي."),
        "تعطيل الايدي بالصوره": ("id_photo", 0, "⛔ تم تعطيل صورة الأيدي."),
        "تفعيل التحقق": ("verify_mode", 1, "✅ تم تفعيل التحقق."),
        "تعطيل التحقق": ("verify_mode", 0, "⛔ تم تعطيل التحقق."),
        "تفعيل التحشيش": ("fun_mode", 1, "✅ تم تفعيل التحشيش والتسلية."),
        "تعطيل التحشيش": ("fun_mode", 0, "⛔ تم تعطيل التحشيش والتسلية."),
        "تفعيل التنظيف": ("clean_enabled", 1, "✅ تم تفعيل التنظيف."),
        "تعطيل التنظيف": ("clean_enabled", 0, "⛔ تم تعطيل التنظيف."),
        "تفعيل الرفع": ("promote_enabled", 1, "✅ تم تفعيل أوامر الرفع."),
        "تعطيل الرفع": ("promote_enabled", 0, "⛔ تم تعطيل أوامر الرفع."),
        "تفعيل الرابط": ("links_enabled", 1, "✅ تم تفعيل أمر الرابط."),
        "تعطيل الرابط": ("links_enabled", 0, "⛔ تم تعطيل أمر الرابط."),
        "تفعيل اليوتيوب": ("youtube_enabled", 1, "✅ تم تفعيل اليوتيوب."),
        "تعطيل اليوتيوب": ("youtube_enabled", 0, "⛔ تم تعطيل اليوتيوب."),
        "تفعيل اطردني": ("kickme_enabled", 1, "✅ تم تفعيل أمر اطردني."),
        "تعطيل اطردني": ("kickme_enabled", 0, "⛔ تم تعطيل أمر اطردني."),
        "تفعيل تاك عام": ("tag_global_enabled", 1, "✅ تم تفعيل التاك العام."),
        "تعطيل تاك عام": ("tag_global_enabled", 0, "⛔ تم تعطيل التاك العام."),
        "تفعيل تاك للكل": ("tag_all_enabled", 1, "✅ تم تفعيل تاك للكل."),
        "تعطيل تاك للكل": ("tag_all_enabled", 0, "⛔ تم تعطيل تاك للكل."),
        "تفعيل منو ضافني": ("who_added_enabled", 1, "✅ تم تفعيل أمر منو ضافني."),
        "تعطيل منو ضافني": ("who_added_enabled", 0, "⛔ تم تعطيل أمر منو ضافني."),
        "تفعيل المسح التلقائي": ("auto_delete_enabled", 1, "✅ تم تفعيل المسح التلقائي."),
        "تعطيل المسح التلقائي": ("auto_delete_enabled", 0, "⛔ تم تعطيل المسح التلقائي."),
        "تفعيل المسح التلقائي بالوقت": ("auto_delete_enabled", 1, "✅ تم تفعيل المسح التلقائي بالوقت."),
        "تعطيل المسح التلقائي بالوقت": ("auto_delete_enabled", 0, "⛔ تم تعطيل المسح التلقائي بالوقت."),
    }
    if cmd_text in toggle_map and rank >= 3:
        col, val, msg_txt = toggle_map[cmd_text]
        cur.execute(f"UPDATE groups SET {col}=? WHERE chat_id=?", (val, chat_id))
        db.commit()
        await event.reply(msg_txt)
        return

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

    # --------------------------------------------------------------------------
    # لعبة إكس أو (XO) التفاعلية بالأزرار الشفافة
    # --------------------------------------------------------------------------
    if is_xo_trigger(raw_text, cmd_text) and is_game_enabled(chat_id, "xo"):
        gid = f"{chat_id}_{sender.id}_{event.id}"
        xo_games[gid] = {
            "chat_id": chat_id,
            "x_id": sender.id,
            "x_name": (getattr(sender, "first_name", None) or "لاعب").strip(),
            "o_id": None,
            "o_name": "",
            "turn": "X",
            "board": [""] * 9,
            "done": False,
        }
        sender_ref = mention_user(sender)
        await event.reply(
            f"اريد يلعب اكس او منو يجي ضدي ( {sender_ref} )",
            buttons=[[Button.inline("العب اكس او", f"xo:join:{gid}".encode())]],
        )
        return

    # --------------------------------------------------------------------------
    # فحص إجابات الألعاب التفاعلية
    # --------------------------------------------------------------------------
    if chat_id in active_games:
        g = active_games[chat_id]
        if raw_text.strip().lower() == str(g["answer"]).strip().lower():
            active_games.pop(chat_id, None)
            add_stats(chat_id, sender.id, pts=g["points"], coins=g["coins"])
            await event.reply(f"{g['label']} {mention_user(sender)}! الجواب الصحيح: **{g['answer']}** (+{g['points']} نقطة، +{g['coins']} عملة)")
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

    # --------------------------------------------------------------------------
    # أوامر اطردني ومنو ضافني
    # --------------------------------------------------------------------------
    if cmd_text == "اطردني" and cfg.get("kickme_enabled", 1) == 1:
        if rank >= 2:
            await event.reply("❌ ما أكدر أطردك لأنك من الإدارة.")
            return
        try:
            await client(EditBannedRequest(chat_id, sender.id, ChatBannedRights(until_date=None, view_messages=True)))
            await client(EditBannedRequest(chat_id, sender.id, ChatBannedRights(until_date=None)))
            await event.reply(f"👋 تم طردك بناءً على طلبك {mention_user(sender)}.")
        except Exception:
            await event.reply("تحقق من صلاحيات البوت.")
        return

    if cmd_text == "منو ضافني" and cfg.get("who_added_enabled", 1) == 1:
        row = cur.execute("SELECT adder_id FROM added_by WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        if row:
            try:
                adder = await client.get_entity(row["adder_id"])
                cache_user_profile(adder)
                await event.reply(f"🙋 اللي ضافك هو: {mention_user(adder)}")
            except Exception:
                await event.reply(f"🙋 اللي ضافك آيديه: `{row['adder_id']}`")
        else:
            await event.reply("🤷‍♂️ ما مسجل منو ضافك (ممكن دخلت من الرابط).")
        return

    # --------------------------------------------------------------------------
    # أوامر التسلية والتحشيش العراقية الكاملة + قوائم الرفع الخاص
    # --------------------------------------------------------------------------
    if cfg.get("fun_mode", 1) == 1:
        for p_cmd, (cat, title, ico) in FUN_PROMO_MAP.items():
            if cmd_text.startswith(p_cmd) and is_fun_enabled(chat_id, cat):
                target = await get_target_user(event, cmd_text[len(p_cmd):])
                if not target:
                    await event.reply(f"{ico} رد على الشخص الذي تريد رفعه {p_cmd.replace('رفع ', '').replace('رف ', '')}.")
                    return
                cur.execute("REPLACE INTO fun_lists (chat_id, category, user_id) VALUES (?,?,?)", (chat_id, cat, target.id))
                db.commit()
                await event.reply(f"{ico} تم رفع {mention_user(target)} إلى قائمة **{title}**!")
                return

        title_to_cat = {v[1]: k for k, v in FUN_PROMO_MAP.items()}
        if cmd_text in title_to_cat:
            cat = title_to_cat[cmd_text]
            title, ico = FUN_LIST_TITLES[cat]
            rows = cur.execute("SELECT user_id FROM fun_lists WHERE chat_id=? AND category=?", (chat_id, cat)).fetchall()
            if not rows:
                await event.reply(f"{ico} قائمة **{title}** فارغة حالياً.")
                return
            refs = [await format_user_username_or_ref(r["user_id"]) for r in rows]
            await event.reply(f"{ico} قائمة **{title}**:\n" + "\n".join(f"• {x}" for x in refs))
            return

        if cmd_text == "ترند" and is_fun_enabled(chat_id, "trend"):
            top_users = get_trend_24h(chat_id, limit=10)
            if not top_users:
                await event.reply("✨ ترند اليوم✨\nلا يوجد تفاعل مسجل خلال آخر 24 ساعة.")
                return
            lines = ["✨ ترند اليوم✨"]
            for idx, (uid, cnt) in enumerate(top_users, start=1):
                ref = await format_user_username_or_ref(uid)
                lines.append(f"{idx}. {ref} — {cnt} رسالة")
            await event.reply("\n".join(lines))
            return
        if cmd_text == "حساب العمر" and is_fun_enabled(chat_id, "age"):
            await event.reply(f"🎂 عمرك التقديري: **{random.randint(15, 30)}** سنة"); return
        if cmd_text == "نداء" and is_fun_enabled(chat_id, "call"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"📣 نداء إلى {mention_user(target)}!"); return
        if cmd_text == "هينة" and is_fun_enabled(chat_id, "roast"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"🔥 {mention_user(target)} — {random.choice(ROAST_LIST)}"); return
        if cmd_text == "بوسه" and is_fun_enabled(chat_id, "kiss"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"💋 أحلى بوسة لـ {mention_user(target)}"); return
        if cmd_text == "حضن" and is_fun_enabled(chat_id, "hug"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"🤗 أحلى حضن دافي لـ {mention_user(target)}"); return
        if cmd_text == "كف" and is_fun_enabled(chat_id, "slap"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"✋ طراااااق طير {mention_user(target)}!"); return
        if cmd_text == "غزل" and is_fun_enabled(chat_id, "compliment"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"💖 {mention_user(target)} — {random.choice(COMPLIMENT_LIST)}"); return
        if cmd_text == "زواج" and is_fun_enabled(chat_id, "marry"):
            target = await get_target_user(event, "")
            if target and target.id != sender.id:
                cur.execute("REPLACE INTO marriages (chat_id, user1, user2) VALUES (?,?,?)", (chat_id, sender.id, target.id))
                db.commit()
                await event.reply(f"💍 تم عقد قران {mention_user(sender)} و {mention_user(target)} بالرفاه والبنين!")
                return
            await event.reply(f"💍 رد على شخص حتى تخطبه يا {mention_user(sender)}!"); return
        if cmd_text == "طلاق" and is_fun_enabled(chat_id, "marry"):
            cur.execute("DELETE FROM marriages WHERE chat_id=? AND (user1=? OR user2=?)", (chat_id, sender.id, sender.id))
            db.commit()
            await event.reply(f"💔 تم الطلاق بنجاح يا {mention_user(sender)}."); return
        if cmd_text in ("نسبة الحب", "توافق") and is_fun_enabled(chat_id, "love"):
            target = await get_target_user(event, "") or sender
            pct = random.randint(1, 100)
            await event.reply(f"❤️ نسبة التوافق والحب بين {mention_user(sender)} و {mention_user(target)}: **{pct}%**"); return
        if cmd_text == "الصديق" and is_fun_enabled(chat_id, "friend"):
            target = await get_target_user(event, "") or sender
            await event.reply(f"🤝 نسبة الصداقة مع {mention_user(target)}: **{random.randint(50, 100)}%**"); return
        if cmd_text == "دعاء" and is_fun_enabled(chat_id, "dua"):
            await event.reply(f"🤲 {random.choice(DUA_LIST)}"); return
        if cmd_text == "اقتباس" and is_fun_enabled(chat_id, "quote"):
            await event.reply(f"✨ {random.choice(QUOTE_LIST)}"); return
        if cmd_text == "جمالي" and is_fun_enabled(chat_id, "beauty"):
            await event.reply(f"✨ جمالك: **{random.randint(1, 100)}%**"); return
        if cmd_text == "حظي" and is_fun_enabled(chat_id, "luck"):
            await event.reply(f"🍀 حظك اليوم: **{random.randint(1, 100)}%**"); return
        if cmd_text == "ذكائي" and is_fun_enabled(chat_id, "iq"):
            await event.reply(f"🧠 نسبة ذكائك: **{random.randint(70, 160)} IQ**"); return
        if cmd_text == "شخصيتي" and is_fun_enabled(chat_id, "rate"):
            traits = ["هادي وعاقل", "فرفوش ودمك خفيف", "قيادي وذكي", "عنيد بس گلبك طيب", "غامض ورايق"]
            await event.reply(f"🪞 شخصيتك اليوم: **{random.choice(traits)}**"); return
        if cmd_text in ("برجي", "ابراج") and is_fun_enabled(chat_id, "horoscope"):
            sign, desc = random.choice(HOROSCOPE_LIST)
            await event.reply(f"🔮 **{sign}:** {desc}"); return
        if cmd_text in ("دارمي", "شعر") and is_fun_enabled(chat_id, "poem"):
            await event.reply(f"📜 {random.choice(POEMS_LIST)}"); return
        if cmd_text == "نكتة" and is_fun_enabled(chat_id, "joke"):
            await event.reply(f"😂 {random.choice(JOKES_LIST)}"); return
        if cmd_text == "مثل" and is_fun_enabled(chat_id, "proverb"):
            await event.reply(f"🇮🇶 **مثل عراقي:** {random.choice(PROVERBS_LIST)}"); return
        if cmd_text == "نصيحة" and is_fun_enabled(chat_id, "advice"):
            await event.reply(f"💡 **نصيحة:** {random.choice(ADVICE_LIST)}"); return
        if cmd_text == "هل تعلم" and is_fun_enabled(chat_id, "fact"):
            await event.reply(f"📚 {random.choice(FACTS_LIST)}"); return

    # --------------------------------------------------------------------------
    # أوامر الألعاب الكاملة
    # --------------------------------------------------------------------------
    if cmd_text == "كت" and is_game_enabled(chat_id, "kat"):
        await event.reply(f"💬 {random.choice(KAT_TWEET)}"); return
    if cmd_text in ("صراحة", "صراحه") and is_game_enabled(chat_id, "saraha"):
        await event.reply(f"🔥 {random.choice(SARAHA_LIST)}"); return
    if cmd_text == "لو خيروك" and is_game_enabled(chat_id, "choice"):
        await event.reply(f"🤔 {random.choice(LO_KHAYAROK)}"); return
    if cmd_text == "تحدي" and is_game_enabled(chat_id, "challenge"):
        await event.reply(f"🏆 {random.choice(CHALLENGE_LIST)}"); return
    if cmd_text == "اتحداك" and is_game_enabled(chat_id, "dare"):
        await event.reply(f"🎯 {random.choice(DARE_LIST)}"); return
    if cmd_text in ("حزورة", "لغز") and is_game_enabled(chat_id, "riddle"):
        q, a = random.choice(RIDDLES); active_riddle_game[chat_id] = a
        await event.reply(f"🧩 **حزورة:** {q}"); return
    if cmd_text in ("اعلام", "أعلام") and is_game_enabled(chat_id, "flags"):
        flag, country = random.choice(FLAGS_QUIZ); active_flag_game[chat_id] = country
        await event.reply(f"🏴 هذا علم أي دولة؟ {flag}"); return
    if cmd_text in ("الاسراع", "الاسرع", "تسريع") and is_game_enabled(chat_id, "fast"):
        word = random.choice(FAST_WORDS); active_fast_game[chat_id] = word
        await event.reply(f"⚡ أسرع واحد يكتب: `{word}`"); return
    if cmd_text == "عواصم" and is_game_enabled(chat_id, "capitals"):
        country, cap = random.choice(CAPITALS_QUIZ)
        active_games[chat_id] = {"answer": cap, "points": 15, "coins": 40, "label": "🏛️ صحيح"}
        await event.reply(f"🏛️ ما هي عاصمة **{country}**؟"); return
    if cmd_text == "معاني" and is_game_enabled(chat_id, "meanings"):
        word, meaning = random.choice(MEANINGS_QUIZ)
        active_games[chat_id] = {"answer": meaning, "points": 15, "coins": 35, "label": "📖 ممتاز"}
        await event.reply(f"📖 ما معنى كلمة **{word}**؟"); return
    if cmd_text == "تفكيك" and is_game_enabled(chat_id, "split"):
        word = random.choice(FAST_WORDS)
        spaced = " ".join(list(word))
        active_games[chat_id] = {"answer": spaced, "points": 10, "coins": 25, "label": "🔤 كفو"}
        await event.reply(f"🔤 فكك الكلمة التالية (ضع مسافة بين كل حرف): `{word}`"); return
    if cmd_text == "العكس" and is_game_enabled(chat_id, "reverse"):
        word = random.choice(FAST_WORDS)
        active_games[chat_id] = {"answer": word[::-1], "points": 12, "coins": 30, "label": "🔁 شاطر"}
        await event.reply(f"🔁 اكتب عكس الكلمة: `{word}`"); return
    if cmd_text == "مختلف" and is_game_enabled(chat_id, "diff"):
        row, ans = random.choice(DIFF_QUIZ)
        active_games[chat_id] = {"answer": ans, "points": 10, "coins": 20, "label": "👀 عينك حادة"}
        await event.reply(f"👀 أرسل الإيموجي المختلف:\n{row}"); return
    if cmd_text == "المليون" and is_game_enabled(chat_id, "million"):
        q, a = random.choice(MILLION_QUIZ)
        active_games[chat_id] = {"answer": a, "points": 25, "coins": 100, "label": "💰 مبروك"}
        await event.reply(f"💰 **سؤال المليون:** {q}"); return
    if cmd_text == "رياضيات" and is_game_enabled(chat_id, "math"):
        a, b = random.randint(2, 20), random.randint(2, 20)
        op = random.choice(["+", "-", "*"])
        res = a + b if op == "+" else (a - b if op == "-" else a * b)
        active_games[chat_id] = {"answer": str(res), "points": 12, "coins": 30, "label": "➕ عبقري"}
        await event.reply(f"➕ احسب ناتج: **{a} {op} {b}** = ؟"); return
    if cmd_text == "نرد" and is_game_enabled(chat_id, "dice"):
        val = random.randint(1, 6)
        await event.reply(f"🎲 نتيجة النرد: **{val}**"); return
    if cmd_text == "حجرة" and is_game_enabled(chat_id, "stones"):
        choices = ["حجرة 🪨", "ورقة 📄", "مقص ✂️"]
        await event.reply(f"🎮 اخترت: **{random.choice(choices)}**!"); return
    if cmd_text == "روليت" and is_game_enabled(chat_id, "roulette"):
        res = random.choice(["🎉 فزت بـ 50 عملة!", "😅 حظ أوفر المرة الجاية!", "🔥 نجاة من الطرد الوهمي!"])
        if "50" in res:
            add_stats(chat_id, sender.id, coins=50)
        await event.reply(f"🎰 **روليت:** {mention_user(sender)} — {res}"); return

    # --------------------------------------------------------------------------
    # اليوتيوب والهمسة
    # --------------------------------------------------------------------------
    if cmd_text == "يوتيوب" or cmd_text.startswith("يوتيوب "):
        if cfg.get("youtube_enabled", 1) != 1:
            await event.reply("⛔ خدمة اليوتيوب معطلة في هذه المجموعة."); return
        query = cmd_text[len("يوتيوب"):].strip()
        if not query and event.is_reply:
            rep = await event.get_reply_message()
            query = (rep.raw_text or "").strip()
        if not query:
            await event.reply("🎬 خدمة اليوتيوب مفعلة — أرسل: `يوتيوب + اسم المقطع أو الرابط`.")
            return
        status_msg = await event.reply(f"🎧 جاري جلب الصوت من يوتيوب: {query}")
        asyncio.create_task(send_youtube_audio(chat_id, event.id, query, status_msg))
        return

    if (cmd_text == "همسة" or cmd_text.startswith("همسة ")) and cfg.get("whisper_enabled", 1) == 1:
        rest = cmd_text[4:].strip()
        target = await get_target_user(event, rest)
        if not target:
            await event.reply("💌 رد على الشخص الذي تريد إرسال همسة له، أو اكتب: `همسة @username نص الهمسة`.")
            return
        if target.id == sender.id:
            await event.reply("❌ لا يمكنك إرسال همسة لنفسك.")
            return

        msg_w = ""
        reply = await event.get_reply_message()
        if reply and reply.sender_id == target.id:
            msg_w = rest
        else:
            parts = rest.split(maxsplit=1)
            if len(parts) > 1:
                msg_w = parts[1].strip()

        try:
            await event.delete()
        except Exception:
            pass

        if not msg_w:
            pending_whispers[sender.id] = {"chat_id": chat_id, "to_id": target.id}
            me = await client.get_me()
            bot_user = me.username or ""
            pm_btn = (
                Button.url("✍️ اكتب الهمسة بالخاص", f"https://t.me/{bot_user}")
                if bot_user
                else Button.inline("✍️ اكتب الهمسة بالخاص", f"whisper_pm:{chat_id}:{target.id}".encode())
            )
            await client.send_message(
                chat_id,
                f"💌 {mention_user(sender)} يريد إرسال همسة إلى {mention_user(target)} — أرسل نص الهمسة في الخاص مع البوت.",
                buttons=[[pm_btn]],
            )
            return

        wid = f"w_{chat_id}_{sender.id}_{event.id}"
        save_whisper(wid, chat_id, sender.id, target.id, msg_w)
        await client.send_message(
            chat_id,
            f"💌 همسة من {mention_user(sender)} إلى {mention_user(target)}:",
            buttons=[[Button.inline("فتح الهمسة 🤫", f"whisper:{wid}".encode())]],
        )
        return

    if raw_text == "بوت" and cfg.get("bot_replies", 1) == 1:
        await event.reply(f"{random.choice(BOT_REPLIES)} {mention_user(sender)}")
        return

    # --------------------------------------------------------------------------
    # القوائم والإعدادات
    # --------------------------------------------------------------------------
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
    if cmd_text == "المجموعه":
        await event.reply(f"👥 المجموعة: **{cfg.get('title') or getattr(chat, 'title', '')}**\n🆔 الآيدي: `{chat_id}`"); return
    if cmd_text in ("نجم اليوم", "النجم"):
        top = cur.execute("SELECT user_id, messages FROM user_stats WHERE chat_id=? ORDER BY messages DESC LIMIT 1", (chat_id,)).fetchone()
        if top:
            star_ref = await format_user_username_or_ref(top["user_id"])
            await event.reply(f"⭐ نجم اليوم: {star_ref} ({top['messages']} رسالة)")
        else:
            await event.reply("⭐ لا يوجد تفاعل مسجل بعد.")
        return
    if cmd_text in ("تفاعل اليوم", "تفاعلي"):
        row = cur.execute("SELECT messages, points, coins FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        msgs = row["messages"] if row else 0
        pts = row["points"] if row else 0
        await event.reply(f"📊 تفاعلك: **{msgs}** رسالة | **{pts}** نقطة")
        return
    if cmd_text.startswith("اضف رسائل ") and rank >= 3:
        num = "".join(ch for ch in cmd_text[11:] if ch.isdigit())
        if num:
            target = await get_target_user(event, "") or sender
            add_stats(chat_id, target.id, msgs=int(num))
            await event.reply(f"✅ تم إضافة **{num}** رسالة إلى {mention_user(target)}.")
        return
    if cmd_text == "الترحيب":
        w_text = cfg["welcome"] or "أهلاً بك يا {name} في مجموعة {title} 🌹"
        await event.reply(f"👋 الترحيب الحالي:\n{w_text.format(name=mention_user(sender), title=getattr(chat, 'title', ''))}")
        return

    # --------------------------------------------------------------------------
    # الأيدي والإعدادات
    # --------------------------------------------------------------------------
    if (cmd_text in ("ايدي", "آيدي", "اسمي/ايدي", "معلوماتي") or cmd_text.startswith("ايدي ")) and cfg.get("id_enabled", 1) == 1:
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

    if cmd_text.startswith("وضع ترحيب ") and rank >= 3:
        cur.execute("UPDATE groups SET welcome=? WHERE chat_id=?", (cmd_text[11:].strip(), chat_id)); db.commit()
        await event.reply("✅ تم حفظ الترحيب."); return
    if cmd_text == "مسح الترحيب" and rank >= 3:
        cur.execute("UPDATE groups SET welcome='أهلاً بك يا {name} في مجموعة {title} 🌹' WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الترحيب."); return
    if cmd_text in ("الرابط", "تعين الرابط", "تعيين الرابط") and rank >= 2 and cfg.get("links_enabled", 1) == 1:
        if cfg.get("custom_link"):
            await event.reply(f"🔗 {cfg['custom_link']}"); return
        try:
            invite = await client(ExportChatInviteRequest(chat_id))
            await event.reply(f"🔗 {invite.link}")
        except Exception:
            await event.reply("تحقق من صلاحيات البوت.")
        return
    if cmd_text in ("اضف رابط", "اضف رابط ") or cmd_text.startswith("اضف رابط "):
        if rank < 3:
            return
        link_val = cmd_text[len("اضف رابط"):].strip()
        if not link_val and event.is_reply:
            rep = await event.get_reply_message()
            link_val = (rep.raw_text or "").strip()
        if not link_val:
            await event.reply("❌ اكتب الرابط بعد الأمر، مثال: `اضف رابط https://t.me/...` أو رد على رسالة الرابط.")
            return
        cur.execute("UPDATE groups SET custom_link=? WHERE chat_id=?", (link_val, chat_id)); db.commit()
        await event.reply("✅ تم حفظ الرابط بنجاح.")
        return
    if cmd_text == "مسح الرابط" and rank >= 3:
        cur.execute("UPDATE groups SET custom_link='' WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الرابط."); return
    if cmd_text == "القوانين":
        await event.reply(f"📜 {cfg['rules']}"); return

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
    if cmd_text == "المالك":
        owners = cur.execute("SELECT user_id FROM ranks WHERE chat_id=? AND rank_level>=6", (chat_id,)).fetchall()
        if owners:
            refs = [await format_user_username_or_ref(r["user_id"]) for r in owners]
            await event.reply("👑 مالكو المجموعة:\n" + "\n".join(f"• {x}" for x in refs))
        else:
            await event.reply(f"👑 المطور الأساسي: {DEV_TAG}")
        return
    if cmd_text == "جهاتي":
        row = cur.execute("SELECT contact_info FROM contacts_book WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        if row and row["contact_info"]:
            await event.reply(f"📒 جهتك المسجلة: {row['contact_info']}")
        else:
            await event.reply("📒 لا توجد جهة مسجلة لك.")
        return
    if cmd_text == "مسح جهاتي":
        cur.execute("DELETE FROM contacts_book WHERE chat_id=? AND user_id=?", (chat_id, sender.id)); db.commit()
        await event.reply("🗑️ تم مسح جهتك."); return
    if cmd_text in ("البايو/نبذتي", "نبذتي", "البايو"):
        row = cur.execute("SELECT bio FROM user_stats WHERE chat_id=? AND user_id=?", (chat_id, sender.id)).fetchone()
        bio_txt = (row["bio"] if row and row["bio"] else "") or getattr(sender, "username", None) or "لا يوجد"
        await event.reply(f"📝 نبذتك: {bio_txt}"); return
    if cmd_text == "الاوامر المضافه":
        rows = cur.execute("SELECT short_cmd, full_cmd FROM aliases WHERE chat_id=?", (chat_id,)).fetchall()
        if rows:
            await event.reply("📌 الأوامر المضافة:\n" + "\n".join(f"• `{r['short_cmd']}` -> `{r['full_cmd']}`" for r in rows))
        else:
            await event.reply("📌 لا توجد أوامر مضافة في هذه المجموعة.")
        return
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
    if cmd_text in ("تاك للكل", "النداء", "تاك") and rank >= 2 and cfg.get("tag_all_enabled", 1) == 1:
        mentions = []
        async for p in client.iter_participants(chat_id, limit=25):
            if not getattr(p, "bot", False) and not getattr(p, "deleted", False):
                mentions.append(mention_user(p))
        if mentions:
            await event.reply("📣 " + " ".join(mentions)); return

    # --------------------------------------------------------------------------
    # أوامر القفل والفتح
    # --------------------------------------------------------------------------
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

    # --------------------------------------------------------------------------
    # أوامر العقوبات والإدارة
    # --------------------------------------------------------------------------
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
                    if cfg.get("ban_enabled", 1) != 1:
                        await event.reply("⛔ أمر الحظر معطل حالياً."); return
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await event.reply(f"تم حظر {mention_user(target)} 🚫")
                elif action == "unban":
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
                    await event.reply(f"تم إلغاء حظر {mention_user(target)} ✅")
                elif action == "kick":
                    if cfg.get("kick_enabled", 1) != 1:
                        await event.reply("⛔ أمر الطرد معطل حالياً."); return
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
                    if cfg.get("mute_enabled", 1) != 1:
                        await event.reply("⛔ أمر الكتم معطل حالياً."); return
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
    if (cmd_text.startswith("امسح ") or cmd_text.startswith("مسح ")) and rank >= 2 and cfg.get("clean_enabled", 1) == 1:
        num = "".join(ch for ch in cmd_text if ch.isdigit())
        if num:
            n = min(int(num), 100)
            msgs = await client.get_messages(chat_id, limit=n + 1)
            await client.delete_messages(chat_id, [m.id for m in msgs]); return
    if cmd_text == "تنظيف التعديل" and rank >= 3:
        cur.execute("DELETE FROM user_edits WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم تنظيف التعديلات."); return
    if cmd_text == "تنظيف الميديا" and rank >= 3 and cfg.get("clean_enabled", 1) == 1:
        msgs = await client.get_messages(chat_id, limit=100)
        ids = [m.id for m in msgs if m.media]
        if ids:
            await client.delete_messages(chat_id, ids)
        await event.reply(f"🗑️ تم تنظيف {len(ids)} رسالة وسائط."); return
    if cmd_text == "قائمة المنع":
        rows = cur.execute("SELECT word FROM filters WHERE chat_id=?", (chat_id,)).fetchall()
        await event.reply("🚫 " + ("، ".join(r["word"] for r in rows) if rows else "قائمة المنع فارغة.")); return
    if cmd_text in ("مسح قائمه المنع", "مسح قائمة المنع") and rank >= 3:
        cur.execute("DELETE FROM filters WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح قائمة المنع."); return
    if cmd_text.startswith("منع ") and rank >= 3:
        word = cmd_text[4:].strip()
        if word:
            cur.execute("REPLACE INTO filters (chat_id, word) VALUES (?,?)", (chat_id, word)); db.commit()
            await event.reply(f"🚫 تم منع الكلمة: **{word}**"); return
    if cmd_text.startswith("الغاء منع ") and rank >= 3:
        word = cmd_text[10:].strip()
        cur.execute("DELETE FROM filters WHERE chat_id=? AND word=?", (chat_id, word)); db.commit()
        await event.reply(f"✅ تم إلغاء منع: **{word}**"); return
    if cmd_text == "البوتات":
        bots = [f"@{p.username}" if p.username else str(p.id) async for p in client.iter_participants(chat_id) if getattr(p, "bot", False)]
        await event.reply("🤖 " + ("، ".join(bots) if bots else "لا توجد بوتات.")); return
    if cmd_text == "مسح البوتات" and rank >= 5:
        removed = 0
        async for p in client.iter_participants(chat_id):
            if getattr(p, "bot", False) and not p.is_self:
                try:
                    await client(EditBannedRequest(chat_id, p.id, ChatBannedRights(until_date=None, view_messages=True)))
                    removed += 1
                except Exception:
                    pass
        await event.reply(f"🗑️ تم طرد {removed} بوت."); return

    # --------------------------------------------------------------------------
    # الرتب والأوامر والردود
    # --------------------------------------------------------------------------
    rank_cmds = {
        "رفع مميز": (1, 2), "رفع ادمن": (2, 3), "رفع مدير": (3, 4),
        "رفع منشئ": (4, 5), "رفع منشئ اساسي": (5, 6), "رفع المالك": (6, 7),
        "رفع مطور ثانوي": (7, 9), "رفع مطور": (8, 9),
    }
    for key, (new_lvl, req_lvl) in rank_cmds.items():
        if cmd_text.startswith(key) and rank >= req_lvl and cfg.get("promote_enabled", 1) == 1:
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
    if cmd_text in ("مسح الملكات", "مسح المهيبين") and rank >= 6:
        cur.execute("DELETE FROM ranks WHERE chat_id=? AND rank_level=1", (chat_id,)); db.commit()
        await event.reply(f"🗑️ تم {cmd_text}."); return
    if cmd_text in ("مسح الرتب", "تنزيل الكل") and rank >= 6:
        cur.execute("DELETE FROM ranks WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح جميع الرتب."); return

    if cmd_text in ("اضف امر", "اضف اختصار") and rank >= 3:
        pending_alias_wizard[wiz_key] = {"step": "ask_full", "full_cmd": ""}
        await event.reply("ما الامر الذي تريده")
        return

    if (cmd_text.startswith("اضف امر ") or cmd_text.startswith("اضف اختصار ")) and rank >= 3:
        payload_cmd = cmd_text.split(" ", 2)[2].strip()
        if "=" in payload_cmd:
            short_c, full_c = [x.strip() for x in payload_cmd.split("=", 1)]
        elif "\n" in payload_cmd:
            lines = [x.strip() for x in payload_cmd.splitlines() if x.strip()]
            if len(lines) < 2:
                await event.reply("❌ الصيغة: `اضف امر قصير = الامر الكامل`"); return
            short_c, full_c = lines[0], " ".join(lines[1:])
        else:
            parts = payload_cmd.split(maxsplit=1)
            if len(parts) < 2:
                await event.reply("❌ الصيغة: `اضف امر قصير = الامر الكامل`"); return
            short_c, full_c = parts[0], parts[1]
        if short_c and full_c:
            cur.execute("REPLACE INTO aliases (chat_id, short_cmd, full_cmd) VALUES (?,?,?)", (chat_id, short_c, full_c)); db.commit()
            await event.reply(f"✅ تم حفظ الأمر `{short_c}` -> `{full_c}`")
        return

    if cmd_text.startswith("حذف امر ") and rank >= 3:
        cur.execute("DELETE FROM aliases WHERE chat_id=? AND short_cmd=?", (chat_id, cmd_text[9:].strip())); db.commit()
        await event.reply("🗑️ تم حذف الأمر."); return
    if cmd_text == "مسح الاوامر المضافه" and rank >= 3:
        cur.execute("DELETE FROM aliases WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح الأوامر المضافة."); return

    if cmd_text == "اضف رد" and rank >= 3:
        pending_reply_wizard[wiz_key] = {"step": "ask_name", "trigger": ""}
        await event.reply("ما اسم الرد الذي تريده")
        return

    if cmd_text.startswith("اضف رد ") and rank >= 3:
        raw_payload = (event.raw_text or "")
        idx = raw_payload.find("اضف رد")
        body = raw_payload[idx + len("اضف رد"):].strip() if idx != -1 else cmd_text[7:].strip()
        if "|" in body:
            trig, resp = [x.strip() for x in body.split("|", 1)]
        elif "\n" in body:
            lines = body.splitlines()
            trig = lines[0].strip()
            resp = "\n".join(lines[1:]).strip()
        else:
            await event.reply("❌ الصيغة: `اضف رد الكلمة | الرد`"); return
        if trig and resp:
            cur.execute("REPLACE INTO replies (chat_id, trigger, response) VALUES (?,?,?)", (chat_id, trig, resp)); db.commit()
            await event.reply(f"✅ تم إضافة الرد: **{trig}**")
        return

    if cmd_text.startswith("حذف رد ") and rank >= 3:
        cur.execute("DELETE FROM replies WHERE chat_id=? AND trigger=?", (chat_id, cmd_text[7:].strip())); db.commit()
        await event.reply("🗑️ تم حذف الرد."); return
    if cmd_text in ("مسح ردود المدير", "مسح بالرد") and rank >= 3:
        cur.execute("DELETE FROM replies WHERE chat_id=?", (chat_id,)); db.commit()
        await event.reply("🗑️ تم مسح ردود المدير."); return
    if cmd_text == "ردود المدير":
        rows = cur.execute("SELECT trigger FROM replies WHERE chat_id=?", (chat_id,)).fetchall()
        await event.reply("📝 " + ("، ".join(r["trigger"] for r in rows) if rows else "لا يوجد ردود.")); return
    if cmd_text == "انذار بالرد" and rank >= 2:
        target = await get_target_user(event, "")
        if target:
            row = cur.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id)).fetchone()
            cnt = (row["count"] if row else 0) + 1
            max_w = int(cfg.get("max_warns") or 3)
            if cnt >= max_w:
                cur.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, target.id))
                try:
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None, view_messages=True)))
                    await client(EditBannedRequest(chat_id, target.id, ChatBannedRights(until_date=None)))
                    await event.reply(f"⚠️ وصل {mention_user(target)} إلى الحد الأقصى للإنذارات ({max_w}) وتم طرده.")
                except Exception:
                    await event.reply("تحقق من صلاحيات البوت.")
            else:
                cur.execute("REPLACE INTO warns (chat_id, user_id, count) VALUES (?,?,?)", (chat_id, target.id, cnt))
                await event.reply(f"⚠️ تم إنذار {mention_user(target)} ({cnt}/{max_w}).")
            db.commit()
        return

    if cfg["replies_enabled"] == 1:
        r = cur.execute("SELECT response FROM replies WHERE chat_id=? AND trigger=?", (chat_id, raw_text)).fetchone()
        if r: await event.reply(r["response"]); return
        gr = cur.execute("SELECT response FROM global_replies WHERE trigger=?", (raw_text,)).fetchone()
        if gr: await event.reply(gr["response"])


@client.on(events.CallbackQuery)
async def callbacks(event):
    data = event.data.decode("utf-8", errors="ignore")
    chat_id = event.chat_id or 0
    sender_obj = await event.get_sender()
    if sender_obj:
        cache_user_profile(sender_obj)

    if data == "xo:noop":
        await event.answer()
        return

    if data.startswith("xo:join:"):
        gid = data.split(":", 2)[2]
        game = xo_games.get(gid)
        if not game or game["done"]:
            await event.answer("انتهت هذه اللعبة.", alert=True)
            return
        if event.sender_id == game["x_id"]:
            await event.answer("لا يمكنك اللعب ضد نفسك، انتظر عضواً آخر.", alert=True)
            return
        if game["o_id"] and event.sender_id != game["o_id"]:
            await event.answer("هذه اللعبة جارية بين لاعبين آخرين.", alert=True)
            return
        if not game["o_id"]:
            game["o_id"] = event.sender_id
            game["o_name"] = (getattr(sender_obj, "first_name", None) or "لاعب").strip()
        x_ref = f"[{game['x_name']}](tg://user?id={game['x_id']})"
        o_ref = f"[{game['o_name']}](tg://user?id={game['o_id']})"
        try:
            await event.edit(
                f"🎮 لعبة إكس أو\n❌ {x_ref}  VS  ⭕ {o_ref}\nالدور الآن لـ: ❌ {x_ref}",
                buttons=build_xo_board_buttons(gid, game["board"], locked=False),
            )
        except MessageNotModifiedError:
            await event.answer()
        return

    if data.startswith("xo:move:"):
        _, _, gid, idx_s = data.split(":", 3)
        game = xo_games.get(gid)
        if not game or game["done"]:
            await event.answer("انتهت هذه اللعبة.", alert=True)
            return
        idx = int(idx_s)
        uid = event.sender_id
        expected_uid = game["x_id"] if game["turn"] == "X" else game["o_id"]
        if uid not in (game["x_id"], game["o_id"]):
            await event.answer("أنت لست طرفاً في هذه اللعبة.", alert=True)
            return
        if uid != expected_uid:
            await event.answer("ليس دورك الآن!", alert=True)
            return
        if game["board"][idx]:
            await event.answer("هذا المربع مشغول.", alert=True)
            return

        symbol = game["turn"]
        game["board"][idx] = symbol
        winner = check_xo_winner(game["board"])
        x_ref = f"[{game['x_name']}](tg://user?id={game['x_id']})"
        o_ref = f"[{game['o_name']}](tg://user?id={game['o_id']})"

        if winner in ("X", "O"):
            game["done"] = True
            win_uid = game["x_id"] if winner == "X" else game["o_id"]
            win_ref = x_ref if winner == "X" else o_ref
            mark_ico = "❌" if winner == "X" else "⭕"
            add_stats(game["chat_id"], win_uid, pts=15, coins=35)
            try:
                await event.edit(
                    f"🏆 انتهت اللعبة! الفائز هو {mark_ico} {win_ref}\n❌ {x_ref}  VS  ⭕ {o_ref}",
                    buttons=build_xo_board_buttons(gid, game["board"], locked=True),
                )
            except MessageNotModifiedError:
                await event.answer()
            xo_games.pop(gid, None)
            return
        if winner == "DRAW":
            game["done"] = True
            try:
                await event.edit(
                    f"🤝 تعادل!\n❌ {x_ref}  VS  ⭕ {o_ref}",
                    buttons=build_xo_board_buttons(gid, game["board"], locked=True),
                )
            except MessageNotModifiedError:
                await event.answer()
            xo_games.pop(gid, None)
            return

        game["turn"] = "O" if symbol == "X" else "X"
        next_ref = o_ref if game["turn"] == "O" else x_ref
        next_ico = "⭕" if game["turn"] == "O" else "❌"
        try:
            await event.edit(
                f"🎮 لعبة إكس أو\n❌ {x_ref}  VS  ⭕ {o_ref}\nالدور الآن لـ: {next_ico} {next_ref}",
                buttons=build_xo_board_buttons(gid, game["board"], locked=False),
            )
        except MessageNotModifiedError:
            await event.answer()
        return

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
            try:
                await event.edit(txt_m, buttons=btns)
            except MessageNotModifiedError:
                await event.answer()
        return

    if data.startswith("anti_t:"):
        _, key, page_s = data.split(":")
        toggle_anti_media(chat_id, key)
        try:
            await event.edit(buttons=anti_media_buttons(chat_id, int(page_s)))
        except MessageNotModifiedError:
            await event.answer()
        return
    if data.startswith("anti_p:"):
        page = int(data.split(":")[1])
        try:
            await event.edit(buttons=anti_media_buttons(chat_id, page))
        except MessageNotModifiedError:
            await event.answer()
        return

    if data.startswith("fun_t:"):
        key = data.split(":")[1]
        toggle_fun(chat_id, key)
        try:
            await event.edit(buttons=fun_settings_buttons(chat_id))
        except MessageNotModifiedError:
            await event.answer()
        return

    if data.startswith("game_t:"):
        _, key, page_s = data.split(":")
        toggle_game(chat_id, key)
        try:
            await event.edit(buttons=game_settings_buttons(chat_id, int(page_s)))
        except MessageNotModifiedError:
            await event.answer()
        return
    if data.startswith("game_p:"):
        page = int(data.split(":")[1])
        try:
            await event.edit(buttons=game_settings_buttons(chat_id, page))
        except MessageNotModifiedError:
            await event.answer()
        return

    if data.startswith("idwiz:"):
        _, action, skey = data.split(":", 2)
        sess = pending_id_wizard.get(skey)
        if not sess:
            await event.answer("انتهت جلسة تغيير الأيدي.", alert=True); return
        if event.sender_id != sess["owner_id"] and not is_dev(sender_obj):
            await event.answer("هذا الزر للمشرف الذي بدأ التغيير فقط.", alert=True); return
        cid = sess["chat_id"]
        get_id_template(cid)
        if action == "next":
            sess["idx"] = (sess["idx"] + 1) % len(ID_TEMPLATES)
            cur.execute("UPDATE id_templates SET template_idx=? WHERE chat_id=?", (sess["idx"], cid)); db.commit()
            preview = render_id_card(cid, sender_obj, RANK_NAMES.get(get_user_rank(cid, sender_obj), "العضو"), 5, 0, 100, 0, 0, 6)
            try:
                await event.edit(f"تغيير الايدي\n- : المشرف ~ ( {mention_user(sender_obj)} )\n- : هل تريد تعيين هذا الشكل ⚡.\n\n{preview}", buttons=id_wizard_buttons(skey))
            except MessageNotModifiedError:
                await event.answer()
        elif action == "ok":
            cur.execute("UPDATE id_templates SET template_idx=?, custom_template='' WHERE chat_id=?", (sess["idx"], cid)); db.commit()
            pending_id_wizard.pop(skey, None)
            try:
                await event.edit("✅ تم تعيين كليشة الأيدي بنجاح.")
            except MessageNotModifiedError:
                await event.answer()
        elif action == "cancel":
            pending_id_wizard.pop(skey, None)
            try:
                await event.edit("❌ تم إلغاء تغيير الأيدي.")
            except MessageNotModifiedError:
                await event.answer()
        return

    if data.startswith("whisper_pm:"):
        _, cid_s, tid_s = data.split(":", 2)
        pending_whispers[event.sender_id] = {"chat_id": int(cid_s), "to_id": int(tid_s)}
        try:
            await client.send_message(event.sender_id, "✍️ أرسل الآن نص الهمسة وسيتم نشرها في المجموعة.")
            await event.answer("تم إرسال طلب الهمسة إلى الخاص.", alert=False)
        except Exception:
            await event.answer("افتح الخاص مع البوت أولاً ثم أعد المحاولة.", alert=True)
        return

    if data.startswith("whisper:"):
        wid = data.split(":", 1)[1]
        row = get_whisper(wid)
        if not row:
            await event.answer("انتهت صلاحية الهمسة.", alert=True); return
        from_id, to_id, txt_w = row["from_id"], row["to_id"], row["message"]
        if event.sender_id in (from_id, to_id):
            await event.answer(f"💌 {txt_w}", alert=True)
        else:
            await event.answer("هذه الهمسة ليست لك!", alert=True)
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
