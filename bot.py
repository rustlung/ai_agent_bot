from telegram import Update
from telegram.ext import (
    Updater,
    CommandHandler,
    MessageHandler,
    Filters,
    CallbackContext,
)

from agent import get_agent
from config import TELEGRAM_BOT_TOKEN
from logger import setup_logging

logger = setup_logging()


def start(update: Update, context: CallbackContext) -> None:
    update.message.reply_text(
        "Привет! Я AI-агент. Задай вопрос, и я выберу нужный инструмент."
    )


def handle_message(update: Update, context: CallbackContext) -> None:
    user_text = update.message.text.strip()
    try:
        response = get_agent().run(user_text)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Agent error")
        response = f"Ошибка агента: {exc}"
    update.message.reply_text(response)


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set.")

    updater = Updater(token=TELEGRAM_BOT_TOKEN, use_context=True)
    dispatcher = updater.dispatcher

    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))

    logger.info("Bot started")
    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    main()
