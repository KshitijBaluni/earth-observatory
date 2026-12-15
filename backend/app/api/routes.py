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
# Live alerts grow by hundreds a day, so the UI bootstrap only carries a recent window.
LIVE_WINDOW_DAYS = 7
LIVE_ALERT_LIMIT = 3000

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


def _live_alerts(session: Session) -> list[dict[str, Any]]:
    since = (datetime.now(UTC) - timedelta(days=LIVE_WINDOW_DAYS)).date()
    q = (
        select(Alert)
        .where(Alert.is_demo.is_(False), Alert.observed_on >= since)
        .order_by(Alert.observed_on.desc(), Alert.pk)
        .limit(LIVE_ALERT_LIMIT)
    )
    return [to_ui(r) for r in session.scalars(q)]


def _sources(session: Session) -> list[dict[str, Any]]:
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
        out.append(
            {
                "name": s.name,
                "url": s.url,
                "provides": s.provides,
                "terms": s.terms,
                "state": s.state,
                "last_run": None
                if run is None
                else {
                    "started_at": run.started_at.isoformat(),
                    "finished_at": run.finished_at.isoformat() if run.finished_at else None,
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
def bootstrap(session: SessionDep, mode: Mode = "demo") -> dict[str, Any]:
    """Everything the current single-page UI needs in one request.

    Live alerts are limited to the last LIVE_WINDOW_DAYS days (newest first, at most LIVE_ALERT_LIMIT).
    Use /api/v1/alerts?mode=live for paging through everything.
    """
    return {
        "mode": mode,
        "live_window": {"days": LIVE_WINDOW_DAYS, "limit": LIVE_ALERT_LIMIT} if mode == "live" else None,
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
        "alerts": _live_alerts(session) if mode == "live" else _rows(session, Alert, mode),
        "restoration": _rows(session, RestorationSite, mode),
        "human_activity": _rows(session, HumanActivity, mode),
        "biodiversity": _rows(session, Occurrence, mode),
        "evidence": _rows(session, Evidence, mode),
        "sources": _sources(session),
    }


@router.get("/api/v1/sources")
def sources(session: SessionDep) -> list[dict[str, Any]]:
    return _sources(session)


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
