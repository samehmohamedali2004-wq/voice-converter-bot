
import os
import asyncio
import subprocess
import tempfile
import threading

from flask import Flask
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import static_ffmpeg

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

web = Flask(__name__)

@web.route("/")
def home():
    return "Voice Converter Bot is Running!"

def start_server():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بيك ❤️\n"
        "ابعت ملف الصوت وهحوّله لرسالة صوتية عادية."
    )

async def convert_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    if message.audio:
        tg_file = await message.audio.get_file()
    elif message.voice:
        tg_file = await message.voice.get_file()
    elif message.document:
        tg_file = await message.document.get_file()
    else:
        return

    await message.reply_text("جاري تحويل الصوت... 🎧")

    try:
        with tempfile.TemporaryDirectory() as folder:
            input_path = os.path.join(folder, "input_audio")
            output_path = os.path.join(folder, "voice.ogg")

            await tg_file.download_to_drive(custom_path=input_path)

            ffmpeg = static_ffmpeg.get_ffmpeg_exe()

            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-i", input_path,
                    "-vn",
                    "-c:a", "libopus",
                    "-b:a", "48k",
                    "-vbr", "on",
                    "-application", "voip",
                    output_path
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            with open(output_path, "rb") as voice:
                await message.reply_voice(voice=voice)

    except Exception as error:
        print("Conversion error:", error)
        await message.reply_text(
            "حصل خطأ في تحويل الملف. جرّب ملف صوت تاني."
        )

async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.AUDIO | filters.VOICE | filters.Document.ALL,
            convert_audio
        )
    )

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    await asyncio.Event().wait()

if __name__ == "__main__":
    threading.Thread(target=start_server, daemon=True).start()
    asyncio.run(main())
