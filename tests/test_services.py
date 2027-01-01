import json
from services import get_view_count, get_vps_state, get_chat_logs

def entree(ts, question, answer="ok"):
    return json.dumps({"ts": ts, "lang": "fr", "status": "done",
                       "question": question, "answer": answer}) + "\n"

def test_view_count(tmp_path):
    f = tmp_path / "vues.csv"
    f.write_text("date,accueil,chat,humains,robots\n2026-12-29,0,0,0,0\n2026-12-30,4,4,5,3\n")
    result =  get_view_count(f, "2026-12-24", "2026-12-30")
    assert result["accueil"] == 4
    assert result["chat"] == 4
    assert result["humains"] == 5
    assert result["robots"] == 3
    assert result["jours_avec_donnees"] == 2
    assert result["total"] == 8

def test_vps_state():
    assert all(0 <= v <= 100 for v in get_vps_state().values())
def test_plusieurs_fichiers(tmp_path):
    (tmp_path / "a.jsonl").write_text(
        entree("2026-12-15T22:04:24Z", "Q1") + entree("2026-12-15T22:10:03Z", "Q2"),
        encoding="utf-8")
    (tmp_path / "b.jsonl").write_text(
        entree("2026-12-16T09:00:00Z", "Q3", "x" * 1000), encoding="utf-8")
    logs = get_chat_logs(tmp_path, 2)
    assert [e["question"] for e in logs] == ["Q3", "Q2"]
    assert len(logs[0]["reponse"]) == 300
    assert logs[1]["date"] == "2026-12-15 23:10"

def test_ligne_abimee_ignoree(tmp_path):
    (tmp_path / "a.jsonl").write_text(
        entree("2026-12-15T22:04:24Z", "Q1") + '{"ts": "2026-12', encoding="utf-8")
    assert len(get_chat_logs(tmp_path)) == 1

def test_dossier_vide(tmp_path):
    assert get_chat_logs(tmp_path) == []