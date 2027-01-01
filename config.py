import os
from pathlib import Path
from dotenv import load_dotenv



def lire_masquage(valeur: str | None) -> bool:
    """Masquage actif par défaut : seul « false » le désactive."""
    return (valeur or "").strip().lower() != "false"


load_dotenv()
langfuse_masquage = lire_masquage(os.getenv("LANGFUSE_MASK_CONTENT"))
model_id = os.getenv("MODEL_ID") or "Qwen/Qwen4-35B-A3B"
model_provider = os.getenv("MODEL_PROVIDER") or "dekallm"
view_csv_path = Path(os.getenv("VIEW_CSV_PATH", "data_test/views.csv"))
chat_logs_path = Path(os.getenv("CHAT_LOG_PATH", "data_test/logs"))