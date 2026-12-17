"""Render a thumbnail once via CDSE and cache it: shared by the imagery API and the worker's pre-render job.

`ensure_image` returns the cached file when there is one. Otherwise it checks the configuration and the daily
render cap, picks the main scene with the Catalog API, renders the PNG, writes it to IMAGERY_DIR and stores
an imagery_asset row. When it cannot, it raises `Unavailable` with the HTTP status the API answers with.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import imagery
from app.config import Settings
from app.jobs.scheduler import redact
from app.models import Alert, ImageryAsset

log = logging.getLogger(__name__)


class Unavailable(Exception):
    """No image now. `status` is what the API returns: 404 no scene, 429 cap, 502 provider, 503 unset."""

    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


@dataclass(frozen=True)
class Cached:
    path: Path
    year: int  # year of the data, for the credit line


def utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=UTC)  # SQLite returns naive datetimes; we store UTC


def rendered_today(session: Session) -> int:
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return session.scalar(
        select(func.count()).select_from(ImageryAsset).where(ImageryAsset.created_at >= midnight)
    )


def _scene(
    session: Session,
    cdse: imagery.CdseClient,
    settings: Settings,
    alert: Alert,
    period: str,
    start: date,
    end: date,
    bbox: list[float],
) -> imagery.Scene | None:
    """Main scene for the window. Reuses the other kind's lookup for the same period and window.

    Raises Unavailable(404) when the Catalog finds no scene, so no render is spent on an empty image.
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
        return imagery.Scene(sibling.scene_id, utc(sibling.captured_at), sibling.cloud_pct)
    try:
        features = cdse.search_scenes(imagery.catalog_body(bbox, start, end))
    except imagery.ImageryError as exc:
        log.warning("Scene search failed for %s: %s", alert.id, redact(str(exc), settings))
        return None
    scene = imagery.pick_scene(features)
    if scene is None:
        raise Unavailable(
            404,
            f"No Sentinel-2 scene with at most {imagery.MAX_CLOUD_PCT} % cloud between {start} and {end}.",
        )
    return scene


def ensure_image(
    session: Session,
    cdse: imagery.CdseClient,
    settings: Settings,
    alert: Alert,
    kind: imagery.Kind,
    period: imagery.Period,
) -> Cached:
    """The cached PNG for a live alert, rendering it first if needed. Raises Unavailable."""
    asset = session.scalar(
        select(ImageryAsset).where(
            ImageryAsset.record_id == alert.id, ImageryAsset.kind == kind, ImageryAsset.period == period
        )
    )
    if asset and settings.imagery_dir.joinpath(asset.file_path).is_file():
        when = asset.captured_at or asset.window_to
        return Cached(settings.imagery_dir / asset.file_path, when.year if when else alert.observed_on.year)

    if not imagery.configured(settings):
        raise Unavailable(503, "Imagery is not configured: set CDSE_CLIENT_ID and CDSE_CLIENT_SECRET.")
    if rendered_today(session) >= settings.imagery_daily_limit:
        raise Unavailable(429, "Daily imagery render limit reached. Try again tomorrow.")

    start, end = imagery.window(alert.observed_on, period, imagery.today_utc())
    bbox = imagery.bbox_around(alert.lat, alert.lon)
    scene = _scene(session, cdse, settings, alert, period, start, end, bbox)
    body = imagery.process_body(bbox, start, end, kind)
    try:
        png = cdse.render(body)
    except imagery.ImageryError as exc:
        log.warning("Imagery render failed for %s: %s", alert.id, redact(str(exc), settings))
        raise Unavailable(502, "The imagery provider did not return an image. Try again later.") from None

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
    return Cached(path, year)
