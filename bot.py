import os, sqlite3
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()
TOKEN = "".join(os.getenv("TELEGRAM_BOT_TOKEN", "").split())
ADMIN_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "")
DB = os.path.join(os.path.dirname(__file__), "aone.db")

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS bookings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, complaint_id TEXT UNIQUE,
          name TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL,
          service TEXT NOT NULL, details TEXT, payment TEXT,
          technician TEXT, status TEXT DEFAULT 'Received',
          created_at TEXT NOT NULL)""")

def is_admin(update):
    return ADMIN_ID and str(update.effective_chat.id) == str(ADMIN_ID)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! AONE Refrigeration Bot ਵਿੱਚ ਤੁਹਾਡਾ ਸਵਾਗਤ ਹੈ।\n"
        "/help - ਕਮਾਂਡਾਂ ਵੇਖੋ\n"
        "ਬੁਕਿੰਗ ਵੈੱਬਸਾਈਟ ਰਾਹੀਂ ਦਰਜ ਕਰੋ।"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start - ਸ਼ੁਰੂ ਕਰੋ\n"
        "/track AONE-XXXXXXXX - Complaint status\n"
        "Admin: /latest, /status ID STATUS, /assign ID TECHNICIAN"
    )

async def track(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("ਵਰਤੋਂ: /track AONE-XXXXXXXX")
        return
    cid = context.args[0].upper()
    with sqlite3.connect(DB) as c:
        c.row_factory = sqlite3.Row
        row = c.execute("SELECT complaint_id,service,status,technician FROM bookings WHERE complaint_id=?", (cid,)).fetchone()
    if not row:
        await update.message.reply_text("ਇਹ Complaint ID ਨਹੀਂ ਮਿਲੀ।")
        return
    await update.message.reply_text(
        f"ID: {row['complaint_id']}\nਸਰਵਿਸ: {row['service']}\n"
        f"ਸਟੇਟਸ: {row['status']}\nTechnician: {row['technician'] or 'Assign ਨਹੀਂ ਹੋਇਆ'}"
    )

async def latest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ Admin ਲਈ ਹੈ।")
        return
    with sqlite3.connect(DB) as c:
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT complaint_id,name,phone,service,status FROM bookings ORDER BY id DESC LIMIT 10").fetchall()
    if not rows:
        await update.message.reply_text("ਹਾਲੇ ਕੋਈ ਬੁਕਿੰਗ ਨਹੀਂ।")
        return
    lines = [f"{r['complaint_id']} | {r['name']} | {r['phone']} | {r['service']} | {r['status']}" for r in rows]
    await update.message.reply_text("\n".join(lines))

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ Admin ਲਈ ਹੈ।")
        return
    if len(context.args) < 2:
        await update.message.reply_text("ਵਰਤੋਂ: /status AONE-XXXXXXXX In Progress")
        return
    cid, new_status = context.args[0].upper(), " ".join(context.args[1:])
    with sqlite3.connect(DB) as c:
        cur = c.execute("UPDATE bookings SET status=? WHERE complaint_id=?", (new_status, cid))
    await update.message.reply_text("ਸਟੇਟਸ ਅੱਪਡੇਟ ਹੋ ਗਿਆ।" if cur.rowcount else "Complaint ID ਨਹੀਂ ਮਿਲੀ।")

async def assign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("ਇਹ ਕਮਾਂਡ ਸਿਰਫ਼ Admin ਲਈ ਹੈ।")
        return
    if len(context.args) < 2:
        await update.message.reply_text("ਵਰਤੋਂ: /assign AONE-XXXXXXXX TechnicianName")
        return
    cid, tech = context.args[0].upper(), " ".join(context.args[1:])
    with sqlite3.connect(DB) as c:
        cur = c.execute("UPDATE bookings SET technician=? WHERE complaint_id=?", (tech, cid))
    await update.message.reply_text("Technician assign ਹੋ ਗਿਆ।" if cur.rowcount else "Complaint ID ਨਹੀਂ ਮਿਲੀ।")

def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN .env ਵਿੱਚ ਭਰੋ।")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("track", track))
    app.add_handler(CommandHandler("latest", latest))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("assign", assign))
    app.run_polling()

if __name__ == "__main__":
    main()
