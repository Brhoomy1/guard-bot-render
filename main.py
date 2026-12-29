import os, re, json, time, random, asyncio
from datetime import timedelta
from threading import Thread
from flask import Flask
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.custom import Button
from telethon.tl.functions.channels import EditBannedRequest, GetParticipantsRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import ChatBannedRights, ChannelParticipantAdmin, ChannelParticipantCreator, ChannelParticipantsAdmins, ChatParticipantCreator

API_ID = int(os.environ.get("API_ID", "2040"))
API_HASH = os.environ.get("API_HASH", "b18441a1ff607e10a989891a5462e627")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
SESSION_STRING = os.environ.get("SESSION", "")

DATA_FILE = "bot_data.json"
RANKS = ["عضو", "مميز", "ادمن", "مدير", "منشئ", "منشئ ثانوي", "منشئ اساسي", "مالك", "مالك اساسي", "مطور", "مطور اساسي"]
DEV_RANK = "مطور اساسي"
POINTS_PER_MSG = 20

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            return json.load(open(DATA_FILE, "r", encoding="utf-8"))
        except:
            pass
    return {"groups": {}, "users": {}, "points": {}, "msgs": {}, "questions": {}, "banned": {}, "warns": {}, "locks": {}}

def save_data(d):
    json.dump(d, open(DATA_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

DATA = load_data()

def norm(t):
    if not t: return ""
    t = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", t)
    return t.replace("أ","ا").replace("إ","ا").replace("آ","ا").replace("ٱ","ا").strip()

def get_rank(chat_id, user_id):
    if str(user_id) in DATA.get("users", {}).get(str(chat_id), {}):
        return DATA["users"][str(chat_id)][str(user_id)]
    return "عضو"

def set_rank(chat_id, user_id, rank):
    DATA.setdefault("users", {}).setdefault(str(chat_id), {})[str(user_id)] = rank
    save_data(DATA)

def has_rank(chat_id, user_id, min_rank):
    r = get_rank(chat_id, user_id)
    try:
        return RANKS.index(r) >= RANKS.index(min_rank)
    except:
        return False

def is_dev(user_id):
    return str(user_id) in DATA.get("devs", []) or str(user_id) in DATA.get("basic_devs", [])

def is_owner(chat_id, user_id):
    return has_rank(chat_id, user_id, "مالك")

def is_admin(chat_id, user_id):
    return has_rank(chat_id, user_id, "ادمن")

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

app = Flask(__name__)
@app.route("/")
@app.route("/health")
def health(): return "OK", 200
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)

@client.on(events.NewMessage)
async def handler(event):
    if not event.is_group: return
    text = norm(event.raw_text or "")
    chat_id = event.chat_id
    user_id = event.sender_id
    if not text: return

    # تسجيل الرسائل
    add_msgs(chat_id, user_id, 1)

    # لعبة السؤال: إذا كان هناك سؤال معلق
    qdata = DATA.get("questions", {}).get(str(chat_id))
    if qdata and not qdata.get("answered"):
        if text == norm(qdata["correct"]):
            await event.reply("✅ صح! عاشت ايدك")
            add_points(chat_id, user_id, 1)
            qdata["answered"] = True
            save_data(DATA)
            return
        elif text in [norm(a) for a in qdata.get("wrong", [])]:
            await event.reply(f"❌ غلط! الجواب الصحيح: {qdata['correct']}")
            qdata["answered"] = True
            save_data(DATA)
            return

    # أوامر المطور الأساسي
    if text.startswith("رفع رتبه") or text.startswith("رفع رتبة"):
        if not is_dev(user_id):
            await event.reply("❌ هذا الأمر للمطور الأساسي فقط.")
            return
        parts = event.raw_text.split()
        if len(parts) < 3:
            await event.reply("الاستخدام: رفع رتبة @username الرتبة")
            return
        try:
            target = await client.get_entity(parts[1])
            rank = parts[2]
            if rank not in RANKS:
                await event.reply(f"الرتب المتاحة: {', '.join(RANKS)}")
                return
            set_rank(chat_id, target.id, rank)
            await event.reply(f"✅ تم رفع {target.first_name} إلى رتبة {rank}")
        except:
            await event.reply("❌ ما كدرت ألكى العضو.")
        return

    # أوامر الرتب
    if text.startswith("تنزيل رتبه") or text.startswith("تنزيل رتبة"):
        if not is_dev(user_id):
            await event.reply("❌ للمطور الأساسي فقط.")
            return
        parts = event.raw_text.split()
        if len(parts) < 3:
            await event.reply("الاستخدام: تنزيل رتبة @username الرتبة")
            return
        try:
            target = await client.get_entity(parts[1])
            rank = parts[2]
            if rank not in RANKS:
                await event.reply("رتبة غير صحيحة.")
                return
            set_rank(chat_id, target.id, rank)
            await event.reply(f"✅ تم تنزيل {target.first_name} إلى {rank}")
        except:
            await event.reply("❌ ما لكيت العضو.")
        return

    if text == "رتبتي":
        await event.reply(f"رتبتك: {get_rank(chat_id, user_id)}")
        return

    if text == "نقاطي":
        await event.reply(f"نقاطك: {get_points(chat_id, user_id)}")
        return

    if text.startswith("بيع نقاط") or text == "بيع النقاط":
        p = get_points(chat_id, user_id)
        if p <= 0:
            await event.reply("ما عندك نقاط تبيعها.")
            return
        add_msgs(chat_id, user_id, p * POINTS_PER_MSG)
        DATA["points"][str(chat_id)][str(user_id)] = 0
        save_data(DATA)
        await event.reply(f"✅ بعت {p} نقطة مقابل {p*POINTS_PER_MSG} رسالة تفاعل.")
        return

    if text.startswith("اضف رسائل"):
        if not has_rank(chat_id, user_id, "مدير"):
            await event.reply("❌ هذا الأمر للمدير أو أعلى.")
            return
        parts = event.raw_text.split()
        if len(parts) < 2 or not parts[1].isdigit():
            await event.reply("الاستخدام: اضف رسائل 50")
            return
        n = int(parts[1])
        add_msgs(chat_id, user_id, n)
        await event.reply(f"✅ تمت إضافة {n} رسالة إلى تفاعلك.")
        return

    if text.startswith("اضف نقاط"):
        if not has_rank(chat_id, user_id, "مدير"):
            await event.reply("❌ للمدير أو أعلى.")
            return
        parts = event.raw_text.split()
        if len(parts) < 2 or not parts[1].isdigit():
            await event.reply("الاستخدام: اضف نقاط 10")
            return
        add_points(chat_id, user_id, int(parts[1]))
        await event.reply(f"✅ تمت إضافة {parts[1]} نقطة.")
        return

    # الألعاب
    if text in ("العاب", "الالعاب"):
        await event.reply(
            "🎮 الألعاب:\n"
            "1. حجرة ورقة مقص: اكتب حجر / ورقة / مقص\n"
            "2. نرد: اكتب نرد\n"
            "3. سؤال: اكتب سؤال (يطرح البوت سؤال، وأول واحد يجاوب صح يأخذ نقطة)\n"
            "4. نقاطي / بيع نقاط",
            buttons=[
                [Button.inline("حجرة", b"game_rps"), Button.inline("نرد", b"game_dice")],
                [Button.inline("سؤال", b"game_question")],
            ]
        )
        return

    if text in ("حجر", "ورقة", "مقص"):
        bot_choice = random.choice(["حجر", "ورقة", "مقص"])
        if text == bot_choice:
            await event.reply(f"تعادل! أنا اخترت {bot_choice}")
        elif (text=="حجر" and bot_choice=="مقص") or (text=="ورقة" and bot_choice=="حجر") or (text=="مقص" and bot_choice=="ورقة"):
            await event.reply(f"فزت! أنا اخترت {bot_choice}")
            add_points(chat_id, user_id, 1)
        else:
            await event.reply(f"خسرت! أنا اخترت {bot_choice}")
        return

    if text == "نرد":
        await event.reply(f"🎲 النرد: {random.randint(1,6)}")
        return

    if text == "سؤال":
        # يطرح البوت سؤال ويحدد الإجابة الصحيحة
        qs = [
            ("عاصمة العراق؟", "بغداد", ["اربيل", "بصرة", "موصل"]),
            ("كم يوم بالسنة؟", "365", ["360", "366"]),
            ("أطول نهر بالعالم؟", "النيل", ["الفرات", "دجلة"]),
        ]
        q, correct, wrong = random.choice(qs)
        DATA.setdefault("questions", {})[str(chat_id)] = {"correct": correct, "wrong": wrong, "answered": False, "q": q}
        save_data(DATA)
        await event.reply(f"❓ {q}\nأول واحد يجاوب صح يأخذ نقطة!")
        return

    # التسلية
    if text in ("كت", "صراحة", "صراحه"):
        questions = {
            "كت": ["شنو أكثر شي تحبه؟", "شنو حلمك؟"],
            "صراحة": ["كم مرة سرقت من أهلك؟", "شنو أكبر كذبة كذبتها؟"],
            "صراحه": ["كم مرة سرقت من أهلك؟", "شنو أكبر كذبة كذبتها؟"]
        }
        await event.reply(f"{text}: {random.choice(questions.get(text, ['...']))}")
        return

    if text in ("حزورة", "حزوره"):
        await event.reply("🔮 حزورة: شي له أسنان وما يعض؟\nالجواب: مشط")
        return

    # أوامر الإدارة
    if text.startswith("حظر"):
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للأدمن أو أعلى.")
            return
        reply = await event.get_reply_message()
        if not reply:
            await event.reply("رد على رسالة العضو.")
            return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=None, view_messages=True)))
        await event.reply("🚫 تم الحظر.")
        return

    if text.startswith("طرد"):
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للأدمن أو أعلى.")
            return
        reply = await event.get_reply_message()
        if not reply:
            await event.reply("رد على رسالة العضو.")
            return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=timedelta(seconds=60), view_messages=True)))
        await event.reply("👢 تم الطرد.")
        return

    if text.startswith("كتم"):
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للأدمن أو أعلى.")
            return
        reply = await event.get_reply_message()
        if not reply:
            await event.reply("رد على رسالة العضو.")
            return
        await client(EditBannedRequest(chat_id, reply.sender_id, ChatBannedRights(until_date=timedelta(days=1), send_messages=True, send_media=True)))
        await event.reply("🔇 تم الكتم.")
        return

    if text == "قفل":
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للأدمن أو أعلى.")
            return
        set_lock(chat_id, "all", True)
        await event.reply("✅ تم قفل المجموعة.")
        return

    if text == "فتح":
        if not is_admin(chat_id, user_id):
            await event.reply("❌ للأدمن أو أعلى.")
            return
        set_lock(chat_id, "all", False)
        await event.reply("✅ تم فتح المجموعة.")
        return

    if text.startswith("قفل "):
        kind = text.split()[1]
        if not is_admin(chat_id, user_id): return
        set_lock(chat_id, kind, True)
        await event.reply(f"✅ تم قفل {kind}.")
        return

    if text.startswith("فتح "):
        kind = text.split()[1]
        if not is_admin(chat_id, user_id): return
        set_lock(chat_id, kind, False)
        await event.reply(f"✅ تم فتح {kind}.")
        return

    # الأوامر الأساسية
    if text in ("الاوامر", "اوامر"):
        await event.reply(
            "🤖 **أوامر البوت**\n\n"
            "👑 الرتب: رتبتي | نقاطي | بيع نقاط\n"
            "🎮 الألعاب: العاب | حجر | ورقة | مقص | نرد | سؤال\n"
            "📚 التسلية: كت | صراحة | حزورة\n"
            "🛡️ الإدارة: حظر | طرد | كتم | قفل | فتح | قفل [نوع] | فتح [نوع]\n"
            "💬 التفاعل: اضف رسائل [عدد] | اضف نقاط [عدد]\n"
            "⚙️ المطور: رفع رتبة @user [رتبة] | تنزيل رتبة @user [رتبة]\n"
        )
        return

@client.on(events.CallbackQuery)
async def callback(event):
    data = event.data.decode()
    chat_id = event.chat_id
    user_id = event.sender_id
    if data == "game_rps":
        await event.edit("✊✋✌️ اختر: حجر / ورقة / مقص")
    elif data == "game_dice":
        await event.edit(f"🎲 النرد: {random.randint(1,6)}")
    elif data == "game_question":
        qs = [("عاصمة العراق؟","بغداد",["اربيل","بصرة"]),("كم يوم بالسنة؟","365",["360"])]
        q,c,w = random.choice(qs)
        DATA.setdefault("questions",{})[str(chat_id)]={"correct":c,"wrong":w,"answered":False,"q":q}
        save_data(DATA)
        await event.edit(f"❓ {q}")

async def main():
    await client.start(bot_token=BOT_TOKEN)
    print("Bot running ->", (await client.get_me()).username)
    await client.run_until_disconnected()

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    asyncio.run(main())
