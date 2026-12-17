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
    # Copernicus Data Space Sentinel Hub endpoints. sentinelhub-py's defaults point at the commercial
    # Sentinel Hub and do not work with CDSE credentials, so both are set explicitly.
    cdse_base_url: str = "https://sh.dataspace.copernicus.eu"
    cdse_token_url: str = (
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    )
    # Rendered thumbnails (PNG) are cached here; the Docker image sets /data/imagery (the data volume).
    imagery_dir: Path = BACKEND_DIR / "data" / "imagery"
    # New renders allowed per UTC day, to stay inside the free CDSE processing quota. 0 = no new renders.
    imagery_daily_limit: int = 200
    # Worker pre-renders up to this many true-colour thumbnails of recent live alerts per hourly run,
    # never using more than half of IMAGERY_DAILY_LIMIT. 0 = off (images render when first opened).
    imagery_prerender_per_run: int = 0


@lru_cache
def get_settings() -> Settings:
    return Settings()
