"""Sentinel-2 thumbnails per live alert (true colour and NDVI, before and after the alert date).

GET /api/v1/imagery/{alert_id}                       -> what is available, windows, scenes, attribution
GET /api/v1/imagery/{alert_id}/{kind}/{period}.png   -> the PNG, rendered via CDSE once, then cached

Only live alerts get imagery: showing real satellite images next to a simulated demo alert would
suggest the demo alert was observed. Renders are capped per day (IMAGERY_DAILY_LIMIT).
"""

import logging
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import imagery
from app.jobs.scheduler import redact
from app.models import Alert, ImageryAsset

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/imagery")


def get_session(request: Request):
    with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def _live_alert(session: Session, alert_id: str) -> Alert:
    alert = session.scalar(select(Alert).where(Alert.id == alert_id))
    if alert is None or alert.is_demo:
        raise HTTPException(404, "No live alert with this id. Imagery is only rendered for live alerts.")
    if alert.lat is None or alert.lon is None or alert.observed_on is None:
        raise HTTPException(404, "This alert has no location or date, so there is no imagery for it.")
    return alert


def _headers(year: int) -> dict[str, str]:
    return {
        "Cache-Control": "public, max-age=86400",
        "X-Attribution": imagery.attribution(year),
        "X-Licence": imagery.LICENCE,
    }


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=UTC)  # SQLite returns naive datetimes; we store UTC


def _scene_json(asset: ImageryAsset | None) -> dict[str, Any] | None:
    if asset is None or not asset.scene_id:
        return None
    return {
        "id": asset.scene_id,
        "captured_at": _utc(asset.captured_at).isoformat() if asset.captured_at else None,
        "cloud_pct": asset.cloud_pct,
    }


def _scene(
    session: Session, request: Request, alert: Alert, period: str, start: date, end: date, bbox: list[float]
) -> imagery.Scene | None:
    """Main scene for the window. Reuses the other kind's lookup for the same period and window.

    Raises 404 when the Catalog finds no scene, so no render is spent on an empty image.
    Returns None when the Catalog cannot be reached: the image is still rendered, without metadata.
    """
    sibling = session.scalar(
        select(ImageryAsset).where(
            ImageryAsset.record_id == alert.id,
            ImageryAsset.period == period,
            ImageryAsset.window_from == start,
            ImageryAsset.window_to == end,
            ImageryAsset.scene_id.is_not(None),
        )
    )
    if sibling is not None and sibling.captured_at is not None:
        return imagery.Scene(sibling.scene_id, _utc(sibling.captured_at), sibling.cloud_pct)
    try:
        features = request.app.state.cdse.search_scenes(imagery.catalog_body(bbox, start, end))
    except imagery.ImageryError as exc:
        settings = request.app.state.settings
        log.warning("Scene search failed for %s: %s", alert.id, redact(str(exc), settings))
        return None
    scene = imagery.pick_scene(features)
    if scene is None:
        raise HTTPException(
            404,
            f"No Sentinel-2 scene with at most {imagery.MAX_CLOUD_PCT} % cloud between {start} and {end}.",
        )
    return scene


@router.get("/{alert_id}")
def imagery_index(alert_id: str, request: Request, session: SessionDep) -> dict[str, Any]:
    settings = request.app.state.settings
    alert = _live_alert(session, alert_id)
    assets = {
        (a.kind, a.period): a
        for a in session.scalars(select(ImageryAsset).where(ImageryAsset.record_id == alert.id))
    }
    today = imagery.today_utc()
    images = []
    for kind in imagery.KINDS:
        for period in imagery.PERIODS:
            start, end = imagery.window(alert.observed_on, period, today)
            images.append(
                {
                    "kind": kind,
                    "period": period,
                    "window": {"from": start.isoformat(), "to": end.isoformat()},
                    "url": f"/api/v1/imagery/{alert.id}/{kind}/{period}.png",
                    "cached": (kind, period) in assets,
                    "scene": _scene_json(assets.get((kind, period))),
                }
            )
    return {
        "alert_id": alert.id,
        "configured": imagery.configured(settings),
        "provider": imagery.PROVIDER,
        "licence": imagery.LICENCE,
        "attribution": imagery.attribution(alert.observed_on.year),
        "note": "Least-cloudy Sentinel-2 scene in each window. Context for review, not proof of a change.",
        "images": images,
    }


@router.get("/{alert_id}/{kind}/{period}.png")
def imagery_png(
    alert_id: str, kind: imagery.Kind, period: imagery.Period, request: Request, session: SessionDep
) -> FileResponse:
    settings = request.app.state.settings
    alert = _live_alert(session, alert_id)
    asset = session.scalar(
        select(ImageryAsset).where(
            ImageryAsset.record_id == alert.id, ImageryAsset.kind == kind, ImageryAsset.period == period
        )
    )
    if asset and settings.imagery_dir.joinpath(asset.file_path).is_file():
        when = asset.captured_at or asset.window_to
        year = when.year if when else alert.observed_on.year
        cached = settings.imagery_dir / asset.file_path
        return FileResponse(cached, media_type="image/png", headers=_headers(year))

    if not imagery.configured(settings):
        raise HTTPException(503, "Imagery is not configured: set CDSE_CLIENT_ID and CDSE_CLIENT_SECRET.")
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    rendered_today = session.scalar(
        select(func.count()).select_from(ImageryAsset).where(ImageryAsset.created_at >= midnight)
    )
    if rendered_today >= settings.imagery_daily_limit:
        raise HTTPException(429, "Daily imagery render limit reached. Try again tomorrow.")

    start, end = imagery.window(alert.observed_on, period, imagery.today_utc())
    bbox = imagery.bbox_around(alert.lat, alert.lon)
    scene = _scene(session, request, alert, period, start, end, bbox)
    body = imagery.process_body(bbox, start, end, kind)
    try:
        png = request.app.state.cdse.render(body)
    except imagery.ImageryError as exc:
        log.warning("Imagery render failed for %s: %s", alert.id, redact(str(exc), settings))
        raise HTTPException(502, "The imagery provider did not return an image. Try again later.") from None

    path = imagery.file_path(settings, alert.id, kind, period)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(png)
    tmp.replace(path)
    rel = str(path.relative_to(settings.imagery_dir))
    if asset is None:
        asset = ImageryAsset(record_id=alert.id, kind=kind, period=period)
        session.add(asset)
    asset.provider = imagery.PROVIDER
    asset.window_from, asset.window_to = start, end
    year = scene.captured_at.year if scene else end.year  # the credit names the year of the data
    asset.licence, asset.attribution = imagery.LICENCE, imagery.attribution(year)
    asset.file_path = rel
    asset.scene_id = scene.scene_id if scene else None
    asset.captured_at = scene.captured_at if scene else None
    asset.cloud_pct = scene.cloud_pct if scene else None
    try:
        session.commit()
    except IntegrityError:
        session.rollback()  # a parallel request stored the same image first; the file is the same
    return FileResponse(path, media_type="image/png", headers=_headers(year))
