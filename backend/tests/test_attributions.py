import json

from app.models import Alert, Occurrence
from app.seed.demo import DEMO_FILE, DEMO_LICENCE

DEMO = json.loads(DEMO_FILE.read_text())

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
                )
            )
        s.commit()


def test_demo_mode_credits_only_the_demo_dataset(client):
    body = client.get("/api/v1/attributions?mode=demo").json()
    assert body["mode"] == "demo"
    assert body["sources"] == [
        {
            "source": "demo",
            "url": None,
            "credit": body["sources"][0]["credit"],
            "records": DEMO_ROWS,
            "licences": [{"licence": DEMO_LICENCE, "records": DEMO_ROWS}],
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


def test_attributions_route_is_not_taken_as_a_collection(client):
    assert client.get("/api/v1/attributions/x").status_code == 404
    assert client.get("/api/v1/attributions?mode=everything").status_code == 422
