from pathlib import Path

import pytest
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage

import main
import tools
from services import get_chat_logs, get_view_count


class FauxModele:
    """Joue des réponses prévues et garde les messages reçus."""

    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.recus = []

    def invoke(self, messages):
        self.recus.append(messages)
        reponse = self.reponses.pop(0) if len(self.reponses) > 1 else self.reponses[0]
        if isinstance(reponse, Exception):
            raise reponse
        return reponse.model_copy(deep=True, update={"id": None})  # nouveau message à chaque appel


def appel(nom, **args):
    return AIMessage("", tool_calls=[{"name": nom, "args": args, "id": "1"}])


@pytest.fixture
def jouer(monkeypatch):
    # Pas de trace Langfuse ni d'appel réseau pendant les tests
    monkeypatch.setattr(main, "langfuse_handler", BaseCallbackHandler())

    def _jouer(*reponses):
        modele = FauxModele(*reponses)
        monkeypatch.setattr(main, "llm_with_tools", modele)
        return main.repondre("question"), modele

    return _jouer


def test_reponse_normale(jouer):
    assert jouer(AIMessage("bonjour"))[0] == "bonjour"


def test_csv_absent(jouer, monkeypatch):
    monkeypatch.setattr(tools, "view_csv_path", Path("absent.csv"))
    reponse, modele = jouer(
        appel("view_stat", start="2026-12-31", end="2026-12-31"), AIMessage("indisponible"))
    assert reponse == "indisponible"
    assert "introuvable" in modele.recus[1][-1].content


def test_dates_inversees_expliquees_au_modele(jouer):
    reponse, modele = jouer(
        appel("view_stat", start="2026-12-31", end="2026-12-01"), AIMessage("ok"))
    assert reponse == "ok"
    assert "start doit être avant end" in modele.recus[1][-1].content


def test_argument_manquant(jouer):
    reponse, modele = jouer(appel("view_stat", start="2026-12-31"), AIMessage("ok"))
    assert reponse == "ok"
    assert "end" in modele.recus[1][-1].content


def test_modele_indisponible(jouer):
    assert jouer(ConnectionError("secret interne"))[0] == main.MSG_ERREUR


def test_boucle_infinie_arretee(jouer):
    reponse, modele = jouer(appel("chat_logs", count=1))
    assert reponse == main.MSG_BOUCLE
    assert len(modele.recus) <= 5


def test_reponse_vide(jouer):
    assert jouer(AIMessage(""))[0] == main.MSG_VIDE


def test_ligne_csv_abimee_ignoree_et_signalee(tmp_path):
    f = tmp_path / "views.csv"
    f.write_text("date,accueil,chat,humains,robots\n2026-12-30,4,4,5,3\n2026-12-31,1\n")
    stats = get_view_count(f, "2026-12-30", "2026-12-31")
    assert stats["total"] == 8
    assert stats["lignes_ignorees"] == 1


def test_log_json_valide_mais_inattendu(tmp_path):
    (tmp_path / "a.jsonl").write_text('5\n{"ts": null, "question": "Q"}\n', encoding="utf-8")
    assert get_chat_logs(tmp_path) == []
