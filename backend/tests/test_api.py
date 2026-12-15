import json

from app.seed.demo import DEMO_FILE

DEMO = json.loads(DEMO_FILE.read_text())


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "db": "ok"}


def test_bootstrap_demo_matches_static_page_exactly(client):
    """Demo mode must serve exactly the records the static page (frontend/js/data/demo.js) generates."""
    body = client.get("/api/v1/bootstrap?mode=demo").json()
    for key in ["alerts", "restoration", "human_activity", "biodiversity", "evidence"]:
        assert body[key] == DEMO[key], key
    assert [s["name"] for s in body["sources"]] == [s["name"] for s in DEMO["sources"]]
    assert {r["key"] for r in body["regions"]} == {r["key"] for r in DEMO["regions"]}


def test_live_mode_never_returns_demo_rows(client):
    body = client.get("/api/v1/bootstrap?mode=live").json()
    for key in ["alerts", "restoration", "human_activity", "biodiversity", "evidence"]:
        assert body[key] == [], key


def test_filter_by_region(client):
    rows = client.get("/api/v1/alerts?region=AM").json()
    assert rows and all(r["rk"] == "AM" for r in rows)


def test_get_record_and_404s(client):
    first = DEMO["evidence"][0]
    assert client.get(f"/api/v1/evidence/{first['id']}").json() == first
    assert client.get("/api/v1/evidence/nope").status_code == 404
    assert client.get("/api/v1/unknown").status_code == 404


def test_invalid_mode_rejected(client):
    assert client.get("/api/v1/alerts?mode=everything").status_code == 422


def test_seeding_is_idempotent(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    for _ in range(2):  # restart twice against the same database
        with TestClient(create_app(settings)) as c:
            assert len(c.get("/api/v1/alerts").json()) == len(DEMO["alerts"])


def test_frontend_served_at_root(client):
    r = client.get("/")
    assert r.status_code == 200 and "<title>Earth Observatory</title>" in r.text


def test_sources_include_last_run(client):
    sources = client.get("/api/v1/sources").json()
    assert len(sources) == len(DEMO["sources"])
    assert all(s["last_run"] is None for s in sources)
