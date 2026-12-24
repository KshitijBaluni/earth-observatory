"""Worker pre-render job. CDSE is mocked with the FakeCdse from test_imagery; tests never call it."""

from datetime import timedelta

import httpx
import pytest
from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import select

from app import imagery
from app.db import make_engine, make_sessionmaker, migrate
from app.imagery import CdseClient
from app.jobs import scheduler as worker
from app.jobs.prerender import AFTER_MIN_AGE_DAYS, prerender
from app.models import Alert, ImageryAsset
from tests.test_imagery import SECRET, FakeCdse, no_wait

TODAY = imagery.today_utc()


@pytest.fixture
def on(keyed):
    return keyed.model_copy(update={"imagery_prerender_per_run": 10})


@pytest.fixture
def keyed(settings, tmp_path):
    return settings.model_copy(
        update={
            "cdse_client_id": "test-client-id",
            "cdse_client_secret": SECRET,
            "imagery_dir": tmp_path / "imagery",
        }
    )


def setup(settings, alerts):
    migrate(settings.database_url)
    factory = make_sessionmaker(make_engine(settings.database_url))
    with factory() as s:
        s.add_all(alerts)
        s.commit()
    return factory


def alert(n, age_days, confidence=None, demo=False, lat=-3.1):
    return Alert(
        id=f"FIRMS-p{n}",
        external_id=f"p{n}",
        source="NASA FIRMS",
        licence="x",
        category="Fire event",
        type="t",
        status="Detected",
        lat=lat,
        lon=-60.0,
        confidence=confidence,
        observed_on=TODAY - timedelta(days=age_days),
        is_demo=demo,
    )


def run(settings, factory, fake, no_scene=None):
    cdse = CdseClient(settings, httpx.Client(transport=httpx.MockTransport(fake)), sleep=no_wait)
    return prerender(factory, settings, cdse, set() if no_scene is None else no_scene)


def stored(factory):
    with factory() as s:
        return {(a.record_id, a.kind, a.period) for a in s.scalars(select(ImageryAsset))}


def test_off_by_default_and_without_credentials(settings, keyed):
    fake = FakeCdse()
    assert keyed.imagery_prerender_per_run == 0
    factory = setup(keyed, [alert(1, 6)])
    assert run(keyed, factory, fake) == 0
    unset = settings.model_copy(update={"imagery_prerender_per_run": 10})
    assert run(unset, factory, fake) == 0
    assert not fake.requests


def test_renders_true_colour_for_recent_live_alerts_only(on):
    fake = FakeCdse()
    factory = setup(
        on,
        [
            alert(1, AFTER_MIN_AGE_DAYS),  # before and after
            alert(2, 1),  # too fresh for "after"
            alert(3, 9),  # older than the live bootstrap's 7 days
            alert(4, 6, demo=True),  # demo alerts never get imagery
            alert(5, 6, lat=None),
        ],
    )
    assert run(on, factory, fake) == 3
    assert stored(factory) == {
        ("FIRMS-p1", "truecolor", "before"),
        ("FIRMS-p1", "truecolor", "after"),
        ("FIRMS-p2", "truecolor", "before"),
    }
    assert all("B08" not in r["evalscript"] for r in fake.renders)  # no NDVI
    assert run(on, factory, fake) == 0  # everything cached: no new requests
    assert len(fake.renders) == 3


def test_per_run_limit_and_confidence_order(on):
    limited = on.model_copy(update={"imagery_prerender_per_run": 2})
    factory = setup(limited, [alert(1, 6, 0.3), alert(2, 6, 0.9), alert(3, 6, None)])
    assert run(limited, factory, FakeCdse()) == 2
    assert stored(factory) == {("FIRMS-p2", "truecolor", "before"), ("FIRMS-p2", "truecolor", "after")}


def test_keeps_half_the_daily_limit_for_on_demand(on):
    capped = on.model_copy(update={"imagery_daily_limit": 5})
    factory = setup(capped, [alert(n, 6) for n in range(1, 5)])
    assert run(capped, factory, FakeCdse()) == 2  # 5 // 2
    assert run(capped, factory, FakeCdse()) == 0


def test_window_without_scene_is_not_searched_again(on):
    fake = FakeCdse(scenes=[])
    factory = setup(on, [alert(1, 2)])
    no_scene: set = set()
    assert run(on, factory, fake, no_scene) == 0
    assert run(on, factory, fake, no_scene) == 0
    assert len(fake.searches) == 1 and not fake.renders and len(no_scene) == 1


def test_provider_error_ends_the_run_without_leaking(on, caplog):
    fake = FakeCdse(process_status=500)
    factory = setup(on, [alert(1, 6), alert(2, 6)])
    assert run(on, factory, fake) == 0
    assert len(fake.renders) == 3 and not stored(factory)  # one alert: 3 tries on the 500, then the run stops
    assert "Pre-render stopped" in caplog.text and SECRET not in caplog.text


def test_worker_schedules_the_job_only_when_on_and_configured(settings, keyed, on):
    unset = settings.model_copy(update={"imagery_prerender_per_run": 10})
    for s, expected in ((keyed, False), (unset, False), (on, True)):
        sched = BlockingScheduler(timezone="UTC")
        if s.imagery_prerender_per_run > 0:
            worker._add_prerender(sched, None, s)
        assert (sched.get_job("imagery-prerender") is not None) is expected
