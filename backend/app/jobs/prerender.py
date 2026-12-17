"""Optional worker job: render the true-colour thumbnails of recent live alerts before anyone opens them.

Off by default (IMAGERY_PRERENDER_PER_RUN=0), and only runs when CDSE credentials are set. When on, each
hourly run renders at most IMAGERY_PRERENDER_PER_RUN new images and stops once half of IMAGERY_DAILY_LIMIT
has been used today, so on-demand requests from the record panel always keep the other half.

What it renders: true colour only (NDVI stays on click in the UI), for live alerts observed in the last
7 days (the alerts the live bootstrap shows), highest confidence first, then newest. "Before" is rendered
straight away; "after" only once the alert is AFTER_MIN_AGE_DAYS old, because a cached image is never
re-rendered and Sentinel-2 revisits a place about every 5 days, so an earlier "after" window would often be
empty or show the day of the alert only.

A window with no scene is remembered for the life of the worker process and not searched again; a provider
error ends the run, and the next run tries again.
"""

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app import imagery
from app.config import Settings
from app.imagery_cache import Unavailable, ensure_image, rendered_today
from app.models import Alert, ImageryAsset

log = logging.getLogger("worker.prerender")

LIVE_DAYS = 7  # same window as the live bootstrap's alerts
AFTER_MIN_AGE_DAYS = 5
CANDIDATES = 500  # alerts looked at per run


def prerender(
    factory: sessionmaker[Session],
    settings: Settings,
    cdse: imagery.CdseClient,
    no_scene: set[tuple[str, str, str, str]],
) -> int:
    """Render up to IMAGERY_PRERENDER_PER_RUN missing true-colour images. Returns how many. Never raises."""
    per_run = settings.imagery_prerender_per_run
    if per_run <= 0 or not imagery.configured(settings):
        return 0
    budget = settings.imagery_daily_limit // 2
    today = imagery.today_utc()
    rendered = 0
    try:
        with factory() as session:
            alerts = session.scalars(
                select(Alert)
                .where(
                    Alert.is_demo.is_(False),
                    Alert.lat.is_not(None),
                    Alert.lon.is_not(None),
                    Alert.observed_on >= today - timedelta(days=LIVE_DAYS),
                )
                .order_by(Alert.confidence.desc().nulls_last(), Alert.observed_on.desc(), Alert.id)
                .limit(CANDIDATES)
            ).all()
            have = set(
                session.execute(
                    select(ImageryAsset.record_id, ImageryAsset.period).where(
                        ImageryAsset.kind == "truecolor",
                        ImageryAsset.record_id.in_([a.id for a in alerts]),
                    )
                ).all()
            )
            for alert in alerts:
                for period in imagery.PERIODS:
                    if (alert.id, period) in have:
                        continue
                    if period == "after" and (today - alert.observed_on).days < AFTER_MIN_AGE_DAYS:
                        continue
                    start, end = imagery.window(alert.observed_on, period, today)
                    key = (alert.id, period, start.isoformat(), end.isoformat())
                    if key in no_scene:
                        continue
                    if rendered >= per_run or rendered_today(session) >= budget:
                        return rendered
                    try:
                        ensure_image(session, cdse, settings, alert, "truecolor", period)
                    except Unavailable as exc:
                        if exc.status == 404:
                            no_scene.add(key)
                            continue
                        log.warning("Pre-render stopped: %s", exc.detail)  # cap, provider error or unset
                        return rendered
                    rendered += 1
    except Exception as exc:  # the worker must keep running its source jobs
        log.error("Pre-render failed: %s", type(exc).__name__)
    finally:
        if rendered:
            log.info("Pre-rendered %s thumbnail(s)", rendered)
    return rendered
