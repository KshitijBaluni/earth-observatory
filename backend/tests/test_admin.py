import pytest
from fastapi.testclient import TestClient

from app.main import create_app

TOKEN = "test-admin-token-123"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class FakeAdapter:
    name = "NASA FIRMS"
    licence = attribution = "test"
    interval_minutes = 180

    def __init__(self, fail=False, enabled=True):
        self.fail, self._enabled, self.calls = fail, enabled, 0

    def enabled(self, settings):
        return self._enabled

    def run(self, session, settings):
        self.calls += 1
        if self.fail:
            raise RuntimeError(f"upstream down, token was {TOKEN}")
        return 7


@pytest.fixture
def make_client(settings):
    opened = []

    def make(adapter=None, token=TOKEN):
        app = create_app(settings.model_copy(update={"admin_token": token}))
        client = TestClient(app)
        client.__enter__()
        opened.append(client)
        app.state.adapters = [adapter or FakeAdapter()]
        return client

    yield make
    for client in opened:
        client.__exit__(None, None, None)


def firms(client):
    return next(s for s in client.get("/api/v1/sources").json() if s["name"] == "NASA FIRMS")


def test_disabled_without_token(make_client):
    assert make_client(token="").post("/api/v1/admin/ingest/NASA FIRMS", headers=AUTH).status_code == 503


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": TOKEN}])
def test_rejects_missing_or_wrong_token(make_client, headers):
    assert make_client().post("/api/v1/admin/ingest/NASA FIRMS", headers=headers).status_code == 401


def test_runs_source_and_status_shows_last_run(make_client):
    adapter = FakeAdapter()
    c = make_client(adapter)
    r = c.post("/api/v1/admin/ingest/NASA FIRMS", headers=AUTH)
    assert r.status_code == 202 and r.json() == {"source": "NASA FIRMS", "status": "started"}
    assert adapter.calls == 1  # TestClient runs background tasks before returning
    s = firms(c)
    assert s["configured"] is True and s["interval_minutes"] == 180
    run = s["last_run"]
    assert run["rows_added"] == 7 and run["error"] is None
    assert run["started_at"].endswith("+00:00") and run["finished_at"].endswith("+00:00")


def test_failure_is_recorded_without_the_token(make_client):
    c = make_client(FakeAdapter(fail=True))
    c.post("/api/v1/admin/ingest/NASA FIRMS", headers=AUTH)
    err = firms(c)["last_run"]["error"]
    assert "upstream down" in err and TOKEN not in err


def test_unknown_and_unconfigured_sources(make_client):
    assert make_client().post("/api/v1/admin/ingest/Nope", headers=AUTH).status_code == 404
    c = make_client(FakeAdapter(enabled=False))
    assert c.post("/api/v1/admin/ingest/NASA FIRMS", headers=AUTH).status_code == 409
    assert firms(c)["configured"] is False


def test_refuses_while_a_run_is_in_progress(make_client):
    from app.models import SourceRun

    adapter = FakeAdapter()
    c = make_client(adapter)
    with c.app.state.sessionmaker() as s:
        s.add(SourceRun(source="NASA FIRMS"))  # started, not finished
        s.commit()
    r = c.post("/api/v1/admin/ingest/NASA FIRMS", headers=AUTH)
    assert r.status_code == 409 and "already running" in r.json()["detail"]
    assert adapter.calls == 0


def test_sources_without_adapter_report_none(client):
    s = next(s for s in client.get("/api/v1/sources").json() if s["name"] == "IUCN Red List")
    assert s["configured"] is None and s["last_run"] is None
