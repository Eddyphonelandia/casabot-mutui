import os
import asyncio
from flask import Flask, request, abort

from telegram import Update

from main import crea_database, crea_telegram_app


flask_app = Flask(__name__)

crea_database()

bot_application = crea_telegram_app(avvia_scheduler_attivo=False)

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

loop.run_until_complete(bot_application.initialize())


@flask_app.route("/", methods=["GET"])
def home():
    return "CasaBot webhook attivo", 200


@flask_app.route("/webhook/<secret>", methods=["POST"])
def telegram_webhook(secret):
    expected_secret = os.getenv("WEBHOOK_SECRET")

    if expected_secret is None:
        abort(500)

    if secret != expected_secret:
        abort(403)

    update_data = request.get_json(force=True)

    update = Update.de_json(
        update_data,
        bot_application.bot
    )

    loop.run_until_complete(
        bot_application.process_update(update)
    )

    return "ok", 200


application = flask_app