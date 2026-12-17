"""Ingest worker: runs each enabled source adapter on its interval.

Run: python -m app.jobs.scheduler
Also logs an hourly heartbeat.
"""

import logging
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.db import make_engine, make_sessionmaker, migrate
from app.models import Alert, SourceRun
from app.sources import ADAPTERS, SourceAdapter

log = logging.getLogger("worker")


def redact(text: str, settings: Settings) -> str:
    """Remove any configured credential from text before it is stored or logged."""
    for secret in (
        settings.firms_map_key,
        settings.gfw_api_key,
        settings.cdse_client_secret,
        settings.admin_token,
    ):
        if secret:
            text = text.replace(secret, "<redacted>")
    return text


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
            run.error = redact(f"{type(exc).__name__}: {exc}", settings)[:2000]
            log.error("Source %s failed: %s", adapter.name, run.error)
        run.finished_at = datetime.now(UTC)
        session.add(run)
        session.commit()
        return run


def heartbeat(factory: sessionmaker[Session]) -> None:
    with factory() as session:
        live = session.scalar(select(func.count()).select_from(Alert).where(Alert.is_demo.is_(False)))
    log.info("Worker alive. Live alerts stored: %s. Adapters: %s", live, [a.name for a in ADAPTERS] or "none")


def _add_prerender(scheduler: BlockingScheduler, factory: sessionmaker[Session], settings: Settings) -> None:
    from app import imagery  # imported here: app.imagery_cache imports redact from this module
    from app.jobs.prerender import prerender

    if not imagery.configured(settings):
        log.warning("Imagery pre-render skipped: CDSE credentials not configured")
        return
    scheduler.add_job(
        prerender,
        "interval",
        hours=1,
        args=[factory, settings, imagery.CdseClient(settings), set()],
        next_run_time=datetime.now(UTC) + timedelta(minutes=5),  # after the first source runs
        id="imagery-prerender",
        max_instances=1,
        coalesce=True,
    )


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
    if settings.imagery_prerender_per_run > 0:
        _add_prerender(scheduler, factory, settings)
    log.info("Worker starting")
    scheduler.start()


if __name__ == "__main__":
    main()
