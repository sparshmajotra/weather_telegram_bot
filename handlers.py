import json
import requests
from telegram import Update
from telegram.ext import ContextTypes

SUBSCRIBERS_FILE = "subscribers.json"

# --- Utility functions to manage subscriber list ---
def load_subscribers():
    try:
        with open(SUBSCRIBERS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_subscribers(subscribers):
    with open(SUBSCRIBERS_FILE, "w") as f:
        json.dump(subscribers, f)

# --- /start command ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_message = f"""👋 Hello, {user.first_name or 'there'}!

Welcome to *Weather Bot* 🌦️

Stay updated with daily weather reports!

You can use the following commands:
👉 /subscribe – Get daily weather updates
👉 /unsubscribe – Stop receiving updates
👉 /weather – Get current weather now

Let me know how I can help! 😊
"""
    await update.message.reply_text(welcome_message, parse_mode="Markdown")

# --- /subscribe command ---
async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    subscribers = load_subscribers()

    if user_id not in subscribers:
        subscribers.append(user_id)
        save_subscribers(subscribers)
        await update.message.reply_text("✅ You've been subscribed to daily weather updates!")
    else:
        await update.message.reply_text("ℹ️ You are already subscribed.")

# --- /unsubscribe command ---
async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    subscribers = load_subscribers()

    if user_id in subscribers:
        subscribers.remove(user_id)
        save_subscribers(subscribers)
        await update.message.reply_text("❌ You've been unsubscribed from weather updates.")
    else:
        await update.message.reply_text("ℹ️ You were not subscribed.")

# --- Weather fetching logic ---
def get_weather(city: str, api_key: str) -> str:
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    try:
        response = requests.get(url)
        data = response.json()

        if response.status_code != 200 or "main" not in data:
            return "❌ Could not fetch weather."

        weather = data["weather"][0]["description"].capitalize()
        temp = data["main"]["temp"]
        feels_like = data["main"]["feels_like"]
        humidity = data["main"]["humidity"]

        return (
            f"🌤️ Weather in {city}:\n"
            f"🌡️ Temp: {temp}°C (feels like {feels_like}°C)\n"
            f"💧 Humidity: {humidity}%\n"
            f"🌈 Condition: {weather}"
        )
    except Exception as e:
        return f"⚠️ Error fetching weather: {e}"

# --- /weather command ---
async def weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        with open("config.json") as f:
            config = json.load(f)

        city = config.get("DEFAULT_CITY", "Delhi")
        api_key = config["OPENWEATHER_API_KEY"]

        weather_info = get_weather(city, api_key)
        await update.message.reply_text(weather_info)
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to load config: {e}")
