import logging
import os
from datetime import datetime, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ContextTypes
)

from market_data import MarketDataError, get_candles
from signal_engine import analyze

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("trading-bot")

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Missing TELEGRAM_BOT_TOKEN")

PAIRS = [
    "EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF",
    "AUD/USD", "USD/CAD", "NZD/USD", "EUR/JPY", "GBP/JPY",
]
TIMEFRAMES = ["1min", "5min", "15min", "30min", "1h", "4h"]
DURATIONS = ["1m", "3m", "5m", "10m", "15m", "30m"]

# Per-user temporary selection.
sessions = {}


def menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💱 اختيار الزوج", callback_data="menu:pairs")],
        [InlineKeyboardButton("🕯 اختيار الفريم", callback_data="menu:tf")],
        [InlineKeyboardButton("⏱ اختيار مدة الصفقة", callback_data="menu:duration")],
        [InlineKeyboardButton("🔍 تحليل السوق", callback_data="analyze")],
        [InlineKeyboardButton("⚙️ الإعدادات الحالية", callback_data="settings")],
    ])


def back_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ رجوع", callback_data="menu:main")]])


def pair_keyboard():
    rows = []
    for i in range(0, len(PAIRS), 2):
        rows.append([
            InlineKeyboardButton(PAIRS[i], callback_data=f"pair:{PAIRS[i]}"),
            InlineKeyboardButton(PAIRS[i+1], callback_data=f"pair:{PAIRS[i+1]}") if i+1 < len(PAIRS) else InlineKeyboardButton(" ", callback_data="noop")
        ])
    rows.append([InlineKeyboardButton("⬅️ رجوع", callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)


def tf_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(x, callback_data=f"tf:{x}") for x in ["1min", "5min", "15min"]],
        [InlineKeyboardButton(x, callback_data=f"tf:{x}") for x in ["30min", "1h", "4h"]],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="menu:main")],
    ])


def duration_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(x, callback_data=f"duration:{x}") for x in ["1m", "3m", "5m"]],
        [InlineKeyboardButton(x, callback_data=f"duration:{x}") for x in ["10m", "15m", "30m"]],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="menu:main")],
    ])


def get_session(user_id):
    return sessions.setdefault(user_id, {
        "pair": "EUR/USD",
        "timeframe": "5min",
        "duration": "5m",
    })


def settings_text(s):
    return (
        "⚙️ *الإعدادات الحالية*\n\n"
        f"💱 الزوج: `{s['pair']}`\n"
        f"🕯 الفريم: `{s['timeframe']}`\n"
        f"⏱ المدة: `{s['duration']}`"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s = get_session(update.effective_user.id)
    await update.message.reply_text(
        "🤖 *AI Trading Signal Bot*\n\n"
        "اختر الزوج والفريم ومدة الصفقة، ثم اضغط تحليل السوق.\n\n"
        "⚠️ الإشارات احتمالية وليست ضماناً للربح.",
        parse_mode="Markdown",
        reply_markup=menu_keyboard(),
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "الأوامر:\n"
        "/start - تشغيل البوت\n"
        "/help - المساعدة\n"
        "/settings - الإعدادات الحالية\n\n"
        "بعد اختيار الإعدادات اضغط 🔍 تحليل السوق."
    )


async def settings_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s = get_session(update.effective_user.id)
    await update.message.reply_text(settings_text(s), parse_mode="Markdown", reply_markup=menu_keyboard())


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    s = get_session(uid)
    data = query.data

    if data == "noop":
        return

    if data == "menu:main":
        await query.edit_message_text(
            "🤖 *القائمة الرئيسية*\n\n" + settings_text(s),
            parse_mode="Markdown",
            reply_markup=menu_keyboard(),
        )
        return

    if data == "menu:pairs":
        await query.edit_message_text("💱 اختر زوج العملات:", reply_markup=pair_keyboard())
        return

    if data == "menu:tf":
        await query.edit_message_text("🕯 اختر فريم الشمعة:", reply_markup=tf_keyboard())
        return

    if data == "menu:duration":
        await query.edit_message_text("⏱ اختر مدة الصفقة:", reply_markup=duration_keyboard())
        return

    if data.startswith("pair:"):
        s["pair"] = data.split(":", 1)[1]
        await query.edit_message_text(settings_text(s), parse_mode="Markdown", reply_markup=menu_keyboard())
        return

    if data.startswith("tf:"):
        s["timeframe"] = data.split(":", 1)[1]
        await query.edit_message_text(settings_text(s), parse_mode="Markdown", reply_markup=menu_keyboard())
        return

    if data.startswith("duration:"):
        s["duration"] = data.split(":", 1)[1]
        await query.edit_message_text(settings_text(s), parse_mode="Markdown", reply_markup=menu_keyboard())
        return

    if data == "settings":
        await query.edit_message_text(settings_text(s), parse_mode="Markdown", reply_markup=menu_keyboard())
        return

    if data == "analyze":
        await query.edit_message_text(
            "⏳ *جاري تحليل السوق...*\n\n"
            f"💱 {s['pair']}\n🕯 {s['timeframe']}\n⏱ {s['duration']}",
            parse_mode="Markdown",
        )
        try:
            candles = await get_candles(s["pair"], s["timeframe"], outputsize=120)
            result = analyze(candles)
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

            emoji = {"BUY": "🟢", "SELL": "🔴", "WAIT": "🟡"}[result.signal]
            text = (
                f"{emoji} *{result.signal}*\n\n"
                f"💱 الزوج: `{s['pair']}`\n"
                f"🕯 الفريم: `{s['timeframe']}`\n"
                f"⏱ مدة الصفقة: `{s['duration']}`\n"
                f"📊 Score: *{result.score}/100*\n"
                f"💰 السعر: `{result.price}`\n\n"
                f"*الأسباب:*\n{chr(10).join('• ' + x for x in result.reasons)}\n\n"
                f"🕐 {now}\n\n"
                "⚠️ هذه إشارة تحليلية وليست ضماناً للربح. استخدم إدارة رأس المال."
            )
            await query.edit_message_text(text, parse_mode="Markdown", reply_markup=menu_keyboard())
        except MarketDataError as e:
            await query.edit_message_text(
                f"❌ تعذر جلب بيانات السوق:\n`{str(e)[:900]}`",
                parse_mode="Markdown",
                reply_markup=menu_keyboard(),
            )
        except Exception:
            logger.exception("Analysis failed")
            await query.edit_message_text(
                "❌ حدث خطأ غير متوقع أثناء التحليل. تحقق من مفاتيح API والسجل.",
                reply_markup=menu_keyboard(),
            )


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("settings", settings_cmd))
    app.add_handler(CallbackQueryHandler(callback))
    logger.info("Bot started")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
