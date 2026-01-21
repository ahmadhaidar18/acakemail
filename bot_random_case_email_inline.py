import logging
import random
import re
import io
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    filters, CallbackQueryHandler, ConversationHandler,
    ContextTypes
)

# === Ganti token dengan token bot kamu ===
TOKEN = "8455602381:AAFNA9FcdzwLGHQA2_LuWhE0IlcHtyUDd"

# === Logging ===
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

ASK_MODE, ASK_COUNT, ASK_EMAIL = range(3)

# === Fungsi Acak Huruf Besar-Kecil ===
def random_case(text: str) -> str:
    """Mengubah huruf menjadi random besar/kecil"""
    return "".join(random.choice([c.lower(), c.upper()]) for c in text)

def generate_emails(email: str, count: int, mode: str):
    """Generate daftar email acak tanpa duplikat"""
    local, domain = email.split("@", 1)
    hasil = set()

    # Batasi maksimal percobaan agar tidak loop terus
    max_tries = count * 5
    tries = 0

    while len(hasil) < count and tries < max_tries:
        if mode == "local":
            hasil.add(random_case(local) + "@" + domain)
        else:
            hasil.add(random_case(local + "@" + domain))
        tries += 1

    return list(hasil)

# === Mulai dari awal ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
    [InlineKeyboardButton("🔤 Acak Local\n(Tanpa acak @gmail.com)", callback_data="local")],
    [InlineKeyboardButton("🌐 Acak Semua\n(Dengan @gmail.com)", callback_data="all")],
]
    text = "Pilih mode acakan email:"
    if update.message:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    return ASK_MODE

# === Pilih Mode ===
async def pilih_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["mode"] = query.data

    keyboard = [
        [InlineKeyboardButton("100", callback_data="100"),
         InlineKeyboardButton("200", callback_data="200")],
        [InlineKeyboardButton("500", callback_data="500"),
         InlineKeyboardButton("1000", callback_data="1000")]
    ]
    await query.edit_message_text("Pilih jumlah acakan:", reply_markup=InlineKeyboardMarkup(keyboard))
    return ASK_COUNT

# === Pilih Jumlah ===
async def pilih_jumlah(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["count"] = int(query.data)
    await query.edit_message_text("Sekarang kirim email yang mau diacak:")
    return ASK_EMAIL

# === Proses Email ===
async def proses_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    email = update.message.text.strip()

    # Validasi format email
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        await update.message.reply_text("❌ Email tidak valid. Mulai ulang...")
        return await restart_conversation(update, context)

    local_part = email.split("@")[0]
    count = context.user_data["count"]
    mode = context.user_data["mode"]

    # 🔒 Batasan untuk email pendek
    if len(local_part) < 5 and count > 50:
        count = 50
        await update.message.reply_text(
            "⚠ Email terlalu pendek. Hanya bisa acak ini saja"
        )

    hasil = generate_emails(email, count, mode)

    # ✅ Pastikan tidak ada duplikat
    hasil_unik = list(set(hasil))

    if count <= 200:
        await update.message.reply_text(
            f"✅ {len(hasil_unik)} hasil acakan unik untuk {email}:\n\n" + "\n".join(hasil_unik)
        )
    else:
        text_data = "\n".join(hasil_unik)
        buffer = io.BytesIO(text_data.encode("utf-8"))
        buffer.name = "hasil_acak_email.txt"
        await update.message.reply_document(
            document=InputFile(buffer),
            caption=f"✅ {len(hasil_unik)} hasil acakan unik untuk {email}"
        )

    return await restart_conversation(update, context)

# === Restart Otomatis ===
async def restart_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mulai ulang percakapan tanpa perlu /start lagi"""
    await update.message.reply_text("🔁 Mau acak lagi? Yuk pilih mode baru:")
    keyboard = [
    [InlineKeyboardButton("🔤 Acak Local\n(Tanpa acak @gmail.com)", callback_data="local")],
    [InlineKeyboardButton("🌐 Acak Semua\n(Dengan @gmail.com)", callback_data="all")]
]
    await update.message.reply_text("Pilih mode acakan email:", reply_markup=InlineKeyboardMarkup(keyboard))
    return ASK_MODE

# === Fallback ===
async def fallback_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ℹ Ketik /start untuk mulai proses acak email.")

# === MAIN ===
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_MODE: [CallbackQueryHandler(pilih_mode)],
            ASK_COUNT: [CallbackQueryHandler(pilih_jumlah)],
            ASK_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, proses_email)],
        },
        fallbacks=[MessageHandler(filters.ALL, fallback_message)],
        name="acak_email_conversation",
        persistent=False,
    )

    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback_message))

    logging.info("🤖 Bot berjalan... Tekan Ctrl+C untuk berhenti.")
    app.run_polling()

if __name__ == "__main__":
    main()


