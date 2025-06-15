import json
import requests
from telegram import Update
from telegram.ext import ContextTypes

SUBSCRIBERS_FILE = "subscribers.json"

def load_subscribers():
    try:
        with open(SUBSCRIBERS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_subscribers(subscribers):
    with open(SUBSCRIBERS_FILE, "w") as f:
        json.dump(subscribers, f)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Hello! Welcome to Weather Bot.\nSend /subscribe to get daily updates.")

async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("✅ /subscribe called")  # <- debug print

    user_id = update.effective_user.id
    subscribers = load_subscribers()

    if user_id not in subscribers:
        subscribers.append(user_id)
        save_subscribers(subscribers)
        await update.message.reply_text("✅ You've been subscribed to weather updates!")
    else:
        await update.message.reply_text("📢 You are already subscribed.")

    

def get_weather(city: str, api_key: str) -> str:
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    response = requests.get(url)
    data = response.json()

    if response.status_code != 200 or "main" not in data:
        return "❌ Could not fetch weather."

    weather = data["weather"][0]["description"].capitalize()
    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]

    return f"🌤️ Weather in {city}:\n" \
           f"🌡️ Temp: {temp}°C (feels like {feels_like}°C)\n" \
           f"💧 Humidity: {humidity}%\n" \
           f"🌈 Condition: {weather}"
    
async def weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with open("config.json") as f:
        config = json.load(f)

    city = config.get("DEFAULT_CITY", "Delhi")
    api_key = config["OPENWEATHER_API_KEY"]

    weather_info = get_weather(city, api_key)
    await update.message.reply_text(weather_info)


