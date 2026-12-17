"""Sentinel-2 thumbnails per live alert (true colour and NDVI, before and after the alert date).

GET /api/v1/imagery/{alert_id}                       -> what is available, windows, scenes, attribution
GET /api/v1/imagery/{alert_id}/{kind}/{period}.png   -> the PNG, rendered via CDSE once, then cached

Only live alerts get imagery: showing real satellite images next to a simulated demo alert would
suggest the demo alert was observed. Renders are capped per day (IMAGERY_DAILY_LIMIT).
Rendering and caching live in app/imagery_cache.py, shared with the worker's optional pre-render job.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import imagery
from app.imagery_cache import Unavailable, ensure_image, utc
from app.models import Alert, ImageryAsset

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


def _scene_json(asset: ImageryAsset | None) -> dict[str, Any] | None:
    if asset is None or not asset.scene_id:
        return None
    return {
        "id": asset.scene_id,
        "captured_at": utc(asset.captured_at).isoformat() if asset.captured_at else None,
        "cloud_pct": asset.cloud_pct,
    }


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
    try:
        cached = ensure_image(session, request.app.state.cdse, settings, alert, kind, period)
    except Unavailable as exc:
        raise HTTPException(exc.status, exc.detail) from None
    return FileResponse(cached.path, media_type="image/png", headers=_headers(cached.year))
