import os
import json
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters
from openai import OpenAI
from serpapi import GoogleSearch
from gtts import gTTS

# 🔑 Keys (غادي تضيفهم ف Render من بعد)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

os.makedirs("users", exist_ok=True)

# 🧠 Memory
def load_user(user_id):
    path = f"users/{user_id}.json"
    if os.path.exists(path):
        return json.load(open(path))
    return {"chat": []}

def save_user(user_id, data):
    with open(f"users/{user_id}.json", "w") as f:
        json.dump(data, f)

# 🌐 Google Search
def google_search(query):
    search = GoogleSearch({
        "q": query,
        "api_key": SERPAPI_KEY,
        "num": 3
    })

    results = search.get_dict().get("organic_results", [])

    text = ""
    for r in results:
        text += f"{r.get('title')}\n{r.get('link')}\n\n"

    return text if text else "لا توجد نتائج"

# 🔊 Text to Speech
def text_to_speech(text):
    tts = gTTS(text=text, lang="ar")
    file = "reply.mp3"
    tts.save(file)
    return file

SYSTEM_PROMPT = "أنت مساعد ذكي اسمه devil تساعد في كل شيء."

# 💬 Messages
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.chat_id)
    text = update.message.text

    user = load_user(user_id)

    # 🌐 search
    if text.startswith("/search"):
        query = text.replace("/search", "")
        await update.message.reply_text(google_search(query))
        return

    # 🧠 memory
    user["chat"].append(text)
    user["chat"] = user["chat"][-15:]
    save_user(user_id, user)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": "user", "content": m} for m in user["chat"]]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )

    reply = response.choices[0].message.content

    audio = text_to_speech(reply)

    await update.message.reply_text(reply)
    await update.message.reply_voice(voice=open(audio, "rb"))

# 🚀 Run bot
app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("devil bot running...")
app.run_polling()

