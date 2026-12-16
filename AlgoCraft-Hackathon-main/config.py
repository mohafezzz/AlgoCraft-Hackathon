import os


def _load_dotenv(path: str = ".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


_load_dotenv()


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


DB_PATH = os.getenv("DB_PATH", "algocraft.db")

JUDGE_URL = os.getenv(
    "JUDGE_URL",
    "https://ce.judge0.com/submissions?base64_encoded=false&wait=true"
)
JUDGE_API_KEY = os.getenv("JUDGE_API_KEY", "").strip()
JUDGE_TIMEOUT = _get_float("JUDGE_TIMEOUT", 6.0)
DEFAULT_TIME_LIMIT = _get_float("DEFAULT_TIME_LIMIT", 3.0)
DEFAULT_MEMORY_LIMIT = _get_int("DEFAULT_MEMORY_LIMIT", 256)

RATING_STEP = _get_int("RATING_STEP", 100)
MIN_RATING = _get_int("MIN_RATING", 800)
MAX_RATING = _get_int("MAX_RATING", 1600)
CONSECUTIVE_FAILS_TO_LOCK = _get_int("CONSECUTIVE_FAILS_TO_LOCK", 3)
REMEDIAL_TARGET = _get_int("REMEDIAL_TARGET", 3)

MAX_FAILED_LOGINS = _get_int("MAX_FAILED_LOGINS", 5)
LOCKOUT_MINUTES = _get_int("LOCKOUT_MINUTES", 10)
