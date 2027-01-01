import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
model_id = os.getenv("MODEL_ID") or "Qwen/Qwen4-35B-A3B"
model_provider = os.getenv("MODEL_PROVIDER") or "dekallm"
view_csv_path = Path(os.getenv("VIEW_CSV_PATH", "data_test/views.csv"))
chat_logs_path = Path(os.getenv("CHAT_LOG_PATH", "data_test/logs"))