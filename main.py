import os, re, json, time, random, asyncio
from datetime import timedelta
from threading import Thread
from collections import defaultdict, deque
from flask import Flask
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.custom import Button
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ChatBannedRights

API_ID = int(os.environ.get("API_ID", "2040"))
API_HASH = os.environ.get("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
SESSION_STRING = os.environ.get("SESSION", "")
DEV_USERNAME = os.environ.get("DEV_USERNAME", "@C5_SC").lower()
DATA_FILE = "bot_data.json"

RANKS = [
    "عضو", "مميز", "ادمن", "مدير", "منشئ", "منشئ ثانوي",
    "منشئ اساسي", "مالك", "مالك اساسي", "مطور", "مطور اساسي"
]
RANK_INDEX = {r: i for i, r in enumerate(RANKS)}
DEV_RANK = "مطور اساسي"
OWNER_RANK = "مالك اساسي"
POINTS_PER_MSG = 20
WARN_LIMIT = 3
WARN_ACTION = "طرد"
FLOOD_LIMIT = 6
FLOOD_WINDOW = 8

ID_TEMPLATES = [
    ":: information 💬 .\n\n:: ID : ( {id} ) .\n:: Username : ( @{username} ) .\n:: Rank : ( {rank} ) .\n:: Activity : ( {activity} ) .\n:: Messages : ( {msgs} ) .\n:: Edits : ( 0 ) .\n:: Photos : ( {photos} ) .",
    "* iD - {id} .\n* Ue - {username} .\n* Sr - {rank} .\n* Ma - {msgs} .\n* Po - {points} .",
    "• ID : {id}\n• USER : {username}\n• STA : {rank}\n• MSGS : {msgs}\n• POINTS : {points}",
    "▫ : Msgs : {msgs}\n▫ : ID : {id}\n▫ : Stast : {rank}\n▫ : UserName : {username}\n▫ : Points : {points}",
    ", id. {id}\n, msgs. {msgs}\n, stast. {rank}\n, user. {username}\n, points. {points}",
    ":: iD : {id}\n:: USER : {username}\n:: STA : {rank}\n:: MSGS : {msgs}\n:: POINTS : {points}"
]

def template_preview(tpl: str) -> str:
    return (tpl
            .replace("{id}", "#id")
            .replace("{username}", "#username")
            .replace("{rank}", "#stast")
            .replace("{activity}", "#stast")
            .replace("{msgs}", "#msgs")
            .replace("{points}", "#game")
            .replace("{photos}", "#photos"))

def is_dev_username(username):
    if not username:
        return False
    u = username.lower()
    d = DEV_USERNAME.lstrip("@")
    return u == d or ("@" + u) == DEV_USERNAME

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            return json.load(open(DATA_FILE, "r", encoding="utf-8"))
        except Exception:
            pass
    return {
        "groups": {}, "users": {}, "points": {}, "msgs": {},
        "questions": {}, "banned": {}, "warns": {}, "locks": {},
        "welcome": {}, "rules": {}, "enabled": {}, "admins_log": {},
        "zawaj": {}, "bank": {}, "trend": {}, "blacklist": {},
        "id_templates": {}, "likes": {}, "id_tpl_browse": {}, "id_tpl_chat": {},
        "id_photo": {}
    }

def save_data(d):
    json.dump(d, open(DATA_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

DATA = load_data()

def norm(t):
    if not t: return ""
    t = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", t)
    return t.replace("أ","ا").replace("إ","ا").replace("آ","ا").replace("ٱ","ا").strip()

def get_rank(chat_id, user_id):
    return DATA.get("users", {}).get(str(chat_id), {}).get(str(user_id), "عضو")

def set_rank(chat_id, user_id, rank):
    DATA.setdefault("users", {}).setdefault(str(chat_id), {})[str(user_id)] = rank
    save_data(DATA)

def has_rank(chat_id, user_id, min_rank):
    try:
        return RANK_INDEX.get(get_rank(chat_id, user_id), 0) >= RANK_INDEX.get(min_rank, 0)
    except Exception:
        return False

def is_dev(user_id):
    return str(user_id) in DATA.get("devs", []) or str(user_id) in DATA.get("basic_devs", [])

def is_admin(chat_id, user_id):
    return has_rank(chat_id, user_id, "ادمن")

def can_promote(actor_rank, target_rank):
    if actor_rank == DEV_RANK: return True
    return RANK_INDEX.get(actor_rank, 0) > RANK_INDEX.get(target_rank, 0)

def get_points(chat_id, user_id):
    return DATA.get("points", {}).get(str(chat_id), {}).get(str(user_id), 0)

def add_points(chat_id, user_id, n):
    DATA.setdefault("points", {}).setdefault(str(chat_id), {})[str(user_id)] = get_points(chat_id, user_id) + n
    save_data(DATA)

def get_msgs(chat_id, user_id):
    return DATA.get("msgs", {}).get(str(chat_id), {}).get(str(user_id), 0)

def add_msgs(chat_id, user_id, n):
    DATA.setdefault("msgs", {}).setdefault(str(chat_id), {})[str(user_id)] = get_msgs(chat_id, user_id) + n
    save_data(DATA)

def is_locked(chat_id, kind):
    return DATA.get("locks", {}).get(str(chat_id), {}).get(kind, False)

def set_lock(chat_id, kind, val):
    DATA.setdefault("locks", {}).setdefault(str(chat_id), {})[kind] = val
    save_data(DATA)

def is_enabled(chat_id):
    return DATA.get("enabled", {}).get(str(chat_id), True)

def set_enabled(chat_id, val):
    DATA.setdefault("enabled", {})[str(chat_id)] = val
    save_data(DATA)

def is_id_photo_enabled(chat_id):
    return DATA.get("id_photo", {}).get(str(chat_id), True)

def set_id_photo(chat_id, val):
    DATA.setdefault("id_photo", {})[str(chat_id)] = val
    save_data(DATA)

app = Flask(__name__)

@app.route("/")
@app.route("/health")
def health():
    return "OK", 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
FLOOD_CACHE = defaultdict(deque)

def flood_check(chat_id, user_id):
    now = time.time()
    dq = FLOOD_CACHE[(chat_id, user_id)]
    while dq and now - dq[0] > FLOOD_WINDOW:
        dq.popleft()
    dq.append(now)
    return len(dq) > FLOOD_LIMIT

async def send_welcome(event):
    chat_id = event.chat_id
    user = await event.get_user()
    if not user: return
    w = DATA.get("welcome", {}).get(str(chat_id))
    if w:
        text = w.replace("{name}", user.first_name or "").replace("{id}", str(user.id)).replace("{username}", user.username or "")
    else:
        text = f"أهلاً بك {user.first_name} في المجموعة 🌹"
    await event.respond(text)

async def add_warn(event, reason="مخالفة"):
    chat_id = event.chat_id
    reply = await event.get_reply_message()
    if not reply: return
    uid = reply.sender_id
    DATA.setdefault("warns", {}).setdefault(str(chat_id), {})[str(uid)] = DATA["warns"][str(chat_id)].get(str(uid), 0) + 1
    save_data(DATA)
    w = DATA["warns"][str(chat_id)][str(uid)]
    if w >= WARN_LIMIT:
        DATA["warns"][str(chat_id)][str(uid)] = 0
        save_data(DATA)
        if WARN_ACTION == "طرد":
            await client(EditBannedRequest(chat_id, uid, ChatBannedRights(until_date=timedelta(seconds=60), view_messages=True)))
            await event.reply(f"👢 تم طرد العضو بعد {WARN_LIMIT} تحذيرات.")
        else:
            await client(EditBannedRequest(chat_id, uid, ChatBannedRights(until_date=timedelta(days=1), send_messages=True, send_media=True)))
            await event.reply(f"🔇 تم كتم العضو 24 ساعة بعد {WARN_LIMIT} تحذيرات.")
    else:
        await event.reply(f"⚠️ تحذير {w}/{WARN_LIMIT}: {reason}")

def glass_btn(text, enabled):
    return f"{'🫧' if enabled else '◻️'} {text} {'✅' if enabled else '❌'}"

def build_main_menu():
    return [
        [Button.inline("🛡️ الحماية والقفل", b"menu_locks"), Button.inline("👑 الرتب", b"menu_ranks")],
        [Button.inline("🎮 الألعاب", b"menu_games"), Button.inline("📚 التسلية", b"menu_fun")],
        [Button.inline("💬 التفاعل", b"menu_activity"), Button.inline("⚙️ الإعدادات", b"menu_settings")],
        [Button.inline("🏦 البنك", b"menu_bank"), Button.inline("ℹ️ المساعدة", b"menu_help")],
    ]

def build_locks_menu(chat_id):
    locks = DATA.get("locks", {}).get(str(chat_id), {})
    items = [
        ("روابط","links"),("صور","photo"),("فيديو","video"),("ملصقات","sticker"),
        ("ملفات","document"),("صوتيات","voice"),("متحركات","gif"),("توجيه","forward"),
        ("إيميل","email"),("إعلانات","ads"),("ألعاب","games"),("ردود","replies"),
        ("ترحيب","welcome"),("سبام","spam"),("تكرار","repeat"),("شتم","badwords"),
        ("لغات","langs"),("جهات","contacts"),("كيبورد","keyboard"),("أزرار","buttons"),
        ("تعديل","edit"),("تثبيت","pin"),("حذف","delete")
    ]
    rows, buf = [], []
    for label, key in items:
        en = bool(locks.get(key, False))
        buf.append(Button.inline(glass_btn(label, en), f"lock:{key}".encode("utf-8")))
        if len(buf) == 2:
            rows.append(buf); buf = []
    if buf: rows.append(buf)
    rows.append([Button.inline("🔙 رجوع", b"back_main")])
    return rows

def build_ranks_menu(chat_id):
    rows = [[Button.inline(r, f"rank:{r}".encode("utf-8"))] for r in RANKS[1:]]
    rows.append([Button.inline("🔙 رجوع", b"back_main")])
    return rows

def build_games_menu():
    return [
        [Button.inline("✊ حجر", b"game_rps:rock"), Button.inline("✋ ورقة", b"game_rps:paper"), Button.inline("✌️ مقص", b"game_rps:scissors")],
        [Button.inline("🎲 نرد", b"game_dice"), Button.inline("❓ سؤال", b"game_question")],
        [Button.inline("🔮 حزورة", b"game_riddle"), Button.inline("💘 حب", b"game_love")],
        [Button.inline("🔙 رجوع", b"back_main")],
    ]

def build_fun_menu():
    return [
        [Button.inline("كت", b"fun:chat"), Button.inline("صراحة", b"fun:truth")],
        [Button.inline("نكتة", b"fun:joke"), Button.inline("سؤال", b"fun:quiz")],
        [Button.inline("🔙 رجوع", b"back_main")],
    ]

def build_activity_menu():
    return [
        [Button.inline("اضف رسائل", b"act:addmsgs"), Button.inline("اضف نقاط", b"act:addpoints")],
        [Button.inline("نقاطي", b"act:mypoints"), Button.inline("توب", b"act:top")],
        [Button.inline("ترند", b"act:trend"), Button.inline("🔙 رجوع", b"back_main")],
    ]

def build_settings_menu(chat_id):
    en = is_enabled(chat_id)
    photo_en = is_id_photo_enabled(chat_id)
    return [
        [Button.inline(glass_btn("تفعيل المجموعة", en), b"set:toggle_enabled")],
        [Button.inline(glass_btn("صورة الآيدي", photo_en), b"set:toggle_id_photo")],
        [Button.inline("تعيين ترحيب", b"set:welcome"), Button.inline("مسح ترحيب", b"set:clear_welcome")],
        [Button.inline("قوانين", b"set:rules"), Button.inline("تعيين قوانين", b"set:setrules")],
        [Button.inline("الغاء تثبيت", b"set:unpin"), Button.inline("تنظيف", b"set:clean")],
        [Button.inline("🔙 رجوع", b"back_main")],
    ]

def build_bank_menu(chat_id):
    return [
        [Button.inline("راتب", b"bank:salary"), Button.inline("يومية", b"bank:daily")],
        [Button.inline("تحويل", b"bank:transfer"), Button.inline("كنز", b"bank:treasure")],
        [Button.inline("🔙 رجوع", b"back_main")],
    ]

async def send_id_card(event, chat_id, user_id):
    target_id = user_id
    reply = await event.get_reply_message()
    if reply and reply.sender_id:
        target_id = reply.sender_id
    try:
        user = await client.get_entity(target_id)
    except Exception:
        await event.reply("❌ ما كدرت ألكى العضو.")
        return
    photos = []
    try:
        photos = await client.get_profile_photos(user, limit=10)
    except Exception:
        pass
    msgs = get_msgs(chat_id, target_id)
    pts = get_points(chat_id, target_id)
    rank = get_rank(chat_id, target_id)
    activity = "متفاعل" if (msgs >= 30 or pts > 0) else "غير متفاعل"
    tpl_idx = DATA.get("id_templates", {}).get(str(chat_id), 0)
    if tpl_idx >= len(ID_TEMPLATES):
        tpl_idx = 0
    tpl = ID_TEMPLATES[tpl_idx]
    text = tpl.format(
        id=target_id,
        username=(getattr(user, "username", None) or "None"),
        rank=rank,
        activity=activity,
        msgs=msgs,
        points=pts,
        photos=len(photos)
    )
    likes = DATA.get("likes", {}).get(str(chat_id), {}).get(str(target_id), 0)
    uname = getattr(user, "username", None)
    btn_name = user.first_name or (f"@{uname}" if uname else "Profile")
    buttons = [
        [Button.url(btn_name, f"tg://user?id={target_id}")],
        [Button.inline(f"♡ {likes}", f"like:{chat_id}:{target_id}".encode("utf-8"))]
    ]
    photo_enabled = is_id_photo_enabled(chat_id)
    try:
        if photo_enabled and photos:
            await client.send_file(chat_id, photos[0], caption=text, buttons=buttons, reply_to=event.id)
        else:
            await client.send_message(chat_id, text, buttons=buttons, reply_to=event.id)
    except Exception:
        await event.reply(text)

async def open_id_template_menu(event, chat_id, user_id):
    idx = DATA.get("id_templates", {}).get(str(chat_id), 0)
    if idx >= len(ID_TEMPLATES):
        idx = 0
    DATA.setdefault("id_tpl_browse", {})[str(user_id)] = idx
    DATA.setdefault("id_tpl_chat", {})[str(user_id)] = chat_id
    save_data(DATA)
    tpl = ID_TEMPLATES[idx]
    text = f"« هل تريد تعيين هذا الشكل ؟ »\n\n{template_preview(tpl)}"
    buttons = [
        [Button.inline("« تأكيد »", b"id_tpl:confirm")],
        [Button.inline("« السابق »", b"id_tpl:prev"), Button.inline("« التالي »", b"id_tpl:next")],
        [Button.inline("« الغاء »", b"id_tpl:cancel")]
    ]
    await event.reply(text, buttons=buttons)

async def handle_id_tpl_cb(event, data):
    user_id = event.sender_id
    chat_id = event.chat_id or DATA.get("id_tpl_chat", {}).get(str(user_id))
    idx = DATA.get("id_tpl_browse", {}).get(str(user_id), 0)
    action = data.split(":", 1)[1]
    if action == "cancel":
        DATA.get("id_tpl_browse", {}).pop(str(user_id), None)
        save_data(DATA)
        try: await event.edit("تم الإلغاء .")
        except Exception: pass
        await event.answer("تم الإلغاء")
        return
    if action == "confirm":
        DATA.setdefault("id_templates", {})[str(chat_id)] = idx
        DATA.get("id_tpl_browse", {}).pop(str(user_id), None)
        save_data(DATA)
        try: await event.edit("تم تعيين شكل الايدي بنجاح .")
        except Exception: pass
        await event.answer("تم التعيين")
        return
    if action == "next":
        idx = (idx + 1) % len(ID_TEMPLATES)
    elif action == "prev":
        idx = (idx - 1) % len(ID_TEMPLATES)
    DATA.setdefault("id_tpl_browse", {})[str(user_id)] = idx
    save_data(DATA)
    tpl = ID_TEMPLATES[idx]
    text = f"« هل تريد تعيين هذا الشكل ؟ »\n\n{template_preview(tpl)}"
    buttons = [
        [Button.inline("« تأكيد »", b"id_tpl:confirm")],
        [Button.inline("« السابق »", b"id_tpl:prev"), Button.inline("« التالي »", b"id_tpl:next")],
        [Button.inline("« الغاء »", b"id_tpl:cancel")]
    ]
    try:
        await event.edit(text, buttons=buttons)
    except Exception:
        pass
    await event.answer("تم")

async def handle_like_cb(event, data):
    parts = data.split(":")
    if len(parts) != 3:
        await event.answer("تم")
        return
    chat_id = int(parts[1])
    uid = parts[2]
    key = str(chat_id)
    DATA.setdefault("likes", {}).setdefault(key, {})[uid] = DATA["likes"][key].get(uid, 0) + 1
    save_data(DATA)
    likes = DATA["likes"][key][uid]
    try:
        user = await client.get_entity(int(uid))
        uname = getattr(user, "username", None)
        btn_name = user.first_name or (f"@{uname}" if uname else "Profile")
    except Exception:
        btn_name = "Profile"
    buttons = [
        [Button.url(btn_name, f"tg://user?id={uid}")],
        [Button.inline(f"♡ {likes}", f"like:{chat_id}:{uid}".encode("utf-8"))]
    ]
    msg = await event.get_message()
    try:
        await event.edit(msg.text or "", buttons=buttons)
    except Exception:
        pass
    await event.answer(f"♡ {likes}")

@client.on(events.CallbackQuery)
async def cb_handler(event):
    data = event.data.decode("utf-8")
    chat_id = event.chat_id
    user_id = event.sender_id

    if data.startswith("id_tpl:"):
        await handle_id_tpl_cb(event, data); return
    if data.startswith("like:"):
        await handle_like_cb(event, data); return
    if data == "back_main":
        await event.edit("🤖 **لوحة التحكم**", buttons=build_main_menu()); return
    if data == "menu_locks":
        await event.edit("🛡️ **أقفال الحماية**\nاضغط لتبديل القفل:", buttons=build_locks_menu(chat_id)); return
    if data == "menu_ranks":
        await event.edit("👑 **الرتب**\nاختر رتبة لرفع العضو (بالرد عليه):", buttons=build_ranks_menu(chat_id)); return
    if data == "menu_games":
        await event.edit("🎮 **الألعاب**\nاختر لعبة:", buttons=build_games_menu()); return
    if data == "menu_fun":
        await event.edit("📚 **التسلية**", buttons=build_fun_menu()); return
    if data == "menu_activity":
        await event.edit("💬 **التفاعل**", buttons=build_activity_menu()); return
    if data == "menu_settings":
        await event.edit("⚙️ **الإعدادات**", buttons=build_settings_menu(chat_id)); return
    if data == "menu_bank":
        await event.edit("🏦 **البنك**", buttons=build_bank_menu(chat_id)); return
    if data == "menu_help":
        await event.edit(
            "ℹ️ **المساعدة**\n\n"
            "• للرفع: رد على العضو واكتب: رفع [رتبة]\n"
            "• للقفل: قفل [نوع] | فتح [نوع]\n"
            "• للألعاب: اكتب: العاب\n"
            "• للنقاط: نقاطي | بيع نقاط\n"
            "• للآيدي: اكتب: ايدي | تغيير الكليشه\n"
            "• صورة الآيدي: تفعيل الصوره بالايدي | تعطيل الصوره بالايدي\n"
            "• للمزيد: الاوامر",
            buttons=[[Button.inline("🔙 رجوع", b"back_main")]]
        ); return
    if data.startswith("lock:"):
        key = data[5:]
        locks = DATA.setdefault("locks", {}).setdefault(str(chat_id), {})
        locks[key] = not locks.get(key, False)
        save_data(DATA)
        await event.edit("🛡️ **أقفال الحماية**", buttons=build_locks_menu(chat_id))
        await event.answer("تم التبديل"); return
    if data.startswith("rank:"):
        rank = data[5:]
        msg = await event.get_message()
        reply = await msg.get_reply_message() if msg else None
        if not reply:
            await event.answer("رد على رسالة العضو أولاً!", alert=True); return
        actor_rank = get_rank(chat_id, user_id)
        if not can_promote(actor_rank, rank):
            await event.answer(f"لا تكدر ترفع رتبة {rank}!", alert=True); return
        set_rank(chat_id, reply.sender_id, rank)
        await event.answer(f"تم رفع العضو إلى {rank}")
        await event.edit(f"✅ تم رفع العضو إلى رتبة **{rank}**", buttons=[[Button.inline("🔙 رجوع", b"back_main")]])
        return
    if data.startswith("game_rps:"):
        key = data.split(":")[1]
        choice = {"rock": "حجر", "paper": "ورقة", "scissors": "مقص"}.get(key, "حجر")
        await play_rps(event, choice); return
    if data == "game_dice":
        await event.edit(f"🎲 النرد: {random.randint(1,6)}"); return
    if data == "game_question":
        await ask_question(event, chat_id); return
    if data == "game_riddle":
        await ask_riddle(event, chat_id); return
    if data == "game_love":
        await event.edit("💘 اكتب: حب اسم_الشخص"); return
    if data.startswith("fun:"):
        await send_fun(event, data.split(":")[1]); return
    if data == "act:addmsgs":
        await event.edit("اكتب: اضف رسائل [عدد]"); return
    if data == "act:addpoints":
        await event.edit("اكتب: اضف نقاط [عدد]"); return
    if data == "act:mypoints":
        await event.edit(f"💰 نقاطك: {get_points(chat_id, user_id)}", buttons=[[Button.inline("🔙 رجوع", b"back_main")]]); return
    if data == "act:top":
        top = sorted(DATA.get("points", {}).get(str(chat_id), {}).items(), key=lambda x: -x[1])[:10]
        text = "🏆 **توب النقاط**\n" + "\n".join(f"{i+1}. {u}: {p}" for i, (u, p) in enumerate(top)) if top else "لا يوجد"
        await event.edit(text, buttons=[[Button.inline("🔙 رجوع", b"back_main")]]); return
    if data == "act:trend":
        await event.edit("📈 **ترند المتفاعلين**\nقيد التطوير", buttons=[[Button.inline("🔙 رجوع", b"back_main")]]); return
    if data == "set:toggle_enabled":
        set_enabled(chat_id, not is_enabled(chat_id))
        await event.edit("⚙️ **الإعدادات**", buttons=build_settings_menu(chat_id))
        await event.answer("تم"); return
    if data == "set:toggle_id_photo":
        set_id_photo(chat_id, not is_id_photo_enabled(chat_id))
        await event.edit("⚙️ **الإعدادات**", buttons=build_settings_menu(chat_id))
        await event.answer("تم"); return
    if data == "set:welcome":
        await event.edit("اكتب: ترحيب [النص]"); return
    if data == "set:clear_welcome":
        DATA.setdefault("welcome", {}).pop(str(chat_id), None)
        save_data(DATA)
        await event.answer("تم مسح الترحيب"); return
    if data == "set:rules":
        r = DATA.get("rules", {}).get(str(chat_id), "لا توجد قوانين")
        await event.edit(f"📜 **القوانين**\n{r}", buttons=[[Button.inline("🔙 رجوع", b"back_main")]]); return
    if data == "set:setrules":
        await event.edit("اكتب: تعيين_قوانين [النص]"); return
    if data == "set:unpin":
        await event.answer("تم إلغاء التثبيت"); return
    if data == "set:clean":
        await event.answer("تم التنظيف"); return
    if data.startswith("bank:"):
        await event.edit("🏦 **البنك**\nقيد التطوير", buttons=[[Button.inline("🔙 رجوع", b"back_main")]]); return

async def play_rps(event, choice):
    chat_id, user_id = event.chat_id, event.sender_id
    bot_choice = random.choice(["حجر", "ورقة", "مقص"])
    if choice == bot_choice:
        await event.edit(f"تعادل! أنا اخترت {bot_choice}")
    elif (choice=="حجر" and bot_choice=="مقص") or (choice=="ورقة" and bot_choice=="حجر") or (choice=="مقص" and bot_choice=="ورقة"):
        await event.edit(f"🎉 فزت! أنا اخترت {bot_choice}")
        add_points(chat_id, user_id, 1)
    else:
        await event.edit(f"😈 خسرت! أنا اخترت {bot_choice}")

QUESTIONS = [
    ("عاصمة العراق؟", "بغداد", ["اربيل","بصرة","موصل"]),
    ("كم يوم بالسنة؟", "365", ["360","366"]),
    ("أطول نهر بالعالم؟", "النيل", ["الفرات","دجلة"]),
    ("كم عدد ألوان قوس قزح؟", "7", ["5","6"]),
    ("أكبر محيط؟", "الهادي", ["الاطلسي","الهندي"]),
]
RIDDLES = [
    ("شي له أسنان وما يعض؟", "مشط", ["منشار","قلم"]),
    ("بيت ما بيه باب ولا نافذة؟", "بيت الشعر", ["خيمة","قصر"]),
    ("شي كل ما تأخذ منه يكبر؟", "الحفرة", ["الجبل","البحر"]),
    ("شي يكتب ولا يقرأ؟", "القلم", ["الكتاب","الورقة"]),
    ("شي يسمع بلا أذن ويتكلم بلا لسان؟", "الهاتف", ["الراديو","التلفزيون"]),
]

async def ask_question(event, chat_id):
    q, correct, wrong = random.choice(QUESTIONS)
    DATA.setdefault("questions", {})[str(chat_id)] = {"correct": correct, "wrong": wrong, "answered": False, "q": q, "type": "سؤال"}
    save_data(DATA)
    await event.edit(f"❓ {q}\nأول واحد يجاوب صح يأخذ نقطة!")

async def ask_riddle(event, chat_id):
    q, correct, wrong = random.choice(RIDDLES)
    DATA.setdefault("questions", {})[str(chat_id)] = {"correct": correct, "wrong": wrong, "answered": False, "q": q, "type": "حزورة"}
    save_data(DATA)
    await event.edit(f"🔮 {q}\nأول واحد يجاوب صح يأخذ نقطة!")

async def send_fun(event, kind):
    if kind == "chat":
        qs = ["شنو أكثر شي تحبه؟","شنو حلمك؟","شنو أكلتك المفضلة؟","شنو مكان تحب تروحله؟"]
        await event.edit(f"كت: {random.choice(qs)}")
    elif kind == "truth":
        qs = ["كم مرة سرقت من أهلك؟","شنو أكبر كذبة كذبتها؟","شنو أكثر شي محرج صارلك؟"]
        await event.edit(f"صراحة: {random.choice(qs)}")
    elif kind == "joke":
        js = ["واحد سال صاحبه: شنو رأيك بالذكاء الاصطناعي؟ قال: زين بس يخاف من الكهرباء.",
              "اثنين أذكياء دخلوا باب، الأول دخل... والثاني بعده."]
        await event.edit(f"😂 {random.choice(js)}")
    elif kind == "quiz":
        q, correct, _ = random.choice(QUESTIONS)
        await event.edit(f"❓ {q}\n(الجواب: ||{correct}||)")

@client.on(events.NewMessage)
async def main_handler(event):
    if not event.is_group: return
    chat_id, user_id = event.chat_id, event.sender_id
    text = norm(event.raw_text or "")
    if not is_enabled(chat_id): return
    add_msgs(chat_id, user_id, 1)

    # Auto-detect developer
    try:
        sender = await event.get_sender()
        uname = getattr(sender, "username", None)
        if uname and is_dev_username(uname):
            if RANK_INDEX.get(get_rank(chat_id, user_id), 0) < RANK_INDEX.get(DEV_RANK, 0):
                set_rank(chat_id, user_id, DEV_RANK)
    except Exception:
        pass

    # Auto-detect group owner (creator)
    try:
        perms = await event.get_permissions()
        if perms and getattr(perms, "is_creator", False):
            if RANK_INDEX.get(get_rank(chat_id, user_id), 0) < RANK_INDEX.get(OWNER_RANK, 0):
                set_rank(chat_id, user_id, OWNER_RANK)
    except Exception:
        pass

    qdata = DATA.get("questions", {}).get(str(chat_id))
    if qdata and not qdata.get("answered"):
        if text == norm(qdata["correct"]):
            await event.reply("✅ صح! عاشت ايدك")
            add_points(chat_id, user_id, 1)
            qdata["answered"] = True
            save_data(DATA)
            return
        elif text in [norm(a) for a in qdata.get("wrong", [])]:
            await event.reply(f"❌ غلط! الجواب الصحيح: ({qdata['correct']})")
            qdata["answered"] = True
            save_data(DATA)
            return

    if text in ("ايدي", "الايدي", "id", "ا"):
        await send_id_card(event, chat_id, user_id); return
    if text in ("تغيير الكليشه", "تغيير الكليشة", "تغيير الايدي", "تغيير_الكليشه"):
        if not has_rank(chat_id, user_id, "ادمن") and not is_dev(user_id):
            await event.reply("❌ للمشرفين أو أعلى."); return
        await open_id_template_menu(event, chat_id, user_id); return
    if text in ("تفعيل الصوره بالايدي", "تفعيل صورة الايدي", "تفعيل الصوره في الايدي", "تفعيل الصورة بالايدي"):
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للمشرفين أو أعلى."); return
        set_id_photo(chat_id, True)
        await event.reply("✅ تم تفعيل صورة الآيدي.")
        return
    if text in ("تعطيل الصوره بالايدي", "تعطيل صورة الايدي", "تعطيل الصوره في الايدي", "تعطيل الصورة بالايدي"):
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للمشرفين أو أعلى."); return
        set_id_photo(chat_id, False)
        await event.reply("✅ تم تعطيل صورة الآيدي.")
        return

    if flood_check(chat_id, user_id):
        if not has_rank(chat_id, user_id, "ادمن"):
            await add_warn(event, "سبام / رسائل سريعة")
        return

    if not has_rank(chat_id, user_id, "ادمن"):
        if is_locked(chat_id, "links") and re.search(r"(https?://|t\.me/|www\.)", text, re.I):
            await add_warn(event, "إرسال روابط مقفلة"); return
        if is_locked(chat_id, "forward") and event.fwd_from:
            await add_warn(event, "التوجيه مقفل"); return
        if is_locked(chat_id, "photo") and event.photo:
            await add_warn(event, "الصور مقفلة"); return
        if is_locked(chat_id, "video") and event.video:
            await add_warn(event, "الفيديو مقفل"); return
        if is_locked(chat_id, "sticker") and event.sticker:
            await add_warn(event, "الملصقات مقفلة"); return
        if is_locked(chat_id, "gif") and event.gif:
            await add_warn(event, "المتحركات مقفلة"); return
        if is_locked(chat_id, "voice") and event.voice:
            await add_warn(event, "الصوتيات مقفلة"); return
        if is_locked(chat_id, "document") and event.document and not (event.photo or event.video or event.voice or event.gif):
            await add_warn(event, "الملفات مقفلة"); return
        if is_locked(chat_id, "badwords"):
            for w in DATA.get("blacklist", {}).get(str(chat_id), []):
                if w and w in text:
                    await add_warn(event, f"كلمة ممنوعة: {w}"); return

    if text.startswith("رفع "):
        parts = text.split()
        if len(parts) < 2: return
        rank = parts[1]
        if rank not in RANKS:
            await event.reply(f"الرتب المتاحة: {', '.join(RANKS[1:])}"); return
        if not can_promote(get_rank(chat_id, user_id), rank):
            await event.reply(f"❌ ما تكدر ترفع رتبة {rank}."); return
        reply = await event.get_reply_message()
        if not reply:
            await event.reply("رد على رسالة العضو أولاً."); return
        set_rank(chat_id, reply.sender_id, rank)
        await event.reply(f"✅ تم رفع العضو إلى رتبة {rank}")
        return

    if text.startswith("تنزيل "):
        parts = text.split()
        if len(parts) < 2: return
        rank = parts[1]
        if rank not in RANKS:
            await event.reply("رتبة غير صحيحة."); return
        actor_rank = get_rank(chat_id, user_id)
        if actor_rank != DEV_RANK and RANK_INDEX.get(actor_rank,0) <= RANK_INDEX.get(rank,0):
            await event.reply("❌ ما تكدر تنزل هذي الرتبة."); return
        reply = await event.get_reply_message()
        if not reply: return
        set_rank(chat_id, reply.sender_id, rank)
        await event.reply(f"✅ تم تنزيل العضو إلى رتبة {rank}")
        return

    if text == "رتبتي":
        await event.reply(f"👤 رتبتك: {get_rank(chat_id, user_id)}"); return
    if text == "نقاطي":
        await event.reply(f"💰 نقاطك: {get_points(chat_id, user_id)}"); return
    if text in ("بيع نقاط", "بيع_نقاط"):
        p = get_points(chat_id, user_id)
        if p <= 0:
            await event.reply("ما عندك نقاط تبيعها."); return
        add_msgs(chat_id, user_id, p * POINTS_PER_MSG)
        DATA["points"][str(chat_id)][str(user_id)] = 0
        save_data(DATA)
        await event.reply(f"✅ بعت {p} نقطة مقابل {p*POINTS_PER_MSG} رسالة تفاعل.")
        return
    if text.startswith("اضف رسائل"):
        if not has_rank(chat_id, user_id, "مدير"):
            await event.reply("❌ للمدير أو أعلى."); return
        parts = text.split()
        if len(parts) < 3 or not parts[2].isdigit():
            await event.reply("الاستخدام: اضف رسائل [عدد]"); return
        add_msgs(chat_id, user_id, int(parts[2]))
        await event.reply(f"✅ تمت إضافة {parts[2]} رسالة."); return
    if text.startswith("اضف نقاط"):
        if not has_rank(chat_id, user_id, "مدير"):
            await event.reply("❌ للمدير أو أعلى."); return
        parts = text.split()
        if len(parts) < 3 or not parts[2].isdigit():
            await event.reply("الاستخدام: اضف نقاط [عدد]"); return
        add_points(chat_id, user_id, int(parts[2]))
        await event.reply(f"✅ تمت إضافة {parts[2]} نقطة."); return

    if text in ("العاب", "ألعاب"):
        await event.reply("🎮 اختر لعبة:", buttons=build_games_menu()); return
    if text in ("حجر", "ورقة", "مقص"):
        bot_choice = random.choice(["حجر","ورقة","مقص"])
        if text == bot_choice:
            await event.reply(f"تعادل! أنا اخترت {bot_choice}")
        elif (text=="حجر" and bot_choice=="مقص") or (text=="ورقة" and bot_choice=="حجر") or (text=="مقص" and bot_choice=="ورقة"):
            await event.reply(f"🎉 فزت! أنا اخترت {bot_choice}")
            add_points(chat_id, user_id, 1)
        else:
            await event.reply(f"😈 خسرت! أنا اخترت {bot_choice}")
        return
    if text == "نرد":
        await event.reply(f"🎲 {random.randint(1,6)}"); return
    if text in ("سؤال", "حزورة"):
        if text == "سؤال": await ask_question(event, chat_id)
        else: await ask_riddle(event, chat_id)
        return
    if text in ("كت", "صراحة", "صراحه"):
        await send_fun(event, "chat" if text=="كت" else "truth"); return
    if text == "نكتة":
        await send_fun(event, "joke"); return

    if text.startswith("كتم"):
        if not is_admin(chat_id, user_id): return
        reply = await event.get_reply_message()
        if not reply: return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=timedelta(days=1), send_messages=True, send_media=True)))
        await event.reply("🔇 تم الكتم."); return
    if text.startswith("طرد"):
        if not is_admin(chat_id, user_id): return
        reply = await event.get_reply_message()
        if not reply: return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=timedelta(seconds=60), view_messages=True)))
        await event.reply("👢 تم الطرد."); return
    if text.startswith("حظر"):
        if not is_admin(chat_id, user_id): return
        reply = await event.get_reply_message()
        if not reply: return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=None, view_messages=True)))
        await event.reply("🚫 تم الحظر."); return
    if text == "تحذير":
        if not is_admin(chat_id, user_id): return
        await add_warn(event, "تحذير إداري"); return
    if text == "مسح_تحذيرات":
        if not is_admin(chat_id, user_id): return
        DATA.setdefault("warns", {})[str(chat_id)] = {}
        save_data(DATA)
        await event.reply("✅ تم مسح التحذيرات."); return
    if text.startswith("ترحيب "):
        if not is_admin(chat_id, user_id): return
        DATA.setdefault("welcome", {})[str(chat_id)] = event.raw_text[len("ترحيب "):].strip()
        save_data(DATA)
        await event.reply("✅ تم تعيين الترحيب."); return
    if text == "مسح_ترحيب":
        if not is_admin(chat_id, user_id): return
        DATA.setdefault("welcome", {}).pop(str(chat_id), None)
        save_data(DATA)
        await event.reply("✅ تم مسح الترحيب."); return
    if text.startswith("قفل "):
        if not is_admin(chat_id, user_id): return
        kind = text.split(" ", 1)[1].strip()
        set_lock(chat_id, kind, True)
        await event.reply(f"✅ تم قفل {kind}."); return
    if text.startswith("فتح "):
        if not is_admin(chat_id, user_id): return
        kind = text.split(" ", 1)[1].strip()
        set_lock(chat_id, kind, False)
        await event.reply(f"✅ تم فتح {kind}."); return
    if text == "قفل":
        if not is_admin(chat_id, user_id): return
        for k in ["links","photo","video","sticker","document","voice","gif","forward","badwords"]:
            set_lock(chat_id, k, True)
        await event.reply("✅ تم قفل كل شيء."); return
    if text == "فتح":
        if not is_admin(chat_id, user_id): return
        for k in ["links","photo","video","sticker","document","voice","gif","forward","badwords"]:
            set_lock(chat_id, k, False)
        await event.reply("✅ تم فتح كل شيء."); return

    if text in ("الاوامر", "اوامر", "start", "help"):
        await event.reply(
            "🤖 **أوامر البوت**\n\n"
            "👑 الرتب: رفع [رتبة] | تنزيل [رتبة] | رتبتي\n"
            "💰 النقاط: نقاطي | بيع نقاط | توب | ترند\n"
            "🎮 الألعاب: العاب | حجر | ورقة | مقص | نرد | سؤال | حزورة\n"
            "📚 التسلية: كت | صراحة | نكتة\n"
            "🛡️ الحماية: كتم | طرد | حظر | تحذير | قفل [نوع] | فتح [نوع]\n"
            "⚙️ الإعدادات: ترحيب [نص] | مسح_ترحيب\n"
            "💬 التفاعل: اضف رسائل [عدد] | اضف نقاط [عدد]\n"
            "🪪 الآيدي: ايدي | تغيير الكليشه | تفعيل الصوره بالايدي | تعطيل الصوره بالايدي\n"
            "👑 المالك: المالك | المطور",
            buttons=build_main_menu()
        ); return

    if text in ("المالك", "المطور"):
        if text == "المالك":
            owner = None
            try:
                chat = await event.get_chat()
                if getattr(chat, "creator_id", None):
                    owner = await client.get_entity(chat.creator_id)
            except Exception:
                pass
            if owner:
                await event.reply(f"👑 مالك المجموعة: @{owner.username}" if owner.username else f"👑 مالك المجموعة: {owner.first_name}")
            else:
                await event.reply("👑 المالك غير معروف.")
        else:
            dev = await client.get_me()
            await event.reply(f"🛠️ المطور: @{dev.username}")
        return

@client.on(events.ChatAction)
async def welcome_handler(event):
    if event.user_joined or event.user_added:
        await send_welcome(event)

async def main():
    await client.start(bot_token=BOT_TOKEN)
    print("Bot running ->", (await client.get_me()).username)
    await client.run_until_disconnected()

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    asyncio.run(main())
