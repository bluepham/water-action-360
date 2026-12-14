import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]

for env_candidate in (PROJECT_ROOT / ".env", BACKEND_ROOT / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate)

DATA_DIR = BACKEND_ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
TTS_CACHE_DIR = DATA_DIR / "tts_cache"
BACKUP_DIR = DATA_DIR / "backups"
for d in (DATA_DIR, UPLOAD_DIR, TTS_CACHE_DIR, BACKUP_DIR):
    d.mkdir(parents=True, exist_ok=True)


class Settings:
    APP_NAME: str = "WATER ACTION 360 API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = os.getenv("APP_ENV", "demo")
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")

    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY",
        "water-action-360-local-school-demo-secret-key-change-in-production-2026",
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

    DEMO_ADMIN_USERNAME: str = os.getenv("DEMO_ADMIN_USERNAME", "admin")
    DEMO_ADMIN_PASSWORD: str = os.getenv("DEMO_ADMIN_PASSWORD", "123456")

    DEFAULT_SQLITE_PATH = (DATA_DIR / "water_action_360.db").as_posix()
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH}")

    MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024  # 25 MB
    LOGIN_MAX_ATTEMPTS: int = 6
    LOGIN_WINDOW_SECONDS: int = 300

    VIENEU_TTS_URL: str = os.getenv("VIENEU_TTS_URL", "http://127.0.0.1:8018")
    VIENEU_DEFAULT_VOICE: str = os.getenv("VIENEU_DEFAULT_VOICE", "Mai Anh")
    ENABLE_EDGE_TTS_ENGLISH: bool = os.getenv("ENABLE_EDGE_TTS_ENGLISH", "true").lower() in ("1", "true", "yes")

    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    NOMINATIM_BASE_URL: str = os.getenv("NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org")
    NOMINATIM_USER_AGENT: str = os.getenv("NOMINATIM_USER_AGENT", "WaterAction360-SchoolSTEM/1.0")
    OSRM_BASE_URL: str = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
    OPEN_METEO_BASE_URL: str = os.getenv("OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1")
    OVERPASS_API_URL: str = os.getenv("OVERPASS_API_URL", "https://overpass-api.de/api/interpreter")
    LIBRETRANSLATE_URL: str = os.getenv("LIBRETRANSLATE_URL", "").strip()


settings = Settings()
