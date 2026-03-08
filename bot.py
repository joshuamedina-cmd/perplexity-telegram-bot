"""
Perplexity Sonar Telegram Bot
Built for KMJZ Holdings / VBX Labs
Connects Telegram to Perplexity's Sonar API for web-grounded AI responses.
"""

import os
import logging
import asyncio
from collections import defaultdict
from datetime import datetime, timedelta
from openai import OpenAI
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ─── CONFIG ────────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
PERPLEXITY_API_KEY = os.environ.get("PERPLEXITY_API_KEY", "")

# Model: "sonar" (fast/cheap), "sonar-pro" (better), "sonar-reasoning-pro" (best reasoning)
MODEL = os.environ.get("SONAR_MODEL", "sonar-pro")

# Max conversation history per user (number of message pairs to remember)
MAX_HISTORY = int(os.environ.get("MAX_HISTORY", "20"))

# System prompt — customize this to make the bot act how you want
SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    (
        "You are a helpful AI assistant powered by Perplexity Sonar. "
        "You have access to real-time web search and provide accurate, "
        "up-to-date answers with sources when relevant. Be concise but thorough. "
        "When citing sources, include the URL."
    ),
)

# Optional: restrict bot to specific Telegram user IDs (comma-separated)
# Leave empty to allow anyone
ALLOWED_USERS = os.environ.get("ALLOWED_USERS", "")

# ─── LOGGING ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── PERPLEXITY CLIENT ─────────────────────────────────────────────────────────
pplx_client = OpenAI(
    api_key=PERPLEXITY_API_KEY,
    base_url="https://api.perplexity.ai",
)

# ─── CONVERSATION MEMORY ──────────────────────────────────────────────────────
# Stores message history per user: { user_id: [{"role": ..., "content": ...}, ...] }
conversations = defaultdict(list)
# Track last activity for auto-cleanup
last_activity = defaultdict(datetime.now)


def get_allowed_users() -> set:
    """Parse allowed user IDs from env var."""
    if not ALLOWED_USERS:
        return set()
    return {int(uid.strip()) for uid in ALLOWED_USERS.split(",") if uid.strip()}


def is_authorized(user_id: int) -> bool:
    """Check if user is authorized to use the bot."""
    allowed = get_allowed_users()
    if not allowed:
        return True  # No restrictions
    return user_id in allowed


def trim_history(user_id: int):
    """Keep conversation history within limits."""
    history = conversations[user_id]
    # Each exchange is 2 messages (user + assistant), keep MAX_HISTORY exchanges
    max_messages = MAX_HISTORY * 2
    if len(history) > max_messages:
        conversations[user_id] = history[-max_messages:]


def cleanup_old_conversations():
    """Remove conversations older than 24 hours."""
    cutoff = datetime.now() - timedelta(hours=24)
    expired = [uid for uid, ts in last_activity.items() if ts < cutoff]
    for uid in expired:
        conversations.pop(uid, None)
        last_activity.pop(uid, None)


async def query_perplexity(user_id: int, message: str) -> str:
    """Send message to Perplexity Sonar API with conversation history."""
    # Update activity
    last_activity[user_id] = datetime.now()

    # Add user message to history
    conversations[user_id].append({"role": "user", "content": message})
    trim_history(user_id)

    # Build messages array with system prompt + history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(conversations[user_id])

    try:
        response = pplx_client.chat.completions.create(
            model=MODEL,
            messages=messages,
        )

        assistant_message = response.choices[0].message.content

        # Add assistant response to history
        conversations[user_id].append(
            {"role": "assistant", "content": assistant_message}
        )

        # Append citations if available
        citations = getattr(response, "citations", None)
        if citations:
            sources = "\n\n📎 Sources:\n"
            for i, url in enumerate(citations, 1):
                sources += f"{i}. {url}\n"
            assistant_message += sources

        return assistant_message

    except Exception as e:
        logger.error(f"Perplexity API error: {e}")
        # Remove the failed user message from history
        conversations[user_id].pop()
        return f"⚠️ Error talking to Perplexity: {str(e)}"


# ─── TELEGRAM HANDLERS ────────────────────────────────────────────────────────

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    if not is_authorized(update.effective_user.id):
        await update.message.reply_text("🔒 You're not authorized to use this bot.")
        return

    await update.message.reply_text(
        "🔍 *Perplexity Sonar Bot*\n\n"
        "Send me any message and I'll answer using Perplexity's AI with real-time web search.\n\n"
        "*Commands:*\n"
        "/start — Show this message\n"
        "/clear — Clear conversation history\n"
        "/model — Show current model\n"
        "/help — Usage tips\n\n"
        f"_Currently using: {MODEL}_",
        parse_mode="Markdown",
    )


async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /clear command — reset conversation history."""
    if not is_authorized(update.effective_user.id):
        return

    user_id = update.effective_user.id
    conversations[user_id] = []
    await update.message.reply_text("🗑 Conversation cleared. Fresh start.")


async def model_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /model command — show current model info."""
    if not is_authorized(update.effective_user.id):
        return

    model_info = {
        "sonar": "⚡ Sonar — Fast & lightweight",
        "sonar-pro": "🔍 Sonar Pro — Better answers, more thorough",
        "sonar-reasoning-pro": "🧠 Sonar Reasoning Pro — Deep multi-step reasoning",
    }

    info = model_info.get(MODEL, f"📡 {MODEL}")
    history_len = len(conversations[update.effective_user.id]) // 2

    await update.message.reply_text(
        f"*Current Model:* {info}\n"
        f"*Conversation Memory:* {history_len} exchanges stored\n"
        f"*Max History:* {MAX_HISTORY} exchanges",
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    if not is_authorized(update.effective_user.id):
        return

    await update.message.reply_text(
        "💡 *Tips:*\n\n"
        "• Just type naturally — ask anything\n"
        "• The bot remembers your conversation context\n"
        "• Use /clear to start a fresh topic\n"
        "• Answers include real-time web sources\n"
        "• Works with text only (no images/files)\n\n"
        "*Example questions:*\n"
        "— What's the latest on FDA botanical regulations?\n"
        "— Compare acetone vs ethanol extraction yields\n"
        "— What's the weather in Colorado Springs?\n"
        "— Summarize today's top news",
        parse_mode="Markdown",
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming text messages."""
    user = update.effective_user
    if not is_authorized(user.id):
        await update.message.reply_text("🔒 You're not authorized to use this bot.")
        return

    user_message = update.message.text
    if not user_message:
        return

    logger.info(f"Message from {user.username} ({user.id}): {user_message[:100]}...")

    # Send typing indicator
    await update.message.chat.send_action("typing")

    # Periodic cleanup
    cleanup_old_conversations()

    # Query Perplexity
    response = await query_perplexity(user.id, user_message)

    # Telegram has a 4096 char limit per message — split if needed
    if len(response) <= 4096:
        await update.message.reply_text(response)
    else:
        # Split into chunks
        chunks = [response[i : i + 4096] for i in range(0, len(response), 4096)]
        for chunk in chunks:
            await update.message.reply_text(chunk)
            await asyncio.sleep(0.3)  # Small delay between chunks


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Log errors."""
    logger.error(f"Exception while handling an update: {context.error}")


# ─── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    """Start the bot."""
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN not set. "
            "Get one from @BotFather on Telegram and set the env var."
        )
    if not PERPLEXITY_API_KEY:
        raise ValueError(
            "PERPLEXITY_API_KEY not set. "
            "Get one from https://www.perplexity.ai/settings/api"
        )

    logger.info(f"Starting bot with model: {MODEL}")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("clear", clear_command))
    app.add_handler(CommandHandler("model", model_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    # Start polling
    logger.info("Bot is running. Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
