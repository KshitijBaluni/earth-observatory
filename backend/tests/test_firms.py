from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select

from app.db import make_engine, make_sessionmaker, migrate
from app.jobs.scheduler import run_adapter
from app.models import Alert, DataSource
from app.seed.demo import seed_demo
from app.sources.firms import SENSORS, FirmsAdapter, FirmsError

SAMPLE = (Path(__file__).parent / "fixtures" / "firms_viirs_sample.csv").read_text()
HEADER = SAMPLE.splitlines()[0] + "\n"
KEY = "testkey0123456789"


def mock_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture
def factory(settings):
    migrate(settings.database_url)
    f = make_sessionmaker(make_engine(settings.database_url))
    with f() as s:
        seed_demo(s)
    return f


@pytest.fixture
def keyed(settings):
    return settings.model_copy(update={"firms_map_key": KEY})


def amazon_only(request: httpx.Request) -> httpx.Response:
    """Real sample for the Amazon box on NOAA-20, empty CSV everywhere else."""
    assert f"/{KEY}/" in request.url.path
    body = SAMPLE if "/VIIRS_NOAA20_NRT/-65.0,-8.0,-55.0,1.0/" in request.url.path else HEADER
    return httpx.Response(200, text=body)


def test_disabled_without_key(settings):
    assert FirmsAdapter().enabled(settings) is False


def test_ingest_maps_detections_to_live_alerts(factory, keyed):
    calls = []

    def handler(req):
        calls.append(req)
        return amazon_only(req)

    with factory() as s:
        n = FirmsAdapter(mock_client(handler)).run(s, keyed)
        rows = s.scalars(select(Alert).where(Alert.source == "NASA FIRMS")).all()
        assert n == len(rows) == len(SAMPLE.splitlines()) - 1
        a = rows[0]
        assert (a.region_key, a.category, a.status, a.is_demo) == ("AM", "Fire event", "Detected", False)
        assert a.area_ha is None and a.confidence in (0.3, 0.6, 0.9)
        assert a.licence and a.attribution.startswith("NASA FIRMS")
        assert s.get(DataSource, "NASA FIRMS").state == "Connected"
    assert len(calls) == 5 * len(SENSORS)  # 5 pilot regions x sensors


def test_rerun_is_idempotent(factory, keyed):
    adapter = FirmsAdapter(mock_client(amazon_only))
    with factory() as s:
        adapter.run(s, keyed)
        adapter.run(s, keyed)
        count = s.scalar(select(func.count()).select_from(Alert).where(Alert.source == "NASA FIRMS"))
    assert count == len(SAMPLE.splitlines()) - 1


def test_live_and_demo_stay_separate(factory, keyed, settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with factory() as s:
        FirmsAdapter(mock_client(amazon_only)).run(s, keyed)
    with TestClient(create_app(settings)) as c:
        live = c.get("/api/v1/alerts?mode=live").json()
        demo = c.get("/api/v1/alerts?mode=demo").json()
    assert live and all(a["id"].startswith("FIRMS-") for a in live)
    assert demo and not any(a["id"].startswith("FIRMS-") for a in demo)


def test_bad_key_message_is_an_error_without_the_key(factory, keyed):
    adapter = FirmsAdapter(mock_client(lambda req: httpx.Response(200, text=f"Invalid MAP_KEY {KEY}.")))
    with factory() as s, pytest.raises(FirmsError) as err:
        adapter.run(s, keyed)
    assert KEY not in str(err.value)


def test_http_error_recorded_redacted(factory, keyed):
    def boom(req):
        raise httpx.ConnectError(f"cannot reach {req.url}")

    run = run_adapter(FirmsAdapter(mock_client(boom)), factory, keyed)
    assert run.error and KEY not in run.error and run.finished_at


def test_live_bootstrap_only_carries_recent_alerts(factory, settings):
    from datetime import UTC, datetime, timedelta

    from fastapi.testclient import TestClient

    from app.api.routes import LIVE_WINDOW_DAYS
    from app.main import create_app

    today = datetime.now(UTC).date()
    with factory() as s:
        for i, age in enumerate([0, 1, LIVE_WINDOW_DAYS + 3]):
            s.add(
                Alert(
                    id=f"T-{i}",
                    external_id=f"t{i}",
                    source="test",
                    licence="x",
                    attribution="x",
                    category="Fire event",
                    type="t",
                    status="Detected",
                    observed_on=today - timedelta(days=age),
                    is_demo=False,
                    fetched_at=datetime.now(UTC),
                )
            )
        s.commit()
    with TestClient(create_app(settings)) as c:
        body = c.get("/api/v1/bootstrap?mode=live").json()
        everything = c.get("/api/v1/alerts?mode=live").json()
    assert [a["id"] for a in body["alerts"]] == ["T-0", "T-1"]  # newest first, old one left out
    assert body["live_window"]["days"] == LIVE_WINDOW_DAYS
    assert len(everything) == 3


def test_server_errors_are_retried_then_succeed(factory, keyed):
    seen: set[str] = set()
    waits: list[float] = []

    def flaky(req):
        if req.url.path not in seen:  # every URL fails once with a 503, then answers
            seen.add(req.url.path)
            return httpx.Response(503, text="busy")
        return amazon_only(req)

    with factory() as s:
        n = FirmsAdapter(mock_client(flaky), sleep=waits.append).run(s, keyed)
    assert n == len(SAMPLE.splitlines()) - 1
    assert waits == [2] * len(seen)


def test_rate_limit_gives_up_redacted_and_client_errors_are_not_retried(factory, keyed):
    calls: list[str] = []
    waits: list[float] = []
    status = {"code": 429}

    def handler(req):
        calls.append(req.url.path)
        return httpx.Response(status["code"], text=f"limit for {KEY}")

    run = run_adapter(FirmsAdapter(mock_client(handler), sleep=waits.append), factory, keyed)
    assert run.error and "HTTPStatusError" in run.error and KEY not in run.error
    assert (len(calls), waits) == (3, [2, 4])  # the first request fails the run after 3 tries

    calls.clear(), waits.clear()
    status["code"] = 400
    run = run_adapter(FirmsAdapter(mock_client(handler), sleep=waits.append), factory, keyed)
    assert run.error and (len(calls), waits) == (1, [])
