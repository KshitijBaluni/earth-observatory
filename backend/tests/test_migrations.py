import sqlite3

from alembic import command
from alembic.config import Config

from app.db import BACKEND_DIR

KEY = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"


def _config(url):
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def test_0004_backfills_gbif_dataset_keys_from_the_stored_attribution(tmp_path):
    path = tmp_path / "m.db"
    cfg = _config(f"sqlite:///{path}")
    command.upgrade(cfg, "0003")
    rows = [
        ("GBIF-1", "GBIF", "1", 0, f"Holder via GBIF.org (gbif.org/occurrence/1, dataset {KEY.upper()})"),
        ("GBIF-2", "GBIF", "2", 0, "Holder via GBIF.org (gbif.org/occurrence/2, dataset None)"),
        ("GBIF-3", "GBIF", "3", 0, "A very long rights holder name cut at 200 chars (gbif.org/occurr"),
        ("D-1", "demo", "d1", 1, f"Demo, dataset {KEY})"),
    ]
    with sqlite3.connect(path) as db:
        db.executemany(
            "INSERT INTO occurrence (id, source, external_id, is_demo, attribution, species, fetched_at)"
            " VALUES (?, ?, ?, ?, ?, 'Rhizophora mangle', '2026-12-18')",
            rows,
        )
    command.upgrade(cfg, "0004")
    with sqlite3.connect(path) as db:
        got = dict(db.execute("SELECT id, dataset_key FROM occurrence"))
    assert got == {"GBIF-1": KEY, "GBIF-2": None, "GBIF-3": None, "D-1": None}
    command.downgrade(cfg, "0003")
