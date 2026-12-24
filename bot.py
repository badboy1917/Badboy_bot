import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx
from telegram import Update
from telegram.ext import Application, MessageHandler, filters

API_URL = "https://sacredgpt.pro/v1"
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
API_KEY = os.environ.get("API_KEY", "")
MODEL = os.environ.get("MODEL", "gpt-4o-mini")


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")


def start_health_server():
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


async def reply(update: Update, context):
    user_text = update.message.text
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                f"{API_URL}/chat/completions",
                headers=headers,
                json={
                    "model": MODEL,
                    "messages": [{"role": "user", "content": user_text}],
                },
            )
            data = r.json()
        if "choices" in data:
            answer = data["choices"][0]["message"]["content"]
        else:
            answer = f"Ответ API: {data}"
        await update.message.reply_text(answer)
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


def main():
    asyncio.set_event_loop(asyncio.new_event_loop())
    threading.Thread(target=start_health_server, daemon=True).start()
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
