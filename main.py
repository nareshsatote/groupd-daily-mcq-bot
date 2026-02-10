import os
from datetime import date
from fastapi import FastAPI, Request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
APP_URL = os.environ.get("APP_URL", "")  # e.g. https://xxxx.onrender.com

app = FastAPI()
tg_app = Application.builder().token(BOT_TOKEN).build()

# Simple in-memory scores (resets when server restarts)
SCORES = {}  # user_id -> {"day": "YYYY-MM-DD", "score": int, "total": int}

# ✅ Group-D sample Daily MCQ set (Day 1 demo)
DAILY_SET = [
    {
        "q": "Q1. मानव शरीर में रक्त को शुद्ध करने वाला अंग कौन-सा है?\nWhich organ purifies blood?",
        "opts": ["Liver", "Kidney", "Heart", "Lung"],
        "ans": 1,
        "exp": "Kidney (गुर्दा) रक्त से अपशिष्ट पदार्थ निकालता है।"
    },
    {
        "q": "Q2. 2 + 3 × 4 = ?",
        "opts": ["20", "14", "12", "10"],
        "ans": 1,
        "exp": "BODMAS: 3×4=12, then 2+12=14."
    },
    {
        "q": "Q3. श्रृंखला पूरी करें: 2, 4, 8, 16, ?",
        "opts": ["18", "24", "32", "30"],
        "ans": 2,
        "exp": "हर बार ×2, इसलिए 16×2=32."
    },
]

def today_key():
    return str(date.today())

def init_user(uid: int):
    t = today_key()
    cur = SCORES.get(uid)
    if (cur is None) or (cur.get("day") != t):
        SCORES[uid] = {"day": t, "score": 0, "total": 0}

async def start_cmd(update: Update, context):
    await update.message.reply_text(
        "👋 Welcome to Group-D Daily MCQ Bot!\n\n"
        "✅ /daily – Today’s MCQs\n"
        "🏆 /score – Today’s score\n"
        "📝 /result – Answers + explanations"
    )

async def daily_cmd(update: Update, context):
    uid = update.effective_user.id
    init_user(uid)

    i = 0
    q = DAILY_SET[i]
    keyboard = [[InlineKeyboardButton(opt, callback_data=f"ans|{i}|{idx}")
                 for idx, opt in enumerate(q["opts"])]]
    await update.message.reply_text(
        "📘 Today’s MCQ (1/3)\n\n" + q["q"],
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def score_cmd(update: Update, context):
    uid = update.effective_user.id
    init_user(uid)
    s = SCORES[uid]
    await update.message.reply_text(f"🏆 Score Today ({s['day']}): {s['score']} / {s['total']}")

async def result_cmd(update: Update, context):
    text = "✅ Answers + Explanations (Today)\n\n"
    for i, q in enumerate(DAILY_SET, start=1):
        text += f"{i}) Correct: {q['opts'][q['ans']]}\n📝 {q['exp']}\n\n"
    await update.message.reply_text(text)

async def upgrade_cmd(update: Update, context):
    await update.message.reply_text(
        "💎 Premium Plan (₹49/month)\n"
        "✅ 20 MCQ daily\n✅ Weekly mock test\n✅ PDF notes\n\n"
        "Payment: UPI (manual approval)"
    )

async def help_cmd(update: Update, context):
    await update.message.reply_text(
        "ℹ️ Commands:\n"
        "/daily - Today’s MCQs\n"
        "/score - Your score today\n"
        "/result - Answers + explanations\n"
        "/upgrade - Premium info"
    )

async def on_answer(update: Update, context):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    init_user(uid)

    _, q_index, opt_index = query.data.split("|")
    q_index = int(q_index)
    opt_index = int(opt_index)

    q = DAILY_SET[q_index]
    SCORES[uid]["total"] += 1

    if opt_index == q["ans"]:
        SCORES[uid]["score"] += 1
        await query.edit_message_text("✅ Correct!\n\n📝 " + q["exp"])
    else:
        await query.edit_message_text(
            f"❌ Wrong!\nCorrect: {q['opts'][q['ans']]}\n\n📝 {q['exp']}"
        )

tg_app.add_handler(CommandHandler("start", start_cmd))
tg_app.add_handler(CommandHandler("daily", daily_cmd))
tg_app.add_handler(CommandHandler("score", score_cmd))
tg_app.add_handler(CommandHandler("result", result_cmd))
tg_app.add_handler(CommandHandler("upgrade", upgrade_cmd))
tg_app.add_handler(CommandHandler("help", help_cmd))
tg_app.add_handler(CallbackQueryHandler(on_answer))

@app.on_event("startup")
async def startup():
    if BOT_TOKEN and APP_URL:
        await tg_app.bot.set_webhook(f"{APP_URL}/webhook")
    await tg_app.initialize()
    await tg_app.start()

@app.on_event("shutdown")
async def shutdown():
    await tg_app.stop()
    await tg_app.shutdown()

@app.post("/webhook")
async def webhook(req: Request):
    data = await req.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.process_update(update)
    return {"ok": True}

@app.get("/")
async def root():
    return {"status": "running"}
