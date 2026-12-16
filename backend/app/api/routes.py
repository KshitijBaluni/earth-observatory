"""Read-only API for the UI.

`mode=demo` returns only the illustrative demo rows, `mode=live` only ingested rows.
Demo and live data are never mixed in one response.
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models import (
    Alert,
    DataSource,
    Evidence,
    HumanActivity,
    Occurrence,
    Region,
    RestorationSite,
    SourceRun,
)
from app.ui_shape import to_ui

router = APIRouter()
Mode = Literal["demo", "live"]
# Live records grow by hundreds a day, so the UI bootstrap only carries a recent window.
LIVE_WINDOW_DAYS = 7  # alerts (FIRMS: near real time)
LIVE_ALERT_LIMIT = 3000
LIVE_SPECIES_DAYS = 30  # occurrences arrive in GBIF days or weeks after observation
LIVE_SPECIES_LIMIT = 3000
DEMO_CREDIT = "Earth Observatory illustrative demo dataset. Simulated records, no third-party data."

COLLECTIONS: dict[str, type] = {
    "alerts": Alert,
    "restoration": RestorationSite,
    "human-activity": HumanActivity,
    "biodiversity": Occurrence,
    "evidence": Evidence,
}


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def _rows(
    session: Session,
    model: type,
    mode: Mode,
    region: str | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> list[dict[str, Any]]:
    q = select(model).where(model.is_demo.is_(mode == "demo"))
    if region:
        q = q.where(model.region_key == region)
    q = q.order_by(model.pk).offset(offset)
    if limit is not None:
        q = q.limit(limit)
    return [to_ui(r) for r in session.scalars(q)]


def _recent(session: Session, model: type, days: int, limit: int) -> list[dict[str, Any]]:
    since = (datetime.now(UTC) - timedelta(days=days)).date()
    q = (
        select(model)
        .where(model.is_demo.is_(False), model.observed_on >= since)
        .order_by(model.observed_on.desc(), model.pk)
        .limit(limit)
    )
    return [to_ui(r) for r in session.scalars(q)]


def _utc(value: datetime | None) -> str | None:
    """ISO timestamp marked as UTC (SQLite returns naive datetimes)."""
    if value is None:
        return None
    return (value if value.tzinfo else value.replace(tzinfo=UTC)).isoformat()


def _sources(session: Session, request: Request) -> list[dict[str, Any]]:
    settings = request.app.state.settings
    adapters = {a.name: a for a in request.app.state.adapters}
    last_run = {
        r.source: r
        for r in session.scalars(
            select(SourceRun).where(
                SourceRun.id.in_(select(func.max(SourceRun.id)).group_by(SourceRun.source))
            )
        )
    }
    out = []
    for s in session.scalars(select(DataSource).order_by(DataSource.position)):
        run = last_run.get(s.name)
        adapter = adapters.get(s.name)
        out.append(
            {
                "name": s.name,
                "url": s.url,
                "provides": s.provides,
                "terms": s.terms,
                "state": s.state,
                # None: no adapter yet. False: adapter exists but its credentials are missing.
                "configured": adapter.enabled(settings) if adapter else None,
                "interval_minutes": adapter.interval_minutes if adapter else None,
                "last_run": None
                if run is None
                else {
                    "started_at": _utc(run.started_at),
                    "finished_at": _utc(run.finished_at),
                    "rows_added": run.rows_added,
                    "error": run.error,
                },
            }
        )
    return out


@router.get("/api/health")
def health(session: SessionDep) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {"status": "ok", "db": "ok"}


@router.get("/api/v1/bootstrap")
def bootstrap(request: Request, session: SessionDep, mode: Mode = "demo") -> dict[str, Any]:
    """Everything the current single-page UI needs in one request.

    Live alerts and species records are limited to a recent window (newest first, capped).
    Use /api/v1/{collection}?mode=live to page through everything.
    """
    return {
        "mode": mode,
        "live_window": {"days": LIVE_WINDOW_DAYS, "species_days": LIVE_SPECIES_DAYS}
        if mode == "live"
        else None,
        "regions": [
            {
                "key": r.key,
                "country": r.country,
                "region": r.name,
                "lat": r.lat,
                "lon": r.lon,
                "ecosystem": r.ecosystem,
                "ecosystems": r.ecosystems,
            }
            for r in session.scalars(select(Region).order_by(Region.key))
        ],
        "alerts": _recent(session, Alert, LIVE_WINDOW_DAYS, LIVE_ALERT_LIMIT)
        if mode == "live"
        else _rows(session, Alert, mode),
        "restoration": _rows(session, RestorationSite, mode),
        "human_activity": _rows(session, HumanActivity, mode),
        "biodiversity": _recent(session, Occurrence, LIVE_SPECIES_DAYS, LIVE_SPECIES_LIMIT)
        if mode == "live"
        else _rows(session, Occurrence, mode),
        "evidence": _rows(session, Evidence, mode),
        "sources": _sources(session, request),
    }


@router.get("/api/v1/sources")
def sources(request: Request, session: SessionDep) -> list[dict[str, Any]]:
    return _sources(session, request)


@router.get("/api/v1/attributions")
def attributions(request: Request, session: SessionDep, mode: Mode = "live") -> dict[str, Any]:
    """Credits for every source that has stored records in this mode, built from the stored rows.

    Groups the `licence` stored on each row, so the page shows what is actually held, not what an
    adapter could fetch. Per-record attribution (e.g. a GBIF rights holder) stays on each record.
    """
    adapters = {a.name: a for a in request.app.state.adapters}
    sources = {s.name: s for s in session.scalars(select(DataSource))}
    counts: dict[str, dict[str, int]] = {}
    for model in COLLECTIONS.values():
        q = (
            select(model.source, model.licence, func.count())
            .where(model.is_demo.is_(mode == "demo"))
            .group_by(model.source, model.licence)
        )
        for source, licence, n in session.execute(q):
            by_licence = counts.setdefault(source, {})
            key = licence or "Not recorded"
            by_licence[key] = by_licence.get(key, 0) + n
    out = []
    for name in sorted(counts):
        adapter, ds = adapters.get(name), sources.get(name)
        by_licence = counts[name]
        out.append(
            {
                "source": name,
                "url": ds.url if ds else None,
                "credit": adapter.attribution if adapter else DEMO_CREDIT if name == "demo" else None,
                "records": sum(by_licence.values()),
                "licences": [
                    {"licence": k, "records": v}
                    for k, v in sorted(by_licence.items(), key=lambda kv: (-kv[1], kv[0]))
                ],
            }
        )
    return {"mode": mode, "sources": out}


@router.get("/api/v1/{collection}")
def list_collection(
    collection: str,
    session: SessionDep,
    mode: Mode = "demo",
    region: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 200,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict[str, Any]]:
    model = COLLECTIONS.get(collection)
    if model is None:
        raise HTTPException(404, f"Unknown collection '{collection}'. Use one of: {', '.join(COLLECTIONS)}")
    return _rows(session, model, mode, region, limit, offset)


@router.get("/api/v1/{collection}/{record_id}")
def get_record(collection: str, record_id: str, session: SessionDep) -> dict[str, Any]:
    model = COLLECTIONS.get(collection)
    if model is None:
        raise HTTPException(404, f"Unknown collection '{collection}'")
    row = session.scalar(select(model).where(model.id == record_id))
    if row is None:
        raise HTTPException(404, f"No {collection} record '{record_id}'")
    return to_ui(row)
