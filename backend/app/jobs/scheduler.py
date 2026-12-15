"""Ingest worker: runs each enabled source adapter on its interval.

Run: python -m app.jobs.scheduler
In phase 0 no adapters exist yet, so it only logs a heartbeat.
"""

import logging
from datetime import UTC, datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.db import make_engine, make_sessionmaker, migrate
from app.models import Alert, SourceRun
from app.sources import ADAPTERS, SourceAdapter

log = logging.getLogger("worker")


def run_adapter(adapter: SourceAdapter, factory: sessionmaker[Session], settings: Settings) -> SourceRun:
    """Run one adapter and record the outcome in source_run. Never raises."""
    with factory() as session:
        run = SourceRun(source=adapter.name)
        session.add(run)
        session.commit()
        try:
            run.rows_added = adapter.run(session, settings)
        except Exception as exc:  # one failing source must not stop the others
            session.rollback()
            run.error = f"{type(exc).__name__}: {exc}"[:2000]
            log.exception("Source %s failed", adapter.name)
        run.finished_at = datetime.now(UTC)
        session.add(run)
        session.commit()
        return run


def heartbeat(factory: sessionmaker[Session]) -> None:
    with factory() as session:
        live = session.scalar(select(func.count()).select_from(Alert).where(Alert.is_demo.is_(False)))
    log.info("Worker alive. Live alerts stored: %s. Adapters: %s", live, [a.name for a in ADAPTERS] or "none")


def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    migrate(settings.database_url)
    factory = make_sessionmaker(make_engine(settings.database_url))

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(heartbeat, "interval", hours=1, args=[factory], next_run_time=datetime.now(UTC))
    for adapter in ADAPTERS:
        if not adapter.enabled(settings):
            log.warning("Source %s skipped: credentials not configured", adapter.name)
            continue
        scheduler.add_job(
            run_adapter,
            "interval",
            minutes=adapter.interval_minutes,
            args=[adapter, factory, settings],
            next_run_time=datetime.now(UTC),
            id=adapter.name,
            max_instances=1,
            coalesce=True,
        )
    log.info("Worker starting")
    scheduler.start()


if __name__ == "__main__":
    main()
