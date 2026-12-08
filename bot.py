import os
import requests
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

load_dotenv()
TOKEN = "".join(os.getenv("TELEGRAM_BOT_TOKEN", "").split())
API_BASE = os.getenv("AONE_API_URL", "https://aone-refrigeration.onrender.com").rstrip("/")
BOT_SECRET = os.getenv("BOT_API_SECRET", "")
ADMIN_IDS = {
    x.strip() for x in (
        os.getenv("TELEGRAM_ADMIN_CHAT_IDS", "") or os.getenv("TELEGRAM_ADMIN_CHAT_ID", "")
    ).split(",") if x.strip()
}
VALID_STATUSES = ("Received", "Assigned", "In Progress", "Completed", "Cancelled")

def api(method, path, **kwargs):
    if not BOT_SECRET:
        raise RuntimeError("BOT_API_SECRET GitHub Secret ਵਿੱਚ ਸੈੱਟ ਨਹੀਂ ਹੈ।")
    response = requests.request(
        method, API_BASE + path,
        headers={"X-AONE-BOT-SECRET": BOT_SECRET},
        timeout=20, **kwargs
    )
    data = response.json()
    if not response.ok:
        raise RuntimeError(data.get("error", "ਸਰਵਰ ਨਾਲ ਸੰਪਰਕ ਨਹੀਂ ਹੋਇਆ।"))
    return data

def is_admin(update: Update) -> bool:
    return bool(update.effective_chat and str(update.effective_chat.id) in ADMIN_IDS)

def customer_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛠️ ਨਵੀਂ Complaint", url="https://aone-refrigeration.onrender.com/")],
        [InlineKeyboardButton("🔎 Complaint Status", callback_data="track_help")],
        [InlineKeyboardButton("📞 Technician ਨਾਲ ਸੰਪਰਕ", callback_data="technician_contact")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਜੀ! AONE REFRIGERATION ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ।\n\n"
        "ਹੇਠਾਂ ਆਪਣੀ ਲੋੜ ਚੁਣੋ:",
        reply_markup=customer_menu()
    )

async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "technician_contact":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📲 Sukhchain Singh — WhatsApp", url="https://wa.me/919803234408")],
            [InlineKeyboardButton("📲 Hardev Singh — WhatsApp", url="https://wa.me/919592925766")],
        ])
        await query.message.reply_text(
            "AONE REFRIGERATION ਨਾਲ ਸੰਪਰਕ ਕਰੋ:\n\n"
            "Sukhchain Singh: 9803234408\n"
            "Hardev Singh: 9592925766\n\n"
            "WhatsApp ਉੱਤੇ ਗੱਲ ਕਰਨ ਲਈ ਹੇਠਾਂ ਆਪਣਾ ਸੰਪਰਕ ਚੁਣੋ।",
            reply_markup=keyboard
        )
    elif query.data == "track_help":
        await query.message.reply_text(
            "ਆਪਣੀ Complaint ਦਾ Status ਵੇਖਣ ਲਈ ਇਹ ਕਮਾਂਡ ਭੇਜੋ:\n"
            "/track AONE-XXXXXXXX"
        )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "ਗਾਹਕ ਕਮਾਂਡ:\n/track AONE-XXXXXXXX - Complaint ਸਟੇਟਸ\n\n"
        "ਸਿਰਫ਼ ਮਨਜ਼ੂਰਸ਼ੁਦਾ Admin IDs ਲਈ:\n"
        "/latest - ਨਵੀਆਂ 10 Complaints\n"
        "/status ID STATUS - ਸਟੇਟਸ ਬਦਲੋ\n"
        "/assign ID TECHNICIAN - Technician ਲਗਾਓ"
    )
    await update.message.reply_text(msg, reply_markup=customer_menu())

async def track(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("ਵਰਤੋਂ: /track AONE-XXXXXXXX")
        return
    try:
        d = api("GET", "/api/bot/track/" + context.args[0].upper())
        await update.message.reply_text(
            f"Complaint ID: {d['complaint_id']}\nਸਰਵਿਸ: {d['service']}\n"
            f"ਸਟੇਟਸ: {d['status']}\nTechnician: {d.get('technician') or 'ਹਾਲੇ ਨਹੀਂ ਲੱਗਿਆ'}"
        )
    except Exception as e:
        await update.message.reply_text(str(e))

async def latest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ ਪਾਰਟਨਰ Admin ਲਈ ਹੈ।")
        return
    try:
        rows = api("GET", "/api/bot/latest").get("bookings", [])
        if not rows:
            await update.message.reply_text("ਹਾਲੇ ਕੋਈ Booking ਨਹੀਂ।")
            return
        lines = [
            f"{r['complaint_id']} | {r['name']} | {r['phone']} | {r['service']} | {r['status']}"
            for r in rows
        ]
        await update.message.reply_text("\n".join(lines))
    except Exception as e:
        await update.message.reply_text(str(e))

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ ਪਾਰਟਨਰ Admin ਲਈ ਹੈ।")
        return
    if len(context.args) < 2:
        await update.message.reply_text("ਵਰਤੋਂ: /status AONE-XXXXXXXX In Progress")
        return
    cid, new_status = context.args[0].upper(), " ".join(context.args[1:])
    if new_status not in VALID_STATUSES:
        await update.message.reply_text("ਸਟੇਟਸ: " + ", ".join(VALID_STATUSES))
        return
    try:
        api("POST", "/api/bot/status", json={"complaint_id": cid, "status": new_status})
        await update.message.reply_text("Complaint ਦਾ ਸਟੇਟਸ ਅੱਪਡੇਟ ਹੋ ਗਿਆ।")
    except Exception as e:
        await update.message.reply_text(str(e))

async def assign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ ਪਾਰਟਨਰ Admin ਲਈ ਹੈ।")
        return
    if len(context.args) < 2:
        await update.message.reply_text("ਵਰਤੋਂ: /assign AONE-XXXXXXXX TechnicianName")
        return
    cid, tech = context.args[0].upper(), " ".join(context.args[1:])
    try:
        api("POST", "/api/bot/assign", json={"complaint_id": cid, "technician": tech})
        await update.message.reply_text("Technician assign ਹੋ ਗਿਆ।")
    except Exception as e:
        await update.message.reply_text(str(e))

def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN GitHub Secret ਵਿੱਚ ਸੈੱਟ ਕਰੋ।")
    if not BOT_SECRET:
        raise SystemExit("BOT_API_SECRET GitHub Secret ਵਿੱਚ ਸੈੱਟ ਕਰੋ।")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(menu_callback))
    app.add_handler(CommandHandler("track", track))
    app.add_handler(CommandHandler("latest", latest))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("assign", assign))
    app.run_polling()

if __name__ == "__main__":
    main()
