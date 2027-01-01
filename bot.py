import asyncio
import html
import logging
import os
import re

from telegram import Update
from telegram.constants import ChatAction, MessageLimit, ParseMode
from telegram.error import BadRequest
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from main import repondre

LIMITE = MessageLimit.MAX_TEXT_LENGTH
PRIVE = filters.ChatType.PRIVATE & filters.UpdateType.MESSAGE


def filtre_question(user_id: int) -> filters.BaseFilter:
    """Accepte seulement les textes envoyés en privé par l'utilisateur autorisé."""
    return PRIVE & filters.User(user_id) & filters.TEXT & ~filters.COMMAND


def en_html(texte: str) -> str:
    """Convertit le Markdown simple du modèle en HTML accepté par Telegram."""
    texte = html.escape(texte, quote=False)
    texte = re.sub(r"^#{1,6} +(.+)$", lambda m: f"<b>{m[1].replace('**', '')}</b>", texte, flags=re.M)
    texte = re.sub(r"^( *)[-*] +", r"\1• ", texte, flags=re.M)
    texte = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texte)
    return re.sub(r"`([^`\n]+)`", r"<code>\1</code>", texte)


def decouper(texte: str) -> list[str]:
    """Découpe un texte trop long pour Telegram, si possible en fin de ligne."""
    morceaux = []
    while len(texte) > LIMITE:
        coupe = texte.rfind("\n", 1, LIMITE + 1)
        if coupe == -1:
            coupe = LIMITE
        morceaux.append(texte[:coupe])
        texte = texte[coupe:].lstrip("\n")
    return morceaux + [texte] if texte else morceaux


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f"Ton ID Telegram : {update.effective_user.id}")


async def question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_chat_action(ChatAction.TYPING)
    # repondre() est bloquant : on l'exécute dans un thread
    texte = await asyncio.to_thread(repondre, update.message.text)
    for morceau in decouper(texte):
        try:
            await update.message.reply_text(en_html(morceau), parse_mode=ParseMode.HTML)
        except BadRequest:  # balises refusées par Telegram : on envoie le texte brut
            await update.message.reply_text(morceau)


def creer_app(token: str, user_id: int) -> Application:
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start, filters=PRIVE))
    app.add_handler(MessageHandler(filtre_question(user_id), question))
    return app


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    user_id = int(os.getenv("TELEGRAM_USER_ID") or 0)
    if not user_id:
        print("TELEGRAM_USER_ID absent : le bot répond seulement à /start, qui donne ton ID.")
    print("Bot démarré, Ctrl+C pour l'arrêter.")
    creer_app(os.environ["TELEGRAM_BOT_TOKEN"], user_id).run_polling()


if __name__ == "__main__":
    main()
