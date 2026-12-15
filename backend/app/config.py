"""Settings, read from environment variables or the repo-level .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{BACKEND_DIR / 'data' / 'earth.db'}"
    frontend_dir: Path = REPO_DIR / "frontend"
    seed_demo: bool = True
    log_level: str = "INFO"
    # Bearer token for /api/v1/admin/*. Empty disables the admin endpoints. Never sent to the browser.
    admin_token: str = ""
    # Data-source credentials arrive in later phases. They stay server-side only.
    firms_map_key: str = ""
    gfw_api_key: str = ""
    cdse_client_id: str = ""
    cdse_client_secret: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
