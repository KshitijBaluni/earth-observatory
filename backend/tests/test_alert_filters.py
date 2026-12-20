"""Alert filters on /api/v1/alerts: category, since, bbox (combined with mode, region, limit, offset)."""

import json
from datetime import UTC, date, datetime

import pytest

from app.models import Alert
from app.seed.demo import DEMO_FILE

DEMO = json.loads(DEMO_FILE.read_text())["alerts"]


def ids(rows):
    return [r["id"] for r in rows]


def get(client, query):
    r = client.get(f"/api/v1/alerts?{query}")
    assert r.status_code == 200, r.text
    return r.json()


def test_category_single_and_several(client):
    rows = get(client, "category=Fire event")
    assert rows and ids(rows) == [a["id"] for a in DEMO if a["cat"] == "Fire event"]
    rows = get(client, "category=Fire event, Flood event")
    want = {"Fire event", "Flood event"}
    assert ids(rows) == [a["id"] for a in DEMO if a["cat"] in want]
    assert get(client, "category=No such category") == []


def test_since_is_inclusive(client):
    day = sorted(a["date"] for a in DEMO)[len(DEMO) // 2]
    rows = get(client, f"since={day}")
    assert ids(rows) == [a["id"] for a in DEMO if a["date"] >= day]
    assert day in {r["date"] for r in rows}


def test_bbox(client):
    first = DEMO[0]
    box = f"{first['lon'] - 0.5},{first['lat'] - 0.5},{first['lon'] + 0.5},{first['lat'] + 0.5}"
    rows = get(client, f"bbox={box}")
    assert first["id"] in ids(rows)
    assert all(abs(r["lat"] - first["lat"]) <= 0.5 and abs(r["lon"] - first["lon"]) <= 0.5 for r in rows)
    assert len(get(client, "bbox=-180,-90,180,90")) == len(DEMO)


def test_filters_combine_with_region_and_paging(client):
    region = DEMO[0]["rk"]
    cat = DEMO[0]["cat"]
    rows = get(client, f"region={region}&category={cat}&since=2000-01-01&bbox=-180,-90,180,90")
    want = [a["id"] for a in DEMO if a["rk"] == region and a["cat"] == cat]
    assert ids(rows) == want
    all_rows = get(client, "since=2000-01-01")
    assert ids(get(client, "since=2000-01-01&limit=2&offset=1")) == ids(all_rows)[1:3]


def _live_alert(session, ext, lat, lon, observed_on, category="Fire event"):
    session.add(
        Alert(
            id=f"LIVE-{ext}",
            external_id=ext,
            source="NASA FIRMS",
            licence="NASA open data",
            attribution="NASA FIRMS",
            is_demo=False,
            category=category,
            type="Active fire",
            status="Detected",
            lat=lat,
            lon=lon,
            observed_on=observed_on,
            fetched_at=datetime.now(UTC),
        )
    )


@pytest.fixture
def live_client(client):
    with client.app.state.sessionmaker() as s:
        _live_alert(s, "a", -17.0, 179.5, date(2026, 12, 1))  # east of the antimeridian
        _live_alert(s, "b", -17.0, -179.5, date(2026, 12, 10))  # west of it
        _live_alert(s, "c", 10.0, 20.0, date(2026, 12, 15), category="Flood event")
        _live_alert(s, "d", None, None, None)  # no position or date: never matches bbox or since
        s.commit()
    return client


def test_live_filters_never_return_demo_rows(live_client):
    rows = get(live_client, "mode=live&since=2000-01-01")
    assert ids(rows) == ["LIVE-a", "LIVE-b", "LIVE-c"]
    assert ids(get(live_client, "mode=live&category=Flood event")) == ["LIVE-c"]
    assert all(not r["id"].startswith("LIVE-") for r in get(live_client, "mode=demo&category=Fire event"))


def test_bbox_across_antimeridian_and_rows_without_position(live_client):
    assert ids(get(live_client, "mode=live&bbox=179,-18,-179,-16")) == ["LIVE-a", "LIVE-b"]
    assert ids(get(live_client, "mode=live&bbox=0,0,30,30")) == ["LIVE-c"]
    assert ids(get(live_client, "mode=live&since=2026-12-10")) == ["LIVE-b", "LIVE-c"]


@pytest.mark.parametrize(
    "query",
    [
        "bbox=1,2,3",
        "bbox=1,2,3,4,5",
        "bbox=a,b,c,d",
        "bbox=",
        "bbox=-181,0,10,10",
        "bbox=0,0,181,10",
        "bbox=0,-91,10,10",
        "bbox=0,0,10,91",
        "bbox=0,20,10,10",
        "bbox=nan,0,10,10",
        "bbox=0,0,inf,10",
        "since=yesterday",
        "since=2026-13-01",
        "category=",
        "category=,,",
    ],
)
def test_invalid_input_is_422(client, query):
    assert client.get(f"/api/v1/alerts?{query}").status_code == 422


@pytest.mark.parametrize("collection", ["restoration", "human-activity", "biodiversity", "evidence"])
def test_alert_filters_rejected_on_other_collections(client, collection):
    assert client.get(f"/api/v1/{collection}?category=Fire event").status_code == 422
    assert client.get(f"/api/v1/{collection}?since=2026-01-01").status_code == 422
    assert client.get(f"/api/v1/{collection}?bbox=0,0,1,1").status_code == 422
    assert client.get(f"/api/v1/{collection}").status_code == 200
