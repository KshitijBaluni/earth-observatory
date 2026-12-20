"""Read-only API for the UI.

`mode=demo` returns only the illustrative demo rows, `mode=live` only ingested rows.
Demo and live data are never mixed in one response.
"""

import math
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app import imagery
from app.models import (
    Alert,
    DataSource,
    Evidence,
    GbifDataset,
    HumanActivity,
    ImageryAsset,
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
GBIF_DATASET_URL = "https://www.gbif.org/dataset/"
DATASET_LIMIT = 100  # datasets listed per source on the attributions panel; the total is always given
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
    where: list[Any] | None = None,
) -> list[dict[str, Any]]:
    q = select(model).where(model.is_demo.is_(mode == "demo"), *(where or []))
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
    datasets = _datasets(session, mode)
    out = []
    for name in sorted(counts):
        adapter, ds = adapters.get(name), sources.get(name)
        by_licence = counts[name]
        listed = datasets.get(name, [])
        out.append(
            {
                "source": name,
                "kind": "records",
                "url": ds.url if ds else None,
                "credit": adapter.attribution if adapter else DEMO_CREDIT if name == "demo" else None,
                "records": sum(by_licence.values()),
                "licences": _licence_list(by_licence),
                "datasets": listed[:DATASET_LIMIT],
                "datasets_total": len(listed),
            }
        )
    if mode == "live":  # imagery is only rendered for live alerts, never for demo ones
        out.extend(_imagery_credits(session))
    return {"mode": mode, "sources": out}


def _licence_list(by_licence: dict[str, int]) -> list[dict[str, Any]]:
    return [
        {"licence": k, "records": v} for k, v in sorted(by_licence.items(), key=lambda kv: (-kv[1], kv[0]))
    ]


def _datasets(session: Session, mode: Mode) -> dict[str, list[dict[str, Any]]]:
    """GBIF datasets per source with their record counts, most records first.

    GBIF asks users to credit the datasets records come from; each dataset's page on GBIF.org gives its
    citation, so the panel links there. Only occurrences carry a dataset key today. `title` comes from
    `gbif_dataset` (filled by the GBIF adapter) and is None until the dataset has been looked up.
    """
    q = (
        select(Occurrence.source, Occurrence.dataset_key, GbifDataset.title, func.count())
        .outerjoin(GbifDataset, GbifDataset.key == Occurrence.dataset_key)
        .where(Occurrence.is_demo.is_(mode == "demo"), Occurrence.dataset_key.is_not(None))
        .group_by(Occurrence.source, Occurrence.dataset_key, GbifDataset.title)
        .order_by(Occurrence.source, func.count().desc(), Occurrence.dataset_key)
    )
    out: dict[str, list[dict[str, Any]]] = {}
    for source, key, title, n in session.execute(q):
        out.setdefault(source, []).append(
            {"key": key, "title": title, "url": GBIF_DATASET_URL + key, "records": n}
        )
    return out


def _imagery_credits(session: Session) -> list[dict[str, Any]]:
    """One entry per imagery provider with cached images, its credit built from the stored attribution lines.

    Copernicus asks for "Contains modified Copernicus Sentinel data [year]", so the credit lists the years of
    every cached image. Images have no demo flag: they are only ever rendered for live alerts.
    """
    q = (
        select(ImageryAsset.provider, ImageryAsset.licence, ImageryAsset.attribution, func.count())
        .group_by(ImageryAsset.provider, ImageryAsset.licence, ImageryAsset.attribution)
        .order_by(ImageryAsset.provider)
    )
    grouped: dict[str, tuple[dict[str, int], set[str]]] = {}
    for provider, licence, attribution, n in session.execute(q):
        by_licence, lines = grouped.setdefault(provider, ({}, set()))
        key = licence or "Not recorded"
        by_licence[key] = by_licence.get(key, 0) + n
        if attribution:
            lines.add(attribution)
    out = []
    for provider, (by_licence, lines) in grouped.items():
        out.append(
            {
                "source": provider,
                "kind": "imagery",
                "url": imagery.PROVIDER_URL if provider == imagery.PROVIDER else None,
                "credit": imagery.combined_attribution(lines),
                "records": sum(by_licence.values()),
                "licences": _licence_list(by_licence),
            }
        )
    return out


def _bbox(value: str) -> tuple[float, float, float, float]:
    """Parse `west,south,east,north` in WGS84 degrees. West > east means the box crosses the antimeridian."""
    parts = value.split(",")
    try:
        west, south, east, north = (float(p) for p in parts)
    except ValueError:
        raise HTTPException(422, "bbox must be four numbers: west,south,east,north") from None
    if not all(map(math.isfinite, (west, south, east, north))):
        raise HTTPException(422, "bbox values must be finite numbers")
    if not (-180 <= west <= 180 and -180 <= east <= 180):
        raise HTTPException(422, "bbox west and east must be between -180 and 180")
    if not (-90 <= south <= 90 and -90 <= north <= 90):
        raise HTTPException(422, "bbox south and north must be between -90 and 90")
    if south > north:
        raise HTTPException(422, "bbox south must not be greater than north")
    return west, south, east, north


def _alert_filters(category: str | None, since: date | None, bbox: str | None) -> list[Any]:
    where: list[Any] = []
    if category is not None:
        names = [c.strip() for c in category.split(",") if c.strip()]
        if not names:
            raise HTTPException(422, "category must name at least one alert category")
        where.append(Alert.category.in_(names))
    if since is not None:
        where.append(Alert.observed_on >= since)
    if bbox is not None:
        west, south, east, north = _bbox(bbox)
        where.append(Alert.lat.between(south, north))
        if west <= east:
            where.append(Alert.lon.between(west, east))
        else:
            where.append(or_(Alert.lon >= west, Alert.lon <= east))
    return where


@router.get("/api/v1/{collection}")
def list_collection(
    collection: str,
    session: SessionDep,
    mode: Mode = "demo",
    region: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 200,
    offset: Annotated[int, Query(ge=0)] = 0,
    category: Annotated[
        str | None, Query(description="Alerts only. One or more categories, comma-separated.")
    ] = None,
    since: Annotated[date | None, Query(description="Alerts only. Observed on or after this date.")] = None,
    bbox: Annotated[
        str | None,
        Query(description="Alerts only. west,south,east,north in WGS84 degrees; west > east crosses 180°."),
    ] = None,
) -> list[dict[str, Any]]:
    """Page through one collection in one mode. Alerts also filter by category, date and bounding box."""
    model = COLLECTIONS.get(collection)
    if model is None:
        raise HTTPException(404, f"Unknown collection '{collection}'. Use one of: {', '.join(COLLECTIONS)}")
    if model is not Alert and (category, since, bbox) != (None, None, None):
        raise HTTPException(422, "category, since and bbox filter alerts only")
    where = _alert_filters(category, since, bbox) if model is Alert else []
    return _rows(session, model, mode, region, limit, offset, where)


@router.get("/api/v1/{collection}/{record_id}")
def get_record(collection: str, record_id: str, session: SessionDep) -> dict[str, Any]:
    model = COLLECTIONS.get(collection)
    if model is None:
        raise HTTPException(404, f"Unknown collection '{collection}'")
    row = session.scalar(select(model).where(model.id == record_id))
    if row is None:
        raise HTTPException(404, f"No {collection} record '{record_id}'")
    return to_ui(row)
