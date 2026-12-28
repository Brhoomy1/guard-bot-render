import os
from flask import Flask
from threading import Thread
from telethon.sessions import StringSession
import json, os, re, time, random, asyncio, base64
from datetime import timedelta
from telethon import TelegramClient, events
from telethon.tl.custom import Button
from telethon.tl.functions.channels import EditBannedRequest, GetParticipantsRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import (
    ChatBannedRights,
    ChannelParticipantAdmin,
    ChannelParticipantCreator,
    ChannelParticipantsAdmins,
    ChatParticipantCreator,
)

API_ID = int(os.environ.get("API_ID", "2040"))
API_HASH = os.environ.get("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9279071882:AAE0hprGfV6feg4ASfefMI_rgmCETTWLazk")

DEV_USERNAME = "@C5_SC"
DATA_FILE = "bot_data.json"
SESSION_STRING = os.environ.get("SESSION", "")
SESSION_FOR_CLIENT = StringSession(SESSION_STRING)

SOCKS_HOST = "127.0.0.1"
SOCKS_PORT = 10808

ACTIVE_CLIENT = None
ACTIVE_HANDLERS = 0
MAX_CONCURRENT_HANDLERS = 40
LAST_MSG_ID = {}
OLD_MSG_THRESHOLD = 600
HANDLER_LOCK = None

SETTINGS_TEXT = "إعدادات الحماية\nاضغط على الزر للتبديل: ✅ مفعل | ❌ معطل"

SETTING_FEATURES = [
    ("links", "الروابط"),
    ("forward", "التوجيه"),
    ("photo", "الصور"),
    ("video", "الفيديو"),
    ("sticker", "الملصقات"),
    ("gif", "الـ GIF"),
    ("voice", "الصوتيات"),
    ("document", "الملفات"),
]

CHAT_QUESTIONS = [
    "شنو اكثر شي تحب تسويه بوقت فراغك؟",
    "لو تگدر تسافر لأي مكان بالعالم، وين تختار؟",
    "شنو البلد اللي زرته وعجبك اكثر من غيره؟",
    "شنو اكلة تحبها كلش؟",
    "شنو هوايتك المفضلة؟",
    "شنو الشي اللي تحلم تسويه بالمستقبل؟",
    "منو الشخص اللي تحب تكعد وياه وتسولف؟",
    "شنو الفلم أو المسلسل اللي ما تمل منه؟",
    "لو عندك مليون دولار شنو أول شي تسويه؟",
    "شنو المكان اللي تحس بيه راحة أكثر؟",
    "شنو أحلى سفرة سافرتها بحياتك؟",
    "شنو الشي اللي يخليك تبتسم بسرعة؟",
    "شنو أكثر شي يزعجك؟",
    "شنو أفضل هدية استلمتها؟",
    "شنو حلمك الكبير؟",
    "لو تسوي مشروع صغير شنو يكون؟",
    "شنو أحلى ذكرى عندك؟",
    "شنو نوع الأكل اللي ما تاكله أبد؟",
    "شنو أكثر مكان تحب تروحله بالويكند؟",
    "شنو الشي اللي تحب تتعلمه هسه؟",
]

RIDDLES = [
    {"q": "أخضر بالحقل، أسود بالسوق، أحمر بالبيت؟", "keys": ["شاي", "چاي"], "ans": "الشاي"},
    {"q": "شي عنده أسنان وما يعض؟", "keys": ["مشط"], "ans": "المشط"},
    {"q": "بيت ما بيه باب ولا نافذة؟", "keys": ["بيت شعر", "شعر", "خيمه"], "ans": "بيت الشعر"},
    {"q": "شي كل ما تأخذ منه يكبر؟", "keys": ["حفره", "حفرة", "حفريه"], "ans": "الحفرة"},
    {"q": "شي كله عيون وما يشوف؟", "keys": ["منخل", "غربال"], "ans": "المنخل"},
    {"q": "شي يكتب ولا يقرأ؟", "keys": ["قلم"], "ans": "القلم"},
    {"q": "شي يسمع بلا أذن ويتكلم بلا لسان؟", "keys": ["هاتف", "تلفون", "تليفون", "موبايل"], "ans": "الهاتف"},
    {"q": "شي إذا أكل عاش وإذا شرب مات؟", "keys": ["نار"], "ans": "النار"},
    {"q": "شي كل ما زاد نقص؟", "keys": ["عمر"], "ans": "العمر"},
    {"q": "شي له أوراق وما هو شجرة؟", "keys": ["كتاب"], "ans": "الكتاب"},
    {"q": "شي يطير بلا جناح ويبكي بلا عين؟", "keys": ["سحاب", "غيم", "مطر"], "ans": "السحاب"},
    {"q": "شي إذا دخل الماء ما يبتل؟", "keys": ["ضوء", "نور", "ظل"], "ans": "الضوء أو الظل"},
]

TRUTH_QUESTIONS = [
    "كم مره سرقت من أهلك وأنت صغير؟",
    "شنو أكبر كذبة كذبتها على أبوك أو أمك؟",
    "كم مره أبوك كاتلك؟",
    "شنو أقوى كتلة أكلتها؟",
    "شنو أكثر شي محرج صارلك بالمدرسة؟",
    "كم مره بكيت على شي تافه؟",
    "شنو الشي اللي تخفيه عن أهلك؟",
    "منو آخر شخص زعلته ومحد يعرف؟",
    "كم مره سويت نفسك نايم عشان ما تشتغل؟",
    "شنو أسوأ أكلة سويتها أو أكلتها بالغلط؟",
    "شنو أكثر عادة سيئة عندك؟",
    "كم مره تأخرت على الدوام أو المدرسة وشنو عذرك؟",
    "شنو أكثر شي تخاف منه؟",
    "منو الشخص اللي تتمنى تصير مثله؟",
    "شنو أغرب شي سويته بالحلم؟",
    "كم مره كذبت على صاحبك وطلع بكذبك؟",
]

PRAISES = ["عاشت ايدك", "معلم", "عبقري", "ذكي", "نسبة ذكائك خارقة"]

def norm_ar(t: str) -> str:
    if not t:
        return ""
    t = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", t)
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    return t.strip()

def norm_answer(s: str) -> str:
    s = norm_ar(s)
    s = s.replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"groups": {}, "users": {}, "guesses": {}, "last_fun": {}, "pending_riddles": {}}

def save_data(d):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)

DATA = load_data()

def get_group(chat_id):
    cid = str(chat_id)
    if cid not in DATA["groups"]:
        DATA["groups"][cid] = {
            "locks": {}, "badwords": [], "warns": {},
            "anti_flood": True, "flood_limit": 6,
            "flood_window": 8, "welcome": None,
        }
    return DATA["groups"][cid]

FLOOD_CACHE = {}

def pick_random(cat, items, chat_id):
    last_map = DATA.setdefault("last_fun", {}).setdefault(str(chat_id), {})
    last = last_map.get(cat)
    choices = [i for i in range(len(items)) if i != last]
    idx = random.choice(choices) if choices else random.randrange(len(items))
    last_map[cat] = idx
    save_data(DATA)
    return items[idx]

async def wait_active_client(timeout=15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        c = ACTIVE_CLIENT
        if c is not None:
            try:
                if c.is_connected():
                    return c
            except Exception:
                pass
        await asyncio.sleep(0.3)
    return None

async def safe_send(chat_id, text, buttons=None, reply_to=None, timeout=4):
    c = await wait_active_client(15)
    if c is None:
        return None
    for _ in range(3):
        c = ACTIVE_CLIENT or c
        try:
            if not c.is_connected():
                c = await wait_active_client(10)
                if c is None:
                    return None
            kwargs = {"buttons": buttons} if buttons else {}
            if reply_to is not None:
                kwargs["reply_to"] = reply_to
            return await asyncio.wait_for(c.send_message(chat_id, text, **kwargs), timeout=timeout)
        except Exception:
            await asyncio.sleep(0.4)
    return None

async def safe_reply(event, text, buttons=None, parse_mode=None, timeout=4):
    c = await wait_active_client(15)
    if c is None:
        return None
    for _ in range(3):
        c = ACTIVE_CLIENT or c
        try:
            if not c.is_connected():
                c = await wait_active_client(10)
                if c is None:
                    return None
            kwargs = {}
            if buttons:
                kwargs["buttons"] = buttons
            if parse_mode:
                kwargs["parse_mode"] = parse_mode
            return await asyncio.wait_for(c.send_message(event.chat_id, text, reply_to=event.id, **kwargs), timeout=timeout)
        except Exception:
            await asyncio.sleep(0.4)
    return None

async def get_reply_msg(event):
    c = await wait_active_client(5)
    if c is None:
        return None
    try:
        if event.reply_to_msg_id:
            return await c.get_messages(event.chat_id, ids=event.reply_to_msg_id)
    except Exception:
        pass
    return None

async def send_fun_message(chat_id, kind):
    if kind == "chat":
        q = pick_random("chat", CHAT_QUESTIONS, chat_id)
        await safe_send(chat_id, f"كت: {q}")
    elif kind == "truth":
        q = pick_random("truth", TRUTH_QUESTIONS, chat_id)
        await safe_send(chat_id, f"صراحه: {q}")
    elif kind == "riddle":
        r = pick_random("riddle", RIDDLES, chat_id)
        DATA.setdefault("pending_riddles", {})[str(chat_id)] = {
            "keys": r["keys"], "ans": r["ans"], "until": time.time() + 180
        }
        save_data(DATA)
        await safe_send(chat_id, f"حزوره: {r['q']}\nاكتب الجواب")

def is_known_command(raw, t):
    if t in {
        "حزوره", "حزورة", "صراحه", "صراحة", "كت", "دردشه", "دردشة",
        "الاوامر", "اوامر", "start", "help", "العاب", "الاعدادات", "اعدادات",
        "ضبط", "الحمايه", "الحماية", "المالك", "مالك", "مالك المجموعه",
        "المطور", "مطور", "مطور البوت", "مسح_انذارات", "مسح الانذارات",
        "مسح_ترحيب", "رتبتي", "rank", "المسؤولين", "المسوولين", "المسئولين",
        "نرد", "عمله", "عملة", "نكته", "نكتة", "سوال", "سؤال", "صدق", "تخمين"
    }:
        return True
    if re.match(r"^(قفل|فتح)\s+", t): return True
    if re.match(r"^(حظر|طرد|كتم|فك_كتم|انذار)(?:\s|$)", t): return True
    if re.match(r"^(كلمه|كلمة|حذف_كلمه|حذف_كلمة|ترحيب|رتبه|رتبة|حب|اغنيه|اغنية|رقم)(?:\s|$)", t): return True
    if raw and re.match(r"^(كلمة|ترحيب|اغنية|حب)\s+", raw): return True
    return False

async def is_admin(event):
    if event.out:
        return True
    try:
        c = ACTIVE_CLIENT
        if c is None:
            return False
        sender = await event.get_sender()
        if sender and getattr(sender, "username", None) and f"@{sender.username}".lower() == DEV_USERNAME.lower():
            return True
        if event.is_private:
            return False
        perms = await c.get_permissions(event.chat_id, event.sender_id)
        return bool(perms and (getattr(perms, "is_admin", False) or getattr(perms, "is_creator", False)))
    except Exception:
        return False

async def is_admin_cb(client, chat_id, user_id, username=None):
    if username and f"@{username}".lower() == DEV_USERNAME.lower():
        return True
    try:
        c = ACTIVE_CLIENT or client
        perms = await c.get_permissions(chat_id, user_id)
        return bool(perms and (getattr(perms, "is_admin", False) or getattr(perms, "is_creator", False)))
    except Exception:
        return False

async def fetch_group_owner(chat_id):
    c = await wait_active_client(10)
    if c is None:
        return None, None
    chat = None
    try:
        chat = await c.get_entity(chat_id)
    except Exception:
        pass
    try:
        res = await c(GetParticipantsRequest(
            channel=chat_id, filter=ChannelParticipantsAdmins(),
            offset=0, limit=100, hash=0
        ))
        users_by_id = {u.id: u for u in getattr(res, "users", [])}
        for part in getattr(res, "participants", []):
            if isinstance(part, ChannelParticipantCreator):
                user = users_by_id.get(part.user_id)
                if not user:
                    try: user = await c.get_entity(part.user_id)
                    except Exception: user = None
                return user, part.user_id
    except Exception:
        pass
    try:
        raw_chat_id = getattr(chat, "id", chat_id)
        full = await c(GetFullChatRequest(chat_id=raw_chat_id))
        full_chat = getattr(full, "full_chat", None)
        parts_obj = getattr(full_chat, "participants", None)
        users_by_id = {u.id: u for u in getattr(full, "users", [])}
        for p in getattr(parts_obj, "participants", []):
            if isinstance(p, ChatParticipantCreator):
                user = users_by_id.get(p.user_id)
                if not user:
                    try: user = await c.get_entity(p.user_id)
                    except Exception: user = None
                return user, p.user_id
    except Exception:
        pass
    try:
        if chat and getattr(chat, "creator_id", None):
            user = await c.get_entity(chat.creator_id)
            return user, chat.creator_id
    except Exception:
        pass
    return None, None

async def punish(event, group, reason, user_id):
    warns = group["warns"]
    uid = str(user_id)
    warns[uid] = warns.get(uid, 0) + 1
    save_data(DATA)
    try:
        c = ACTIVE_CLIENT
        if c: await event.delete()
    except Exception:
        pass
    if warns[uid] >= 3:
        try:
            c = await wait_active_client(10)
            if c:
                await c(EditBannedRequest(
                    channel=event.chat_id, participant=user_id,
                    banned_rights=ChatBannedRights(
                        until_date=timedelta(days=1),
                        send_messages=True, send_media=True, send_stickers=True,
                        send_gifs=True, send_games=True, send_inline=True, embed_links=True,
                    ),
                ))
                warns[uid] = 0
                save_data(DATA)
                await safe_send(event.chat_id, f"تم كتم العضو 24 ساعة بسبب: {reason}")
        except Exception as e:
            await safe_send(event.chat_id, f"انذار ({warns[uid]}/3) - {reason} | خطا: {e}")
    else:
        await safe_send(event.chat_id, f"تحذير ({warns[uid]}/3) بسبب: {reason}")

def build_settings_buttons(group):
    rows = []
    buf = []
    locks = group.get("locks", {})
    for key, label in SETTING_FEATURES:
        enabled = bool(locks.get(key, False))
        icon = "✅" if enabled else "❌"
        glass = "🫧" if enabled else "◻️"
        buf.append(Button.inline(f"{glass} {label} {icon}", f"tgl:{key}".encode()))
        if len(buf) == 2:
            rows.append(buf)
            buf = []
    if buf:
        rows.append(buf)
    af = bool(group.get("anti_flood", True))
    rows.append([Button.inline(f"{'🫧' if af else '◻️'} مكافحة السبام {'✅' if af else '❌'}", b"tgl:anti_flood")])
    rows.append([Button.inline("🫧 تحديث", b"tgl:refresh"), Button.inline("◻️ إغلاق", b"tgl:close")])
    return rows

def build_client():
    cl = TelegramClient(
        SESSION_FOR_CLIENT,
        API_ID,
        API_HASH,
        connection_retries=10,
        retry_delay=3,
        timeout=20,
        auto_reconnect=True,
    )
    try:
        cl._sender._ping_delay = 15
    except Exception:
        pass

    async def _handle_message(event, cl_):
        raw = event.raw_text or ""
        t = norm_ar(raw)

        if raw and not event.out:
            pend_map = DATA.get("pending_riddles", {})
            cid = str(event.chat_id)
            pend = pend_map.get(cid)
            if pend:
                if time.time() >= pend.get("until", 0):
                    pend_map.pop(cid, None)
                    save_data(DATA)
                elif not is_known_command(raw, t):
                    un = norm_answer(raw)
                    correct = any(norm_answer(k) in un for k in pend.get("keys", []))
                    if correct:
                        await safe_reply(event, f"{random.choice(PRAISES)}!")
                    else:
                        await safe_reply(event, f"غلط! الجواب الصحيح: ({pend.get('ans','')})")
                    pend_map.pop(cid, None)
                    save_data(DATA)
                    return

        if t in ("كت", "دردشه", "دردشة"):
            await send_fun_message(event.chat_id, "chat")
            return
        if t in ("حزوره", "حزورة"):
            await send_fun_message(event.chat_id, "riddle")
            return
        if t in ("صراحه", "صراحة"):
            await send_fun_message(event.chat_id, "truth")
            return

        if not event.is_group:
            if t in ("المطور", "مطور", "مطور البوت"):
                dev = DEV_USERNAME.lstrip("@")
                await safe_reply(
                    event,
                    f"مطور البوت: @{dev}",
                    buttons=[[Button.url("مراسلة المطور", f"https://t.me/{dev}")]]
                )
            elif t in ("الاوامر", "اوامر", "start", "help"):
                await safe_reply(event, "اكتب الاوامر داخل مجموعة.")
            return

        if not await is_admin(event):
            group = get_group(event.chat_id)
            text = event.raw_text or ""
            locks = group.get("locks", {})
            if group.get("anti_flood", True):
                uid = event.sender_id
                now = time.time()
                hist = [x for x in FLOOD_CACHE.get((event.chat_id, uid), []) if now - x <= group.get("flood_window", 8)]
                hist.append(now)
                FLOOD_CACHE[(event.chat_id, uid)] = hist
                if len(hist) > group.get("flood_limit", 6):
                    await punish(event, group, "سبام / رسائل سريعة", uid); return
            if locks.get("links") and re.search(r"(https?://|t\.me/|www\.)", text, re.I):
                await punish(event, group, "ارسال روابط مقفلة", event.sender_id); return
            if locks.get("forward") and event.fwd_from:
                await punish(event, group, "التوجيه مقفل", event.sender_id); return
            if locks.get("photo") and event.photo:
                await punish(event, group, "الصور مقفلة", event.sender_id); return
            if locks.get("video") and event.video:
                await punish(event, group, "الفيديو مقفل", event.sender_id); return
            if locks.get("sticker") and event.sticker:
                await punish(event, group, "الملصقات مقفلة", event.sender_id); return
            if locks.get("gif") and event.gif:
                await punish(event, group, "GIF مقفلة", event.sender_id); return
            if locks.get("voice") and event.voice:
                await punish(event, group, "الصوتيات مقفلة", event.sender_id); return
            if locks.get("document") and event.document and not (event.photo or event.video or event.voice or event.gif):
                await punish(event, group, "الملفات مقفلة", event.sender_id); return
            for w in group.get("badwords", []):
                if w and w in text:
                    await punish(event, group, f"كلمة ممنوعة: {w}", event.sender_id); return

        if t in ("المالك", "مالك", "مالك المجموعه"):
            user, uid = await fetch_group_owner(event.chat_id)
            if user and getattr(user, "username", None):
                uname = user.username
                await safe_reply(
                    event,
                    f"مالك المجموعة الحالي: @{uname}",
                    buttons=[[Button.url("مراسلة المالك", f"https://t.me/{uname}")]]
                )
            elif user:
                name = getattr(user, "first_name", "المالك")
                await safe_reply(event, f"مالك المجموعة الحالي: [{name}](tg://user?id={user.id})", parse_mode="md")
            elif uid:
                await safe_reply(event, f"مالك المجموعة الحالي: [المالك](tg://user?id={uid})", parse_mode="md")
            else:
                await safe_reply(event, "ما كدرت اجيب مالك المجموعة حاليا (تاكد ان البوت مشرف).")
            return

        if t in ("المطور", "مطور", "مطور البوت"):
            dev = DEV_USERNAME.lstrip("@")
            await safe_reply(
                event,
                f"مطور البوت: @{dev}",
                buttons=[[Button.url("مراسلة المطور", f"https://t.me/{dev}")]]
            )
            return

        if t in ("الاوامر", "اوامر", "start", "help"):
            await safe_reply(
                event,
                "بوت الحماية والترفيه\n\n"
                "قفل [روابط|توجيه|صور|فيديو|ملصقات|gif|صوت|ملفات]\n"
                "فتح [النوع]\n"
                "كلمة [كلمة] | حذف_كلمة [كلمة] | مسح_انذارات\n"
                "حظر | طرد | كتم | فك_كتم | انذار (بالرد)\n"
                "رتبة [الرتبة] (بالرد) | رتبتي | المسؤولين\n"
                "ترحيب [النص] | مسح_ترحيب\n"
                "العاب | نرد | عملة | حجر [حجر/ورقة/مقص]\n"
                "تخمين | رقم [1-10] | نكتة | سؤال | صدق | حب [اسم]\n"
                "اغنية [اسم الاغنية]\n"
                "كت | حزوره | صراحه\n"
                "اكتب المالك أو المطور للتواصل.",
                buttons=[[Button.inline("🫧 فتح الإعدادات", b"open_settings")]]
            )
            return

        if t in ("الاعدادات", "اعدادات", "ضبط", "الحمايه", "الحماية"):
            group = get_group(event.chat_id)
            await safe_reply(event, SETTINGS_TEXT, buttons=build_settings_buttons(group))
            return

        m = re.match(r"^(قفل|فتح)\s+(\S+)$", t)
        if m:
            if not await is_admin(event): return
            action, kind = m.group(1), m.group(2)
            mapping = {
                "روابط": "links", "رابط": "links", "توجيه": "forward",
                "صور": "photo", "صوره": "photo", "فيديو": "video",
                "ملصقات": "sticker", "ستيكر": "sticker", "gif": "gif",
                "صوت": "voice", "ملفات": "document", "ملف": "document"
            }
            key = mapping.get(kind.lower())
            if not key:
                await safe_reply(event, "الانواع: روابط، توجيه، صور، فيديو، ملصقات، gif، صوت، ملفات"); return
            group = get_group(event.chat_id)
            group["locks"][key] = action == "قفل"
            save_data(DATA)
            await safe_reply(event, f"تم {'قفل' if action == 'قفل' else 'فتح'} {kind} {'✅' if action == 'قفل' else '❌'}")
            return

        m = re.match(r"^كلمه\s+(.+)$", t) or re.match(r"^كلمة\s+(.+)$", event.raw_text or "")
        if m:
            if not await is_admin(event): return
            w = m.group(1).strip()
            group = get_group(event.chat_id)
            if w not in group["badwords"]:
                group["badwords"].append(w); save_data(DATA)
            await safe_reply(event, f"تمت اضافة الكلمة: {w}")
            return

        m = re.match(r"^حذف_كلمه\s+(.+)$", t) or re.match(r"^حذف_كلمة\s+(.+)$", event.raw_text or "")
        if m:
            if not await is_admin(event): return
            w = m.group(1).strip()
            group = get_group(event.chat_id)
            if w in group["badwords"]:
                group["badwords"].remove(w); save_data(DATA)
            await safe_reply(event, f"تم حذف الكلمة: {w}")
            return

        if t in ("مسح_انذارات", "مسح الانذارات"):
            if not await is_admin(event): return
            get_group(event.chat_id)["warns"] = {}; save_data(DATA)
            await safe_reply(event, "تم مسح الانذارات.")
            return

        m = re.match(r"^(حظر|طرد|كتم|فك_كتم|انذار)(?:\s|$)", t)
        if m:
            if not await is_admin(event): return
            cmd = m.group(1)
            reply = await get_reply_msg(event)
            target_id = reply.sender_id if reply else None
            if not target_id:
                parts = event.raw_text.split()
                if len(parts) > 1:
                    try:
                        c = await wait_active_client(5)
                        if c: target_id = (await c.get_entity(parts[1])).id
                    except Exception: pass
            if not target_id:
                await safe_reply(event, "رد على رسالة العضو."); return
            try:
                c = await wait_active_client(10)
                if not c: return
                if cmd == "حظر":
                    await c(EditBannedRequest(event.chat_id, target_id, ChatBannedRights(until_date=None, view_messages=True)))
                    await safe_reply(event, "تم الحظر.")
                elif cmd == "طرد":
                    await c(EditBannedRequest(event.chat_id, target_id, ChatBannedRights(until_date=timedelta(seconds=60), view_messages=True)))
                    await c(EditBannedRequest(event.chat_id, target_id, ChatBannedRights(until_date=None)))
                    await safe_reply(event, "تم الطرد.")
                elif cmd == "كتم":
                    await c(EditBannedRequest(event.chat_id, target_id, ChatBannedRights(until_date=timedelta(days=1), send_messages=True, send_media=True, send_stickers=True, send_gifs=True, send_games=True, send_inline=True, embed_links=True)))
                    await safe_reply(event, "تم الكتم 24 ساعة.")
                elif cmd == "فك_كتم":
                    await c(EditBannedRequest(event.chat_id, target_id, ChatBannedRights(until_date=None)))
                    await safe_reply(event, "تم فك الكتم.")
                elif cmd == "انذار":
                    await punish(event, get_group(event.chat_id), "انذار اداري", target_id)
            except Exception as e:
                await safe_reply(event, f"خطا: {e}")
            return

        m = re.match(r"^ترحيب\s+(.+)$", event.raw_text or "")
        if m:
            if not await is_admin(event): return
            get_group(event.chat_id)["welcome"] = m.group(1); save_data(DATA)
            await safe_reply(event, "تم حفظ الترحيب.")
            return

        if t == "مسح_ترحيب":
            if not await is_admin(event): return
            get_group(event.chat_id)["welcome"] = None; save_data(DATA)
            await safe_reply(event, "تم مسح الترحيب.")
            return

        if re.match(r"^رتبه(?:\s|$)", t) or re.match(r"^رتبة(?:\s|$)", event.raw_text or ""):
            if not await is_admin(event): return
            reply = await get_reply_msg(event)
            if not reply:
                await safe_reply(event, "رد على رسالة العضو ثم اكتب: رتبة ادمن"); return
            rank = re.sub(r"^رتب[ةه]\s*", "", event.raw_text or "").strip() or "عضو"
            DATA["users"][str(reply.sender_id)] = rank; save_data(DATA)
            await safe_reply(event, f"تم اعطاء رتبة: {rank}")
            return

        if t in ("رتبتي", "rank"):
            c = await wait_active_client(5)
            if not c: return
            try:
                sender = await c.get_entity(event.sender_id)
                rank = DATA["users"].get(str(sender.id))
                if not rank:
                    perms = await c.get_permissions(event.chat_id, event.sender_id)
                    rank = "المالك/ادمن" if getattr(perms, "is_admin", False) or getattr(perms, "is_creator", False) else "عضو"
                await safe_reply(event, f"{sender.first_name}\nرتبتك: {rank}")
            except Exception:
                await safe_reply(event, "تعذر جلب الرتبة حاليا.")
            return

        if t in ("المسؤولين", "المسوولين", "المسئولين"):
            if not event.is_group: return
            c = await wait_active_client(10)
            if not c: return
            lines = []
            try:
                res = await c(GetParticipantsRequest(channel=event.chat_id, filter=ChannelParticipantsAdmins(), offset=0, limit=100, hash=0))
                users = {u.id: u for u in getattr(res, "users", [])}
                for part in getattr(res, "participants", []):
                    u = users.get(part.user_id)
                    if not u: continue
                    if isinstance(part, ChannelParticipantCreator):
                        lines.insert(0, f"{u.first_name} (@{u.username})" if u.username else f"{u.first_name}")
                    elif isinstance(part, ChannelParticipantAdmin):
                        lines.append(f"{u.first_name} (@{u.username})" if u.username else f"{u.first_name}")
            except Exception:
                pass
            await safe_reply(event, "المسؤولون:\n" + ("\n".join(lines) if lines else "لا يوجد"))
            return

        if t == "العاب":
            await safe_reply(
                event,
                "الالعاب:\nنرد | عملة | حجر [حجر/ورقة/مقص]\nتخمين | رقم [1-10] | نكتة | سؤال | صدق | حب [اسم]\nكت | حزوره | صراحه",
                buttons=[
                    [Button.inline("نرد", b"game_dice"), Button.inline("عملة", b"game_coin")],
                    [Button.inline("حجر/ورقة/مقص", b"game_rps"), Button.inline("نكتة", b"game_joke")],
                    [Button.inline("سؤال", b"game_quiz"), Button.inline("نسبة الحب", b"game_love")],
                    [Button.inline("كت", b"fun_chat"), Button.inline("حزوره", b"fun_riddle"), Button.inline("صراحه", b"fun_truth")],
                ],
            )
            return

        if t == "نرد":
            await safe_send(event.chat_id, "🎲")
            try:
                c = ACTIVE_CLIENT
                if c: await event.delete()
            except Exception: pass
            return

        if t == "عمله" or t == "عملة":
            await safe_reply(event, random.choice(["صورة", "نقش"]))
            return

        m = re.match(r"^حجر(?:\s+(\S+))?$", t)
        if m:
            choice = (m.group(1) or "").strip()
            if choice not in ("حجر", "ورقه", "ورقة", "مقص"):
                await safe_reply(event, "اكتب: حجر حجر أو حجر ورقة أو حجر مقص"); return
            if choice == "ورقه": choice = "ورقة"
            bot_c = random.choice(["حجر", "ورقة", "مقص"])
            if choice == bot_c:
                res = "تعادل"
            elif (choice == "حجر" and bot_c == "مقص") or (choice == "ورقة" and bot_c == "حجر") or (choice == "مقص" and bot_c == "ورقة"):
                res = "فزت"
            else:
                res = "البوت فاز"
            await safe_reply(event, f"انت: {choice} | البوت: {bot_c}\nالنتيجة: {res}")
            return

        if t == "نكته" or t == "نكتة":
            await safe_reply(event, random.choice([
                "واحد سال صاحبه: شنو رايك بالذكاء الاصطناعي؟ قال: زين بس يخاف من الكهرباء.",
                "اثنين اذكياء دخلوا باب، الاول دخل... والثاني بعد الاول.",
            ]))
            return

        if t == "سوال" or t == "سؤال":
            q, a = random.choice([("عاصمة اليابان؟", "طوكيو"), ("كم يوم بالسنة؟", "365"), ("اكبر محيط؟", "الهادي")])
            await safe_reply(event, f"{q}\n(الاجابة: {a})")
            return

        if t == "صدق":
            await safe_reply(event, random.choice([
                "ارسل اقدم صورة بمعرضك",
                "اكتب اول اسم خطر ببالك",
                "قول شيء محرج صارلك",
            ]))
            return

        m = re.match(r"^حب\s+(.+)$", event.raw_text or "")
        if m:
            name = m.group(1)
            await safe_reply(event, f"نسبة التوافق بينك وبين {name}: {random.randint(10, 99)}%")
            return

        if t == "تخمين":
            DATA.setdefault("guesses", {})[str(event.chat_id)] = random.randint(1, 10)
            save_data(DATA)
            await safe_reply(event, "خمنت رقما من 1 إلى 10. اكتب رقم [1-10]")
            return

        m = re.match(r"^رقم\s+(\d+)$", t)
        if m:
            g = DATA.get("guesses", {}).get(str(event.chat_id))
            if not g:
                await safe_reply(event, "ابدأ بـ تخمين اولا."); return
            val = int(m.group(1))
            if val == g:
                await safe_reply(event, "صح! الرقم كان " + str(g))
                DATA["guesses"].pop(str(event.chat_id), None); save_data(DATA)
            else:
                await safe_reply(event, "خطا، جرب مرة ثانية.")
            return

        m = re.match(r"^اغنيه\s+(.+)$", t) or re.match(r"^اغنية\s+(.+)$", event.raw_text or "")
        if m:
            query = m.group(1).strip()
            msg = await safe_reply(event, "جاري البحث وتحميل الاغنية...")
            try:
                def download_audio():
                    import yt_dlp
                    ydl_opts = {
                        "format": "bestaudio/best",
                        "outtmpl": "song_%(id)s.%(ext)s",
                        "noplaylist": True, "quiet": True, "socket_timeout": 20,
                        "postprocessors": [{
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "128",
                        }],
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(f"ytsearch1:{query}", download=True)
                        entry = info["entries"][0]
                        return ydl.prepare_filename(entry).rsplit(".", 1)[0] + ".mp3", entry.get("title", query)
                path, title = await asyncio.wait_for(asyncio.to_thread(download_audio), timeout=120)
                c = await wait_active_client(15)
                if c:
                    await asyncio.wait_for(c.send_file(event.chat_id, path, caption=title, reply_to=event.id), timeout=60)
                try: os.remove(path)
                except Exception: pass
            except asyncio.TimeoutError:
                await safe_reply(event, "التحميل طول وايد، جرب مرة ثانية.")
            except Exception as e:
                await safe_reply(event, f"فشل التحميل: {e}")
            return

    @cl.on(events.NewMessage)
    async def main_handler(event):
        global ACTIVE_HANDLERS, HANDLER_LOCK
        if ACTIVE_HANDLERS >= MAX_CONCURRENT_HANDLERS:
            return
        try:
            cid = event.chat_id
            mid = event.id
            if mid is not None:
                if LAST_MSG_ID.get(cid, 0) >= mid:
                    return
                LAST_MSG_ID[cid] = mid
        except Exception:
            pass
        try:
            if event.date and (time.time() - event.date.timestamp()) > OLD_MSG_THRESHOLD:
                return
        except Exception:
            pass
        ACTIVE_HANDLERS += 1
        try:
            if HANDLER_LOCK is None:
                HANDLER_LOCK = asyncio.Lock()
            async with HANDLER_LOCK:
                await asyncio.wait_for(_handle_message(event, cl), timeout=180)
        except Exception as e:
            print(f"handler err: {e}")
        finally:
            ACTIVE_HANDLERS -= 1

    @cl.on(events.ChatAction)
    async def welcome_handler(event):
        global ACTIVE_HANDLERS
        if ACTIVE_HANDLERS >= MAX_CONCURRENT_HANDLERS:
            return
        ACTIVE_HANDLERS += 1
        try:
            if not event.is_group: return
            if event.user_joined or event.user_added:
                group = get_group(event.chat_id)
                c = await wait_active_client(10)
                if not c: return
                user = await event.get_user()
                me = await c.get_me()
                if user and user.id == me.id: return
                w = group.get("welcome") or f"اهلا بك {user.first_name} في المجموعة"
                await safe_send(event.chat_id, w)
        except Exception as e:
            print(f"welcome err: {e}")
        finally:
            ACTIVE_HANDLERS -= 1

    @cl.on(events.CallbackQuery)
    async def callback_handler(event):
        global ACTIVE_HANDLERS
        if ACTIVE_HANDLERS >= MAX_CONCURRENT_HANDLERS:
            return
        ACTIVE_HANDLERS += 1
        try:
            d = event.data.decode()
            chat_id = getattr(event, "chat_id", None)
            if not chat_id:
                try:
                    msg = await event.get_message()
                    chat_id = msg.chat_id if msg else None
                except Exception:
                    chat_id = None

            if d.startswith("tgl:"):
                key = d[4:]
                if key == "close":
                    try:
                        c = ACTIVE_CLIENT
                        if c and event.message_id:
                            await c.delete_messages(chat_id, [event.message_id])
                    except Exception:
                        pass
                    await event.answer("تم الإغلاق")
                    return
                sender = await event.get_sender()
                uname = getattr(sender, "username", None)
                if not chat_id or not await is_admin_cb(cl, chat_id, event.sender_id, uname):
                    await event.answer("للمشرفين فقط", alert=True)
                    return
                group = get_group(chat_id)
                if key != "refresh":
                    if key == "anti_flood":
                        group["anti_flood"] = not bool(group.get("anti_flood", True))
                    else:
                        locks = group.setdefault("locks", {})
                        locks[key] = not bool(locks.get(key, False))
                    save_data(DATA)
                try:
                    c = await wait_active_client(5)
                    if c:
                        await c.edit_message(chat_id, event.message_id, SETTINGS_TEXT, buttons=build_settings_buttons(group))
                except Exception:
                    pass
                await event.answer("تم التبديل")
                return

            if d == "open_settings":
                if not chat_id:
                    await event.answer("افتحها داخل مجموعة", alert=True)
                    return
                group = get_group(chat_id)
                await safe_send(chat_id, SETTINGS_TEXT, buttons=build_settings_buttons(group))
                await event.answer("تم")
                return

            if d in ("fun_chat", "fun_riddle", "fun_truth"):
                kind = {"fun_chat": "chat", "fun_riddle": "riddle", "fun_truth": "truth"}[d]
                if chat_id:
                    await send_fun_message(chat_id, kind)
                await event.answer("تم")
                return

            if d == "game_dice":
                await event.answer("نرد"); await safe_send(chat_id, "🎲")
            elif d == "game_coin":
                res = random.choice(["صورة", "نقش"])
                await event.answer("عملة", alert=True)
                await safe_send(chat_id, f"النتيجة: {res}")
            elif d == "game_rps":
                try:
                    c = ACTIVE_CLIENT
                    if c: await c.edit_message(chat_id, event.message_id, "اكتب: حجر حجر أو ورقة أو مقص")
                except Exception: pass
            elif d == "game_joke":
                try:
                    c = ACTIVE_CLIENT
                    if c:
                        await c.edit_message(chat_id, event.message_id, random.choice([
                            "واحد سال صاحبه: شنو رايك بالذكاء الاصطناعي؟ قال: زين بس يخاف من الكهرباء.",
                            "اثنين اذكياء دخلوا باب، الاول دخل... والثاني بعد الاول.",
                        ]))
                except Exception: pass
            elif d == "game_quiz":
                q, a = random.choice([("عاصمة العراق؟", "بغداد"), ("كم لون بقوس قزح؟", "7"), ("اطول نهر بالعالم؟", "النيل")])
                try:
                    c = ACTIVE_CLIENT
                    if c: await c.edit_message(chat_id, event.message_id, f"{q}\n(الاجابة: {a})")
                except Exception: pass
            elif d == "game_love":
                try:
                    c = ACTIVE_CLIENT
                    if c: await c.edit_message(chat_id, event.message_id, "اكتب: حب اسم_الشخص")
                except Exception: pass
        except Exception as e:
            print(f"cb err: {e}")
        finally:
            ACTIVE_HANDLERS -= 1

    return cl


app = Flask(__name__)

@app.route("/")
@app.route("/health")
def health():
    return "OK", 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

async def main():
    global ACTIVE_CLIENT
    print("بدء تشغيل البوت عبر SOCKS5 المحلي ...")
    while True:
        cl = build_client()
        try:
            print(f"محاولة اتصال عبر SOCKS5 {SOCKS_HOST}:{SOCKS_PORT} ...")
            await asyncio.wait_for(cl.start(bot_token=BOT_TOKEN), timeout=25)
            me = await cl.get_me()
            print(f"البوت شغال عبر SOCKS5 المحلي -> @{me.username}")
            ACTIVE_CLIENT = cl
            await cl.run_until_disconnected()
            print("انقطع الاتصال، إعادة محاولة بعد 5 ثواني...")
        except asyncio.TimeoutError:
            print("مهلة اتصال، إعادة محاولة بعد 5 ثواني...")
        except Exception as e:
            err = str(e)
            print(f"فشل الاتصال: {e}")
            if "FloodWaitError" in err or "A wait of" in err:
                m = re.search(r"wait of (\d+) seconds", err)
                wait_s = int(m.group(1)) if m else 60
                print(f"انتظار {wait_s} ثانية...")
                await asyncio.sleep(wait_s + 10)
            elif "wrong session ID" in err or "SecurityError" in err:
                await asyncio.sleep(10)
        finally:
            if ACTIVE_CLIENT is cl:
                ACTIVE_CLIENT = None
            try:
                await cl.disconnect()
            except Exception:
                pass
        await asyncio.sleep(5)

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    asyncio.run(main())
