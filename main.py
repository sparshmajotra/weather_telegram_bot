print("💡 main.py started")

import os
import requests
import datetime
import sqlite3

from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, ContextTypes
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Load config
import json
with open("config.json") as f:
    config = json.load(f)

API_KEY = config["OPENWEATHER_API_KEY"]
DEFAULT_CITY = config.get("DEFAULT_CITY", "Delhi")
DB_PATH = "users.db"

# --- Database Functions ---
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            status TEXT CHECK(status IN ('subscribed', 'blocked')) NOT NULL
        )''')
        conn.commit()

def get_user_status(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT status FROM users WHERE id = ?", (user_id,))
        row = c.fetchone()
        return row[0] if row else None

def add_or_update_user(user_id, status):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO users (id, status) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status", (user_id, status))
        conn.commit()

def get_users_by_status(status):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE status = ?", (status,))
        return [row[0] for row in c.fetchall()]

def count_users_by_status():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT status, COUNT(*) FROM users GROUP BY status")
        return dict(c.fetchall())

# Weather fetching function
def get_weather(city: str) -> str:
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(url)
    data = response.json()

    if response.status_code != 200 or "main" not in data:
        return "❌ Could not fetch weather."

    weather = data["weather"][0]["description"].capitalize()
    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]

    return (f"🌤️ Weather in {city}:\n"
            f"🌡️ Temp: {temp}°C (feels like {feels_like}°C)\n"
            f"💧 Humidity: {humidity}%\n"
            f"🌈 Condition: {weather}")

# Handlers
async def weather_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    parts = user_text.split(maxsplit=1)
    city = parts[1] if len(parts) > 1 else DEFAULT_CITY

    weather_info = get_weather(city)
    await update.message.reply_text(weather_info)

async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    status = get_user_status(user_id)

    if status == "blocked":
        await update.message.reply_text("🚫 You are blocked and cannot subscribe.")
        return

    if status != "subscribed":
        add_or_update_user(user_id, "subscribed")
        await update.message.reply_text("✅ You have subscribed to daily weather updates.")
    else:
        await update.message.reply_text("ℹ️ You are already subscribed.")

async def admin_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    if user_id not in config["ADMINS"]:
        await update.message.reply_text("🚫 You are not allowed to use this command.")
        return

    counts = count_users_by_status()
    subscribed = counts.get("subscribed", 0)
    blocked = counts.get("blocked", 0)

    reply = f"👥 Subscribed Users: {subscribed}\n🚫 Blocked Users: {blocked}"
    await update.message.reply_text(reply)

async def block_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    if user_id not in config["ADMINS"]:
        await update.message.reply_text("🚫 You are not allowed to use this command.")
        return

    try:
        target_id = int(context.args[0])
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /block <user_id>")
        return

    add_or_update_user(target_id, "blocked")
    await update.message.reply_text(f"User {target_id} blocked.")

async def unblock_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    if user_id not in config["ADMINS"]:
        await update.message.reply_text("🚫 You are not allowed to use this command.")
        return

    try:
        target_id = int(context.args[0])
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /unblock <user_id>")
        return

    add_or_update_user(target_id, "subscribed")
    await update.message.reply_text(f"User {target_id} unblocked.")

# Async job to send daily weather to all subscribers
async def send_daily_weather(app):
    users = get_users_by_status("subscribed")
    for user_id in users:
        try:
            weather_info = get_weather(DEFAULT_CITY)
            await app.bot.send_message(chat_id=user_id, text=weather_info)
        except Exception as e:
            print(f"❌ Failed to send weather to {user_id}: {e}")

# Correct way to start scheduler on app startup
async def on_startup(app):
    init_db()
    scheduler = AsyncIOScheduler()
    scheduler.add_job(send_daily_weather, "cron", hour=8, minute=0, args=[app])
    scheduler.start()
    print("✅ Scheduler started.")

if __name__ == "__main__":
    print("✅ Bot is starting...")
    app = ApplicationBuilder().token(config["TELEGRAM_BOT_TOKEN"]).build()

    app.add_handler(CommandHandler("weather", weather_handler))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("admin_users", admin_users))
    app.add_handler(CommandHandler("block", block_user))
    app.add_handler(CommandHandler("unblock", unblock_user))

    app.post_init = on_startup

    app.run_polling()




    

