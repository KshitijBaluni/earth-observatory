"""Run one source adapter now, outside the schedule.

Usage: python -m app.jobs.run_once "NASA FIRMS"
"""

import logging
import sys

from app.config import get_settings
from app.db import make_engine, make_sessionmaker, migrate
from app.jobs.scheduler import run_adapter
from app.seed.demo import seed_demo
from app.sources import ADAPTERS


def main(argv: list[str]) -> int:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s %(message)s")
    names = {a.name: a for a in ADAPTERS}
    if len(argv) != 1 or argv[0] not in names:
        print(f"usage: python -m app.jobs.run_once <source>   sources: {', '.join(names)}")
        return 2
    adapter = names[argv[0]]
    if not adapter.enabled(settings):
        print(f"{adapter.name} is not configured (credentials missing in .env)")
        return 1
    migrate(settings.database_url)
    factory = make_sessionmaker(make_engine(settings.database_url))
    with factory() as session:
        seed_demo(session)  # regions and source list must exist
    run = run_adapter(adapter, factory, settings)
    print(
        f"{adapter.name}: {run.rows_added} rows added or updated"
        + (f", error: {run.error}" if run.error else "")
    )
    return 1 if run.error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
