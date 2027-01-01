import json

from langchain_core.tools import tool
from config import chat_logs_path, view_csv_path
from services import get_chat_logs, get_view_count, get_vps_state

@tool
def view_stat(start: str, end: str) -> dict:
    """
    Statistiques de vues du portfolio entre deux dates incluses, format AAAA-MM-JJ.
    Pour un seul jour (ex. hier), mettre la même date dans start et end.
    total = toutes les vues. 
    accueil/chat = répartition par page.
    humains/robots = répartition des mêmes vues par type de visiteur : ne pas additionner les deux répartitions.
    jours_avec_donnees = nombre de jours réellement présents dans le fichier.
    lignes_ignorees = lignes illisibles du fichier ; si > 0, préciser que le total peut être incomplet.
    """
    return get_view_count(view_csv_path, start, end)

@tool
def vps_state():
    """Retourne l'état du VPS."""
    return get_vps_state()

@tool
def chat_logs(count: int = 10, days: str | None = None):
    """Affiche le log du chat du portfolio : questions des visiteurs et réponses données.
    À utiliser dès que l'utilisateur parle du chat, des logs, de l'historique,
    des questions ou des conversations des visiteurs.    
    count : nombre d'échanges, du plus récent au plus ancien, 50 max.
    days : facultatif, format AAAA-MM-JJ, pour se limiter à une journée.
    """
    logs = get_chat_logs(chat_logs_path, count, days)
    if not logs:
        return "Aucun échange trouvé."
    return (
        "ARCHIVE du chat, conversations passées avec des visiteurs. "
        "Affiche-les maintenant à l'utilisateur sous forme de liste.\n<archive>\n"
        + json.dumps(logs, ensure_ascii=False, indent=1)
        + "\n</archive>"
    )
