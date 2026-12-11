import asyncio, logging, os, threading
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, WebAppInfo, Update
from telegram.ext import Application, CommandHandler, ContextTypes
from app import app as web_app

logging.basicConfig(level=logging.INFO)
log=logging.getLogger("blockpulse")
BOT_TOKEN=os.getenv("BOT_TOKEN","").strip()
WEBAPP_URL=os.getenv("WEBAPP_URL","").strip().rstrip("/")
PORT=int(os.getenv("PORT","5000"))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not WEBAPP_URL.startswith("https://"):
        await update.message.reply_text("Сайт ещё настраивается: администратору нужно указать WEBAPP_URL с HTTPS в переменных окружения.")
        return
    keyboard=[[InlineKeyboardButton("Открыть мониторинг",web_app=WebAppInfo(url=WEBAPP_URL))]]
    await update.message.reply_text("Добро пожаловать в BlockPulse! Открой мониторинг Minecraft-серверов:",reply_markup=InlineKeyboardMarkup(keyboard))

async def post_init(application: Application):
    if WEBAPP_URL.startswith("https://"):
        await application.bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Мониторинг",web_app=WebAppInfo(url=WEBAPP_URL)))
        log.info("Telegram Mini App menu button configured.")
    else:
        log.warning("WEBAPP_URL is not a public HTTPS URL; Mini App button skipped.")

def run_web():
    web_app.run(host="0.0.0.0",port=PORT,debug=False,use_reloader=False,threaded=True)

async def main():
    if not BOT_TOKEN: raise RuntimeError("Укажи BOT_TOKEN в переменных окружения хостинга.")
    threading.Thread(target=run_web,daemon=True).start()
    application=Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    application.add_handler(CommandHandler("start",start))
    await application.initialize(); await application.start(); await application.updater.start_polling()
    log.info("BlockPulse bot started.")
    try: await asyncio.Event().wait()
    finally:
        await application.updater.stop(); await application.stop(); await application.shutdown()

if __name__=="__main__": asyncio.run(main())
