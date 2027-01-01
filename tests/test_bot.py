import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from telegram import Chat, Message, MessageEntity, Update, User
from telegram.error import BadRequest

import bot

MOI = 42


def update(texte="Combien de vues hier ?", user_id=MOI, chat="private", champ="message"):
    entites = [MessageEntity("bot_command", 0, len(texte))] if texte.startswith("/") else []
    message = Message(1, datetime.now(timezone.utc), Chat(1, chat),
                      from_user=User(user_id, "Test", False), text=texte, entities=entites)
    return Update(1, **{champ: message})


@pytest.mark.parametrize("recu, autorise, attendu", [
    (update(), MOI, True),
    (update(user_id=99), MOI, False),
    (update(), 0, False),  # TELEGRAM_USER_ID non renseigné : personne n'a accès
    (update(chat="group"), MOI, False),
    (update(champ="edited_message"), MOI, False),
    (update(texte="/autre"), MOI, False),
])
def test_acces(recu, autorise, attendu):
    assert bool(bot.filtre_question(autorise).check_update(recu)) is attendu


@pytest.mark.parametrize("longueur, tailles", [(10, [10]), (5000, [4096, 904])])
def test_reponse_decoupee(monkeypatch, longueur, tailles):
    monkeypatch.setattr(bot, "repondre", lambda q: "a" * longueur)
    message = SimpleNamespace(text="q", reply_text=AsyncMock(), reply_chat_action=AsyncMock())
    asyncio.run(bot.question(SimpleNamespace(message=message), None))
    assert [len(c.args[0]) for c in message.reply_text.call_args_list] == tailles


@pytest.mark.parametrize("texte, attendu", [
    ("**8** vues", "<b>8</b> vues"),
    ("- **CPU** : 5 %\n* RAM", "• <b>CPU</b> : 5 %\n• RAM"),
    ("## Le **titre**", "<b>Le titre</b>"),
    ("lis `a.py`", "lis <code>a.py</code>"),
    ("a < b & <script>", "a &lt; b &amp; &lt;script&gt;"),
])
def test_markdown_en_html(texte, attendu):
    assert bot.en_html(texte) == attendu


def test_decoupe_en_fin_de_ligne():
    assert bot.decouper("a" * 3000 + "\n" + "b" * 3000) == ["a" * 3000, "b" * 3000]


def test_texte_brut_si_html_refuse(monkeypatch):
    monkeypatch.setattr(bot, "repondre", lambda q: "**x**")
    reply = AsyncMock(side_effect=[BadRequest("can't parse entities"), None])
    message = SimpleNamespace(text="q", reply_text=reply, reply_chat_action=AsyncMock())
    asyncio.run(bot.question(SimpleNamespace(message=message), None))
    assert reply.call_args.args[0] == "**x**"
