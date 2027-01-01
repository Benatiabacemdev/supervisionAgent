import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
view_csv_path = Path(os.getenv("VIEW_CSV_PATH", "data_test/views.csv"))
chat_logs_path = Path(os.getenv("CHAT_LOG_PATH", "data_test/logs"))