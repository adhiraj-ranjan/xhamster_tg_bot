import json
import re
import logging
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackQueryHandler,
)

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ── Load config ───────────────────────────────────────────────────────────────
with open("config.json", "r") as f:
    CONFIG = json.load(f)

BOT_TOKEN          = CONFIG["BOT_TOKEN"]
REQUIRED_CHANNEL   = CONFIG["REQUIRED_CHANNEL"]          # e.g. "@mychannel"
REQUIRED_CHANNEL_ID= CONFIG["REQUIRED_CHANNEL_ID"]       # numeric id, e.g. -1001234567890
MESSAGES           = CONFIG["MESSAGES"]

# ── Helpers ───────────────────────────────────────────────────────────────────
XHAMSTER_PATTERN = re.compile(
    r"https?://(www\.)?(xhamster\d*|xhaccess)\.[a-z]{2,10}(/[^\s]*)?",
    re.IGNORECASE,
)


def is_xhamster_url(text: str) -> bool:
    """Return True if *text* contains a valid xHamster video URL."""
    return bool(XHAMSTER_PATTERN.search(text))


async def is_user_member(bot, user_id: int) -> bool:
    """
    Check whether *user_id* is a member / subscriber of the required channel.
    Returns True for member, administrator, creator; False otherwise.
    """
    try:
        member = await bot.get_chat_member(chat_id=REQUIRED_CHANNEL_ID, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception as exc:
        logger.warning("Could not check membership for user %s: %s", user_id, exc)
        return False


def get_direct_link(url: str) -> str | None:
    """
    Use yt-dlp to extract the best direct video URL without downloading.
    Returns the URL string, or None on failure.
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,          # never download, just extract info
        "format": "best[ext=mp4]/best", # prefer mp4
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return info.get("url") or info.get("webpage_url")
    except yt_dlp.utils.DownloadError as exc:
        logger.error("yt-dlp DownloadError for %s: %s", url, exc)
    except Exception as exc:
        logger.error("Unexpected error extracting %s: %s", url, exc)
    return None


# ── Handlers ──────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a welcome message when the user types /start."""
    await update.message.reply_text(MESSAGES["welcome"])


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Core handler.
    1. Validate the URL.
    2. Check channel membership.
    3. Extract & return the direct link.
    """
    message = update.message
    text    = message.text.strip() if message.text else ""
    user    = message.from_user

    # ── 1. Validate URL ──────────────────────────────────────────────────────
    if not is_xhamster_url(text):
        await message.reply_text(MESSAGES["invalid_url"])
        return

    # ── 2. Membership gate ──────────────────────────────────────────────────
    if not await is_user_member(context.bot, user.id):
        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("✅ Join Channel", url=MESSAGES["channel_link"])]]
        )
        await message.reply_text(
            MESSAGES["not_joined"].format(channel_link=MESSAGES["channel_link"]),
            reply_markup=keyboard,
        )
        return

    # ── 3. Fetch direct link ─────────────────────────────────────────────────
    processing_msg = await message.reply_text(MESSAGES["processing"])

    video_url = get_direct_link(text)

    await processing_msg.delete()

    if video_url:
        await message.reply_text(
            MESSAGES["success"].format(video_url=video_url),
            disable_web_page_preview=True,
        )
    else:
        await message.reply_text(MESSAGES["error"])


async def handle_join_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles the inline 'Join Channel' button press.
    Simply acknowledges the tap — the actual membership re-check happens when
    the user sends the link again.
    """
    query = update.callback_query
    await query.answer("Join the channel, then send your link again!")


# ── Entry point ───────────────────────────────────────────────────────────────
def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_join_callback))

    logger.info("Bot is running …")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
