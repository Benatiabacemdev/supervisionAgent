import csv
import json
from datetime import date, datetime
import psutil
from zoneinfo import ZoneInfo
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

COLONNES = ("accueil", "chat", "humains", "robots")

MAX_LOGS = 50
MAX_REPONSE = 300
PARIS = ZoneInfo("Europe/Paris")

def get_view_count(path, start, end):
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    if start > end:
        raise ValueError("start doit être avant end")

    stats = dict.fromkeys(COLONNES, 0)
    stats["jours_avec_donnees"] = 0
    stats["lignes_ignorees"] = 0
    with open(path, newline="", encoding="utf-8") as f:
        lecteur = csv.DictReader(f)
        for ligne in lecteur:
            try:
                jour = date.fromisoformat(ligne["date"])
                valeurs = {col: int(ligne[col]) for col in COLONNES}
            except (ValueError, KeyError, TypeError):
                logger.warning("Ligne ignorée : %s:%d", Path(path).name, lecteur.line_num)
                stats["lignes_ignorees"] += 1
                continue
            if start <= jour <= end:
                stats["jours_avec_donnees"] += 1
                for col in COLONNES:
                    stats[col] += valeurs[col]

    stats["total"] = stats["accueil"] + stats["chat"]
    return stats

def get_vps_state():
    return {
        "cpu_pct": psutil.cpu_percent(interval=1),
        "ram_pct": psutil.virtual_memory().percent,
        "disque_pct": psutil.disk_usage("/").percent,
    }

def get_chat_logs(path, maxLogs=100, days=None):
    n = max(1, min(maxLogs, MAX_LOGS))
    dossier = Path(path)
    if not dossier.is_dir():
        raise FileNotFoundError(f"Dossier de logs introuvable : {dossier}")

    echanges = []
    for fichier in dossier.glob("*.json*"):
        with open(fichier, encoding="utf-8") as f:
            for num, ligne in enumerate(f, 1):
                if not ligne.strip():
                    continue
                try:
                    e = json.loads(ligne)
                    utc = datetime.fromisoformat(e["ts"].replace("Z", "+00:00"))
                    echanges.append((utc, {
                        "date": utc.astimezone(PARIS).strftime("%Y-%m-%d %H:%M"),
                        "langue": e.get("lang", ""),
                        "statut": e.get("status", ""),
                        "question": e["question"],
                        "reponse": (e.get("answer") or "")[:MAX_REPONSE],
                    }))
                except (ValueError, KeyError, TypeError, AttributeError):
                    logger.warning("Ligne ignorée : %s:%d", fichier.name, num)
    if days:
        echanges = [x for x in echanges if x[1]["date"].startswith(days)]

    echanges.sort(key=lambda x: x[0], reverse=True)  # le plus récent d'abord
    return [e for _, e in echanges[:n]]