import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env", override=False)

database_setting = (
    os.getenv("DATABASE_PATH", "database/ecommerce.db").strip()
    or "database/ecommerce.db"
)

configured_path = Path(database_setting).expanduser()

if configured_path.is_absolute():
    DATABASE_PATH = configured_path.resolve()
else:
    DATABASE_PATH = (PROJECT_ROOT / configured_path).resolve()

APP_TITLE = "E-commerce Business Insights"
CACHE_TTL_SECONDS = 300

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip()


def require_gemini_settings():
    """Validate AI settings only when an AI feature is requested."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to the project .env file."
        )

    if not GEMINI_MODEL:
        raise ValueError(
            "GEMINI_MODEL is missing. Select an available model "
            "and add its ID to the project .env file."
        )

    return GEMINI_API_KEY, GEMINI_MODEL