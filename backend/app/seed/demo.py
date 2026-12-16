"""Load the illustrative demo dataset (is_demo=true).

demo_data.json is generated from frontend/js/data/demo.js by scripts/export-demo-data.mjs,
so demo mode served by the API matches the static page exactly.
Run: python -m app.seed.demo
"""

import json
import logging
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Alert, DataSource, Evidence, HumanActivity, Occurrence, Region, RestorationSite
from app.ui_shape import from_ui

log = logging.getLogger(__name__)
DEMO_FILE = Path(__file__).with_name("demo_data.json")
DEMO_LICENCE = "Illustrative demo data (not real observations)"

COLLECTIONS = [
    ("alerts", Alert),
    ("restoration", RestorationSite),
    ("human_activity", HumanActivity),
    ("biodiversity", Occurrence),
    ("evidence", Evidence),
]


def seed_demo(session: Session) -> bool:
    """Insert the demo dataset if no demo rows exist. Returns True if it inserted."""
    if session.scalar(select(func.count()).select_from(Alert).where(Alert.is_demo)):
        return False
    data = json.loads(DEMO_FILE.read_text())

    for r in data["regions"]:
        session.merge(
            Region(
                key=r["key"],
                country=r["country"],
                name=r["region"],
                lat=r["lat"],
                lon=r["lon"],
                ecosystem=r["ecosystem"],
                ecosystems=r["ecosystems"],
            )
        )
    for i, s in enumerate(data["sources"]):
        session.merge(
            DataSource(
                name=s["name"],
                url=s["url"],
                provides=s["provides"],
                terms=s["terms"],
                state=s["state"],
                position=i,
            )
        )
    session.flush()

    for key, model in COLLECTIONS:
        for item in data[key]:
            session.add(
                model(
                    **from_ui(model, item),
                    source="demo",
                    external_id=item["id"],
                    licence=DEMO_LICENCE,
                    is_demo=True,
                )
            )
    session.commit()
    log.info("Seeded demo data: %s", {k: len(data[k]) for k, _ in COLLECTIONS})
    return True


if __name__ == "__main__":
    from app.config import get_settings
    from app.db import make_engine, make_sessionmaker, migrate

    logging.basicConfig(level="INFO")
    settings = get_settings()
    migrate(settings.database_url)
    with make_sessionmaker(make_engine(settings.database_url))() as s:
        print("seeded" if seed_demo(s) else "demo data already present")
