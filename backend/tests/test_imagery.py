"""Imagery endpoint and CDSE client. The CDSE API is mocked; tests never call it."""

import json
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import imagery
from app.imagery import CdseClient
from app.main import create_app
from app.models import Alert, ImageryAsset

CLIENT_ID = "test-client-id"
SECRET = "test-secret-0123456789"


def no_wait(seconds: float) -> None:
    """Injected as the retry sleep, so retried requests don't slow the tests down."""


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
LIVE_ID = "FIRMS-test-1"


@pytest.fixture
def keyed(settings, tmp_path):
    return settings.model_copy(
        update={
            "cdse_client_id": CLIENT_ID,
            "cdse_client_secret": SECRET,
            "imagery_dir": tmp_path / "imagery",
        }
    )


CATALOG = "/api/v1/catalog/1.0.0/search"


def feature(scene_id: str, when: str, cloud: float | None) -> dict:
    props = {"datetime": when}
    if cloud is not None:
        props["eo:cloud_cover"] = cloud
    return {"type": "Feature", "id": scene_id, "properties": props}


SCENE = feature("S2A_MSIL2A_20260601T143731_N0511_R096_T20MQB_20260601T201043", "2026-06-01T14:47:12Z", 3.2)


class FakeCdse:
    """Mock CDSE: token endpoint, Catalog search and Process API. Records every request."""

    def __init__(self, process_status=200, content=PNG, scenes=None, catalog_status=200):
        self.requests: list[httpx.Request] = []
        self.process_status = process_status
        self.content = content
        self.scenes = [SCENE] if scenes is None else scenes
        self.catalog_status = catalog_status

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requests.append(req)
        if req.url.path.endswith("/openid-connect/token"):
            return httpx.Response(200, json={"access_token": "tok-1", "expires_in": 600})
        if req.url.path == CATALOG:
            assert req.headers["Authorization"] == "Bearer tok-1"
            if self.catalog_status != 200:
                return httpx.Response(self.catalog_status, text=f"error {SECRET}")
            return httpx.Response(
                200, json={"type": "FeatureCollection", "features": self.scenes, "context": {"limit": 100}}
            )
        assert req.url.path == "/api/v1/process"
        assert req.headers["Authorization"] == "Bearer tok-1"
        return httpx.Response(self.process_status, content=self.content)

    @property
    def renders(self) -> list[dict]:
        return [json.loads(r.content) for r in self.requests if r.url.path == "/api/v1/process"]

    @property
    def searches(self) -> list[dict]:
        return [json.loads(r.content) for r in self.requests if r.url.path == CATALOG]


def make_client(settings, fake: FakeCdse) -> TestClient:
    app = create_app(settings)
    app.state.cdse = CdseClient(settings, httpx.Client(transport=httpx.MockTransport(fake)), sleep=no_wait)
    return TestClient(app)


def add_live_alert(c: TestClient, observed_on: date | None = None) -> None:
    with c.app.state.sessionmaker() as s:
        s.add(
            Alert(
                id=LIVE_ID,
                external_id="t1",
                source="NASA FIRMS",
                licence="x",
                category="Fire event",
                type="t",
                status="Detected",
                lat=-3.1,
                lon=-60.0,
                observed_on=observed_on or date.today() - timedelta(days=10),
                is_demo=False,
            )
        )
        s.commit()


def test_index_lists_four_images_with_windows_and_attribution(settings):
    with make_client(settings, FakeCdse()) as c:
        add_live_alert(c, date(2026, 6, 15))
        body = c.get(f"/api/v1/imagery/{LIVE_ID}").json()
    assert body["configured"] is False
    assert body["attribution"] == "Contains modified Copernicus Sentinel data 2026"
    assert {(i["kind"], i["period"]) for i in body["images"]} == {
        ("truecolor", "before"),
        ("truecolor", "after"),
        ("ndvi", "before"),
        ("ndvi", "after"),
    }
    before = next(i for i in body["images"] if i["period"] == "before")
    assert before["window"] == {"from": "2026-04-16", "to": "2026-06-14"}
    assert not any(i["cached"] for i in body["images"])


def test_demo_and_unknown_alerts_get_no_imagery(keyed):
    with make_client(keyed, FakeCdse()) as c:
        demo_id = c.get("/api/v1/alerts?mode=demo").json()[0]["id"]
        assert c.get(f"/api/v1/imagery/{demo_id}").status_code == 404
        assert c.get(f"/api/v1/imagery/{demo_id}/truecolor/after.png").status_code == 404
        assert c.get("/api/v1/imagery/nope/truecolor/after.png").status_code == 404


def test_unconfigured_returns_503_without_calling_cdse(settings):
    fake = FakeCdse()
    with make_client(settings, fake) as c:
        add_live_alert(c)
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png")
    assert r.status_code == 503 and not fake.requests


def test_bad_kind_or_period_is_rejected(keyed):
    with make_client(keyed, FakeCdse()) as c:
        add_live_alert(c)
        assert c.get(f"/api/v1/imagery/{LIVE_ID}/infrared/after.png").status_code == 422
        assert c.get(f"/api/v1/imagery/{LIVE_ID}/ndvi/during.png").status_code == 422


def test_first_request_renders_then_serves_from_cache(keyed):
    fake = FakeCdse()
    with make_client(keyed, fake) as c:
        add_live_alert(c, date(2026, 6, 15))
        r1 = c.get(f"/api/v1/imagery/{LIVE_ID}/ndvi/before.png")
        r2 = c.get(f"/api/v1/imagery/{LIVE_ID}/ndvi/before.png")
        index = c.get(f"/api/v1/imagery/{LIVE_ID}").json()
        with c.app.state.sessionmaker() as s:
            asset = s.scalar(select(ImageryAsset))
    assert r1.status_code == r2.status_code == 200
    assert r1.content == r2.content == PNG
    assert r1.headers["content-type"] == "image/png"
    assert r1.headers["x-attribution"] == "Contains modified Copernicus Sentinel data 2026"
    assert len(fake.renders) == 1  # second request came from the cache
    body = fake.renders[0]
    assert body["input"]["data"][0]["type"] == "sentinel-2-l2a"
    assert body["input"]["data"][0]["dataFilter"]["timeRange"] == {
        "from": "2026-04-16T00:00:00Z",
        "to": "2026-06-14T23:59:59Z",
    }
    assert body["input"]["data"][0]["dataFilter"]["mosaickingOrder"] == "leastCC"
    w, s_, e, n = body["input"]["bounds"]["bbox"]
    assert w < -60.0 < e and s_ < -3.1 < n
    assert "B08" in body["evalscript"]
    assert (asset.kind, asset.period, asset.provider) == ("ndvi", "before", "Copernicus Data Space")
    assert asset.licence and asset.attribution and asset.window_to == date(2026, 6, 14)
    assert (keyed.imagery_dir / asset.file_path).read_bytes() == PNG
    assert next(i for i in index["images"] if i["kind"] == "ndvi" and i["period"] == "before")["cached"]


def test_token_is_reused_across_renders(keyed):
    fake = FakeCdse()
    with make_client(keyed, fake) as c:
        add_live_alert(c)
        for kind in ("truecolor", "ndvi"):
            assert c.get(f"/api/v1/imagery/{LIVE_ID}/{kind}/after.png").status_code == 200
    tokens = [r for r in fake.requests if r.url.path.endswith("/token")]
    assert len(tokens) == 1
    form = dict(x.split("=", 1) for x in tokens[0].content.decode().split("&"))
    assert form["grant_type"] == "client_credentials" and form["client_id"] == CLIENT_ID


def test_after_window_never_goes_past_today():
    today = date(2026, 12, 16)
    assert imagery.window(date(2026, 12, 10), "after", today) == (date(2026, 12, 10), today)
    assert imagery.window(date(2026, 1, 1), "after", today) == (date(2026, 1, 1), date(2026, 1, 31))
    assert imagery.window(today, "after", today) == (today, today)


def test_daily_limit_stops_new_renders(keyed):
    limited = keyed.model_copy(update={"imagery_daily_limit": 1})
    fake = FakeCdse()
    with make_client(limited, fake) as c:
        add_live_alert(c)
        assert c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png").status_code == 200
        assert c.get(f"/api/v1/imagery/{LIVE_ID}/ndvi/after.png").status_code == 429
        assert c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png").status_code == 200  # cached
    assert len(fake.renders) == 1


@pytest.mark.parametrize("status,content", [(500, b"oops"), (200, b"<html>not an image</html>")])
def test_provider_failure_is_502_and_nothing_cached(keyed, status, content, caplog):
    fake = FakeCdse(process_status=status, content=content)
    with make_client(keyed, fake) as c:
        add_live_alert(c)
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png")
        with c.app.state.sessionmaker() as s:
            assert s.scalar(select(ImageryAsset)) is None
    assert r.status_code == 502
    assert SECRET not in r.text and SECRET not in caplog.text


def test_token_failure_does_not_leak_the_secret(keyed, caplog):
    def handler(req):
        return httpx.Response(401, text=f"invalid client secret {SECRET}")

    app = create_app(keyed)
    app.state.cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=no_wait)
    with TestClient(app) as c:
        add_live_alert(c)
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png")
    assert r.status_code == 502
    assert SECRET not in r.text and SECRET not in caplog.text


def test_expired_token_is_refreshed_once(keyed):
    calls = {"token": 0, "process": 0}

    def handler(req):
        if req.url.path.endswith("/token"):
            calls["token"] += 1
            return httpx.Response(200, json={"access_token": f"tok-{calls['token']}", "expires_in": 600})
        calls["process"] += 1
        if req.headers["Authorization"] == "Bearer tok-1":
            return httpx.Response(401)
        return httpx.Response(200, content=PNG)

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=no_wait)
    assert cdse.render({}) == PNG
    assert calls == {"token": 2, "process": 2}


def test_file_path_is_sanitised(keyed):
    for record_id in ("../../etc/passwd", "..", "."):
        p = imagery.file_path(keyed, record_id, "ndvi", "after")
        assert p.parent.parent == keyed.imagery_dir and p.parent.name not in ("..", ".")


def test_scene_metadata_is_stored_and_listed(keyed):
    fake = FakeCdse()
    with make_client(keyed, fake) as c:
        add_live_alert(c, date(2026, 6, 15))
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/before.png")
        index = c.get(f"/api/v1/imagery/{LIVE_ID}").json()
        with c.app.state.sessionmaker() as s:
            asset = s.scalar(select(ImageryAsset))
    assert r.status_code == 200
    search = fake.searches[0]
    assert search["collections"] == ["sentinel-2-l2a"]
    assert search["datetime"] == "2026-04-16T00:00:00Z/2026-06-14T23:59:59Z"
    assert search["filter"] == "eo:cloud_cover <= 60" and search["filter-lang"] == "cql2-text"
    assert search["bbox"] == fake.renders[0]["input"]["bounds"]["bbox"]
    assert asset.scene_id == SCENE["id"] and asset.cloud_pct == 3.2
    assert asset.captured_at.replace(tzinfo=None) == datetime(2026, 6, 1, 14, 47, 12)
    listed = next(i for i in index["images"] if i["kind"] == "truecolor" and i["period"] == "before")
    assert listed["scene"] == {
        "id": SCENE["id"],
        "captured_at": "2026-06-01T14:47:12+00:00",
        "cloud_pct": 3.2,
    }
    assert all(i["scene"] is None for i in index["images"] if i is not listed)


def test_ndvi_reuses_the_true_colour_scene_lookup(keyed):
    fake = FakeCdse()
    with make_client(keyed, fake) as c:
        add_live_alert(c)
        for kind in ("truecolor", "ndvi"):
            assert c.get(f"/api/v1/imagery/{LIVE_ID}/{kind}/before.png").status_code == 200
        with c.app.state.sessionmaker() as s:
            ids = {a.scene_id for a in s.scalars(select(ImageryAsset))}
    assert len(fake.searches) == 1 and len(fake.renders) == 2
    assert ids == {SCENE["id"]}


def test_no_scene_in_window_is_404_without_a_render(keyed):
    fake = FakeCdse(scenes=[])
    with make_client(keyed, fake) as c:
        add_live_alert(c)
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png")
        with c.app.state.sessionmaker() as s:
            assert s.scalar(select(ImageryAsset)) is None
    assert r.status_code == 404 and "No Sentinel-2 scene" in r.json()["detail"]
    assert not fake.renders


def test_catalog_failure_still_renders_without_metadata(keyed, caplog):
    fake = FakeCdse(catalog_status=500)
    with make_client(keyed, fake) as c:
        add_live_alert(c)
        r = c.get(f"/api/v1/imagery/{LIVE_ID}/truecolor/after.png")
        with c.app.state.sessionmaker() as s:
            asset = s.scalar(select(ImageryAsset))
    assert r.status_code == 200 and len(fake.renders) == 1
    assert asset.scene_id is None and asset.captured_at is None and asset.cloud_pct is None
    assert "Scene search failed" in caplog.text and SECRET not in caplog.text


def test_pick_scene_least_cloud_then_most_recent():
    features = [
        feature("a", "2026-06-01T10:00:00Z", 12.0),
        feature("b", "2026-06-03T10:00:00Z", 4.0),
        feature("c", "2026-06-09T10:00:00Z", 4.0),
        feature("d", "2026-06-11T10:00:00Z", None),
        {"id": "no-date", "properties": {"eo:cloud_cover": 0}},
        {"properties": {"datetime": "2026-06-12T10:00:00Z", "eo:cloud_cover": 0}},
    ]
    scene = imagery.pick_scene(features)
    assert scene.scene_id == "c" and scene.cloud_pct == 4.0
    assert scene.captured_at == datetime(2026, 6, 9, 10, tzinfo=UTC)
    assert imagery.pick_scene([feature("d", "2026-06-11T10:00:00Z", None)]).scene_id == "d"
    assert imagery.pick_scene([]) is None


def test_catalog_search_follows_next_pages(keyed):
    pages = {
        None: {"features": [feature("p1", "2026-06-01T10:00:00Z", 30.0)], "context": {"next": 1}},
        1: {"features": [feature("p2", "2026-06-05T10:00:00Z", 2.0)], "context": {"next": 2}},
        2: {"features": [], "context": {"next": 3}},
    }
    bodies = []

    def handler(req):
        if req.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 600})
        body = json.loads(req.content)
        bodies.append(body)
        return httpx.Response(200, json=pages[body.get("next")])

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=no_wait)
    features = cdse.search_scenes(imagery.catalog_body([0, 0, 1, 1], date(2026, 6, 1), date(2026, 6, 30)))
    assert [f["id"] for f in features] == ["p1", "p2"]
    assert [b.get("next") for b in bodies] == [None, 1, 2]  # stops on an empty page
    assert all(b["limit"] == 100 for b in bodies)


def test_catalog_search_stops_after_max_pages(keyed):
    calls = []

    def handler(req):
        if req.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 600})
        calls.append(1)
        n = len(calls)
        return httpx.Response(
            200, json={"features": [feature(f"s{n}", "2026-06-01T10:00:00Z", 5.0)], "context": {"next": n}}
        )

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=no_wait)
    assert len(cdse.search_scenes({"limit": 100})) == imagery.CATALOG_MAX_PAGES
    assert len(calls) == imagery.CATALOG_MAX_PAGES


def test_catalog_bad_json_is_an_imagery_error(keyed):
    def handler(req):
        if req.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 600})
        return httpx.Response(200, text="<html>maintenance</html>")

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=no_wait)
    with pytest.raises(imagery.ImageryError):
        cdse.search_scenes({})


def test_process_retries_5xx_then_renders(keyed):
    statuses = iter([503, 200])
    waits: list[float] = []

    def handler(req):
        if req.url.path.endswith("/openid-connect/token"):
            return httpx.Response(200, json={"access_token": "tok-1", "expires_in": 600})
        return httpx.Response(next(statuses), content=PNG)

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=waits.append)
    assert cdse.render({}) == PNG
    assert waits == [2]


def test_rate_limit_gives_up_after_three_tries_and_client_errors_are_not_retried(keyed):
    calls = {"process": 0}
    waits: list[float] = []
    status = {"code": 429}

    def handler(req):
        if req.url.path.endswith("/openid-connect/token"):
            return httpx.Response(200, json={"access_token": "tok-1", "expires_in": 600})
        calls["process"] += 1
        return httpx.Response(status["code"], text=f"error {SECRET}")

    cdse = CdseClient(keyed, httpx.Client(transport=httpx.MockTransport(handler)), sleep=waits.append)
    with pytest.raises(imagery.ImageryError, match="HTTP 429") as err:
        cdse.render({})
    assert (calls["process"], waits) == (3, [2, 4])
    assert SECRET not in str(err.value)

    calls["process"], status["code"] = 0, 400
    waits.clear()
    with pytest.raises(imagery.ImageryError, match="HTTP 400"):
        cdse.render({})
    assert (calls["process"], waits) == (1, [])
