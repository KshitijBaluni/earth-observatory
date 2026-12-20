import json

from app import imagery
from app.models import Alert, GbifDataset, ImageryAsset, Occurrence
from app.seed.demo import DEMO_FILE, DEMO_LICENCE

DEMO = json.loads(DEMO_FILE.read_text())

DS_A = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
DS_B = "94596968-b143-4622-9b66-01a733bccc33"
DEMO_ROWS = sum(len(DEMO[k]) for k in ["alerts", "restoration", "human_activity", "biodiversity", "evidence"])


def _add_live_rows(client):
    with client.app.state.sessionmaker() as s:
        for i in range(3):
            s.add(
                Alert(
                    id=f"FIRMS-{i}",
                    source="NASA FIRMS",
                    external_id=str(i),
                    licence="NASA open data (no restrictions)",
                    category="Fire",
                    type="Active fire",
                    status="Detected",
                )
            )
        for i, licence in enumerate(["CC BY 4.0", "CC BY 4.0", "CC0 1.0", None]):
            s.add(
                Occurrence(
                    id=f"GBIF-{i}",
                    source="GBIF",
                    external_id=str(i),
                    licence=licence,
                    species="Rhizophora mangle",
                    dataset_key=[DS_A, DS_B, DS_A, None][i],
                )
            )
        s.commit()


def test_demo_mode_credits_only_the_demo_dataset(client):
    body = client.get("/api/v1/attributions?mode=demo").json()
    assert body["mode"] == "demo"
    assert body["sources"] == [
        {
            "source": "demo",
            "kind": "records",
            "url": None,
            "credit": body["sources"][0]["credit"],
            "records": DEMO_ROWS,
            "licences": [{"licence": DEMO_LICENCE, "records": DEMO_ROWS}],
            "datasets": [],
            "datasets_total": 0,
        }
    ]
    assert "demo" in body["sources"][0]["credit"].lower()


def test_live_mode_is_empty_without_ingested_rows(client):
    assert client.get("/api/v1/attributions").json() == {"mode": "live", "sources": []}


def test_live_mode_groups_stored_licences_per_source(client):
    _add_live_rows(client)
    body = client.get("/api/v1/attributions?mode=live").json()
    by_name = {s["source"]: s for s in body["sources"]}
    assert list(by_name) == ["GBIF", "NASA FIRMS"]  # sorted, demo rows never included

    gbif = by_name["GBIF"]
    assert gbif["records"] == 4
    assert gbif["licences"] == [
        {"licence": "CC BY 4.0", "records": 2},
        {"licence": "CC0 1.0", "records": 1},
        {"licence": "Not recorded", "records": 1},  # a missing licence is shown, not hidden
    ]
    assert gbif["credit"].startswith("GBIF.org")
    assert gbif["url"] == next(s["url"] for s in DEMO["sources"] if s["name"] == "GBIF")

    firms = by_name["NASA FIRMS"]
    assert firms["records"] == 3
    assert firms["licences"] == [{"licence": "NASA open data (no restrictions)", "records": 3}]
    assert "NASA FIRMS" in firms["credit"]
    assert firms["datasets"] == [] and firms["datasets_total"] == 0


def test_live_mode_lists_gbif_datasets_most_records_first(client):
    _add_live_rows(client)
    gbif = next(s for s in client.get("/api/v1/attributions").json()["sources"] if s["source"] == "GBIF")
    assert gbif["datasets"] == [
        {"key": DS_A, "title": None, "url": f"https://www.gbif.org/dataset/{DS_A}", "records": 2},
        {"key": DS_B, "title": None, "url": f"https://www.gbif.org/dataset/{DS_B}", "records": 1},
    ]  # a record without a dataset key is counted under its licence but lists no dataset
    assert gbif["datasets_total"] == 2


def test_dataset_titles_are_given_once_looked_up(client):
    _add_live_rows(client)
    with client.app.state.sessionmaker() as s:
        s.add(GbifDataset(key=DS_B, title="Test mangrove survey"))
        s.commit()
    gbif = next(s for s in client.get("/api/v1/attributions").json()["sources"] if s["source"] == "GBIF")
    assert {d["key"]: d["title"] for d in gbif["datasets"]} == {DS_A: None, DS_B: "Test mangrove survey"}
    assert [d["records"] for d in gbif["datasets"]] == [2, 1]  # the join doesn't change the counts


def test_dataset_list_is_capped_but_the_total_is_not(client, monkeypatch):
    from app.api import routes

    monkeypatch.setattr(routes, "DATASET_LIMIT", 1)
    _add_live_rows(client)
    gbif = next(s for s in client.get("/api/v1/attributions").json()["sources"] if s["source"] == "GBIF")
    assert [d["key"] for d in gbif["datasets"]] == [DS_A]
    assert gbif["datasets_total"] == 2


def test_attributions_route_is_not_taken_as_a_collection(client):
    assert client.get("/api/v1/attributions/x").status_code == 404
    assert client.get("/api/v1/attributions?mode=everything").status_code == 422


def _add_images(client, years):
    with client.app.state.sessionmaker() as s:
        for i, year in enumerate(years):
            s.add(
                ImageryAsset(
                    record_id=f"FIRMS-{i}",
                    provider=imagery.PROVIDER,
                    kind="truecolor",
                    period="before",
                    licence=imagery.LICENCE,
                    attribution=imagery.attribution(year),
                    file_path=f"FIRMS-{i}/truecolor-before.png",
                )
            )
        s.commit()


def test_live_mode_credits_cached_copernicus_imagery_with_every_year(client):
    _add_live_rows(client)
    _add_images(client, [2026, 2025, 2026])
    body = client.get("/api/v1/attributions?mode=live").json()
    assert [s["source"] for s in body["sources"]] == ["GBIF", "NASA FIRMS", imagery.PROVIDER]
    cdse = body["sources"][-1]
    assert cdse == {
        "source": imagery.PROVIDER,
        "kind": "imagery",
        "url": imagery.PROVIDER_URL,
        "credit": "Contains modified Copernicus Sentinel data 2025, 2026",
        "records": 3,
        "licences": [{"licence": imagery.LICENCE, "records": 3}],
    }
    assert {s["kind"] for s in body["sources"][:-1]} == {"records"}


def test_imagery_is_never_credited_in_demo_mode(client):
    _add_images(client, [2026])
    body = client.get("/api/v1/attributions?mode=demo").json()
    assert [s["source"] for s in body["sources"]] == ["demo"]


def test_live_mode_without_images_has_no_imagery_credit(client):
    _add_live_rows(client)
    body = client.get("/api/v1/attributions?mode=live").json()
    assert all(s["kind"] == "records" for s in body["sources"])


def test_combined_attribution_keeps_lines_it_cannot_merge():
    lines = {imagery.attribution(2026), imagery.attribution(2024), "Other credit"}
    assert (
        imagery.combined_attribution(lines)
        == "Contains modified Copernicus Sentinel data 2024, 2026; Other credit"
    )
    assert imagery.combined_attribution(set()) is None
