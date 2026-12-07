import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
REFUND_ESCALATION_LIMIT = float(os.getenv("REFUND_ESCALATION_LIMIT", "100.0"))
DB_PATH = "orders.db"
POLICY_FILE_PATH = "data/store_policies.md"
