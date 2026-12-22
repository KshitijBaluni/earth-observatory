import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import make_engine, make_sessionmaker, migrate
from app.main import create_app
from app.models import DataSource, GbifDataset, Occurrence
from app.seed.demo import seed_demo
from app.sources import gbif
from app.sources.gbif import GbifAdapter, GbifError, dataset_key, dataset_title

SAMPLE = json.loads((Path(__file__).parent / "fixtures" / "gbif_occurrences_sample.json").read_text())
EMPTY = {"offset": 0, "limit": 300, "endOfRecords": True, "count": 0, "results": []}
VALID = [r for r in SAMPLE["results"] if r["species"] and "by-nc" not in r["license"]]
TODAY = date(2026, 12, 15)
DATASETS = sorted({r["datasetKey"] for r in VALID})
DATASET_PATH = "/v1/dataset/"


def title_of(key: str) -> str:
    return f"Test dataset {key[:8]}"


def is_dataset(request: httpx.Request) -> bool:
    return request.url.path.startswith(DATASET_PATH)


def dataset_response(request: httpx.Request) -> httpx.Response:
    assert not request.url.query  # a plain registry lookup, no key or parameters
    key = request.url.path.removeprefix(DATASET_PATH)
    return httpx.Response(200, json={"key": key, "title": f"  {title_of(key)}\n", "citation": {"text": "x"}})


@pytest.fixture
def factory(settings):
    migrate(settings.database_url)
    f = make_sessionmaker(make_engine(settings.database_url))
    with f() as s:
        seed_demo(s)
    return f


def amazon_only(request: httpx.Request) -> httpx.Response:
    if is_dataset(request):
        return dataset_response(request)
    q = parse_qs(request.url.query.decode())
    assert set(q["license"]) == {"CC0_1_0", "CC_BY_4_0"}  # never asks for non-commercial data
    assert q["eventDate"][0] in {f"{a},{b}" for a, b in GbifAdapter(today=TODAY).windows()}
    return httpx.Response(200, json=SAMPLE if "-65.0 -8.0" in q["geometry"][0] else EMPTY)


def adapter(handler=amazon_only, sleep=lambda s: None):
    return GbifAdapter(httpx.Client(transport=httpx.MockTransport(handler)), today=TODAY, sleep=sleep)


def test_ingest_keeps_only_commercial_licences_and_named_species(factory, settings):
    with factory() as s:
        n = adapter().run(s, settings)
        rows = s.scalars(select(Occurrence).where(Occurrence.source == "GBIF")).all()
        assert n == len(rows) == len(VALID)
        assert {r.licence for r in rows} <= {"CC0 1.0", "CC BY 4.0"}
        assert all(r.iucn_status is None for r in rows)  # IUCN categories are not stored
        assert all(r.invasive is None for r in rows)  # unknown, not "No"
        assert all(r.region_key == "AM" and not r.is_demo for r in rows)
        assert all("via GBIF.org" in r.attribution for r in rows)
        by_id = {r.external_id: r.dataset_key for r in rows}
        assert by_id == {str(r["key"]): r["datasetKey"] for r in VALID}  # kept for dataset credits
        assert s.get(DataSource, "GBIF").state == "Connected"


def test_rerun_is_idempotent(factory, settings):
    with factory() as s:
        adapter().run(s, settings)
        adapter().run(s, settings)
        assert len(s.scalars(select(Occurrence).where(Occurrence.source == "GBIF")).all()) == len(VALID)


def test_windows_newest_first_cover_30_days():
    w = GbifAdapter(today=TODAY).windows()
    assert w[0] == (date(2026, 12, 9), TODAY)
    assert w[-1][0] == date(2026, 11, 15)
    assert all(later[0] > earlier[1] for later, earlier in zip(w, w[1:], strict=False))


def test_request_budget_per_region(factory, settings):
    calls = []

    def never_ends(request):
        if is_dataset(request):
            return dataset_response(request)
        calls.append(request)
        return httpx.Response(200, json={**SAMPLE, "endOfRecords": False})

    with factory() as s:
        adapter(never_ends).run(s, settings)
    assert len(calls) == 6 * 5  # MAX_REQUESTS per region, 5 regions


def test_live_species_reach_the_ui_and_demo_is_untouched(factory, settings):
    with factory() as s:
        adapter().run(s, settings)
        s.query(Occurrence).filter(Occurrence.source == "GBIF").update({"observed_on": date.today()})
        s.commit()
    with TestClient(create_app(settings)) as c:
        live = c.get("/api/v1/bootstrap?mode=live").json()["biodiversity"]
        demo = c.get("/api/v1/bootstrap?mode=demo").json()["biodiversity"]
    assert len(live) == len(VALID) and all(r["id"].startswith("GBIF-") for r in live)
    assert {r["licence"] for r in live} <= {"CC0 1.0", "CC BY 4.0"}
    assert demo and not any(r["id"].startswith("GBIF-") for r in demo)


def test_retries_then_reports_http_errors(factory, settings):
    from app.jobs.scheduler import run_adapter

    calls = []

    def down(request):
        calls.append(request)
        return httpx.Response(503)

    waits = []
    run = run_adapter(adapter(down, sleep=waits.append), factory, settings)
    assert run.error == "GbifError: GBIF request failed: HTTP 503"
    assert len(calls) == 3  # first try + 2 retries, then the run stops
    assert waits == [2, 4]


def test_rate_limit_is_retried_but_client_errors_are_not(factory, settings):
    calls = []

    def limited(request):
        calls.append(request)
        return httpx.Response(429) if len(calls) == 1 else httpx.Response(400)

    with factory() as s, pytest.raises(GbifError, match="HTTP 400"):
        adapter(limited).run(s, settings)
    assert len(calls) == 2  # 429 retried once, 400 not retried


def test_transient_error_recovers(factory, settings):
    calls = []

    def flaky(request):
        calls.append(request)
        return httpx.Response(503) if len(calls) == 1 else amazon_only(request)

    with factory() as s:
        assert adapter(flaky).run(s, settings) == len(VALID)


def test_dataset_key_must_be_a_uuid():
    key = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
    assert dataset_key(key) == key
    assert dataset_key(key.upper()) == key
    assert dataset_key(None) is None
    assert dataset_key("") is None
    assert dataset_key("javascript:alert(1)") is None  # never linked from the panel


def test_dataset_titles_are_looked_up_once_per_key(factory, settings):
    lookups = []

    def handler(request):
        if is_dataset(request):
            lookups.append(request.url.path)
        return amazon_only(request)

    with factory() as s:
        adapter(handler).run(s, settings)
        assert sorted(lookups) == [DATASET_PATH + k for k in DATASETS]
        titles = {d.key: d.title for d in s.scalars(select(GbifDataset))}
        assert titles == {k: title_of(k) for k in DATASETS}  # trimmed to one line; citation not stored
        lookups.clear()
        adapter(handler).run(s, settings)
        assert lookups == []  # known datasets are not looked up again


def test_failed_title_lookup_never_fails_the_ingest(factory, settings):
    broken = DATASETS[0]

    def handler(request):
        if request.url.path == DATASET_PATH + broken:
            return httpx.Response(404)
        return amazon_only(request)

    with factory() as s:
        assert adapter(handler).run(s, settings) == len(VALID)  # occurrences still stored
        assert {d.key for d in s.scalars(select(GbifDataset))} == set(DATASETS[1:])
        adapter().run(s, settings)  # retried on the next run
        assert s.get(GbifDataset, broken).title == title_of(broken)


@pytest.mark.parametrize("body", [[], {"title": None}, {"title": 42}, {"title": "   "}, {}])
def test_unusable_title_is_not_stored(factory, settings, body):
    def handler(request):
        return httpx.Response(200, json=body) if is_dataset(request) else amazon_only(request)

    with factory() as s:
        assert adapter(handler).run(s, settings) == len(VALID)
        assert s.scalars(select(GbifDataset)).all() == []


def test_title_lookups_are_capped_per_run(factory, settings, monkeypatch):
    monkeypatch.setattr(gbif, "TITLE_LIMIT", 1)
    with factory() as s:
        adapter().run(s, settings)
        assert len(s.scalars(select(GbifDataset)).all()) == 1
        adapter().run(s, settings)
        assert len(s.scalars(select(GbifDataset)).all()) == 2  # the rest follow on later runs


def test_dataset_title_is_one_line_and_fits_the_column():
    assert dataset_title("  Mangrove\n  survey\t2026 ") == "Mangrove survey 2026"
    assert dataset_title(None) is None and dataset_title("") is None and dataset_title(7) is None
    long = dataset_title("x" * 400)
    assert len(long) == 300 and long.endswith("…")
