"""GBIF species occurrences for the five pilot regions.

API:      GET https://api.gbif.org/v1/occurrence/search (no key). Max 300 per page.
          Results come oldest first, so each run walks 7-day windows from newest to oldest
          until a region has MAX_RECORDS records or used MAX_REQUESTS requests. Daily.
Licence:  per record. Only CC0 1.0 and CC BY 4.0 are requested and stored; CC BY-NC is never stored
          (filtered in the query and checked again here). CC BY requires crediting the rights holder,
          so it is kept in `attribution`. Cite GBIF.org as the access point. The record's `datasetKey` is
          stored in `dataset_key` so the attributions panel can list and link every dataset in use
          (gbif.org/dataset/{key} carries each dataset's own citation).
Titles:   GET https://api.gbif.org/v1/dataset/{key} (GBIF registry, no key) for each stored dataset key
          with no title yet, most records first, at most TITLE_LIMIT per run, so the panel can name
          datasets instead of showing UUIDs. Only `title` is kept: the citation text names the dataset's
          authors (personal data), and its GBIF.org page shows it anyway. A failed lookup is skipped and
          retried on the next run; it never fails the occurrence ingest.
Left out: `iucnRedListCategory` (IUCN Red List terms rule out commercial use) and observer names
          (`recordedBy`, `identifiedBy`), to avoid storing personal data.

A record says a species was reported at a place and time. It is not a population or habitat assessment.
"""

import logging
import time
import uuid
from datetime import UTC, date, datetime, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from tenacity import Retrying, retry_if_result, stop_after_attempt, wait_incrementing

from app.config import Settings
from app.models import DataSource, GbifDataset, Occurrence, Region
from app.regions import PILOT_BBOX
from app.sources.base import http_client

log = logging.getLogger(__name__)

URL = "https://api.gbif.org/v1/occurrence/search"
DATASET_URL = "https://api.gbif.org/v1/dataset/"
TITLE_LIMIT = 50  # dataset title lookups per run; the rest wait for the next run
TITLE_MAX = 300
PAGE = 300
MAX_RECORDS = 600  # per region per run
MAX_REQUESTS = 6  # per region per run
WINDOW_DAYS = 30  # GBIF data often arrives days or weeks after observation
STEP_DAYS = 7
LICENCES = {
    "http://creativecommons.org/publicdomain/zero/1.0/legalcode": "CC0 1.0",
    "http://creativecommons.org/licenses/by/4.0/legalcode": "CC BY 4.0",
}
BASIS = {
    "HUMAN_OBSERVATION": "Observed",
    "MACHINE_OBSERVATION": "Machine observation",
    "PRESERVED_SPECIMEN": "Specimen",
    "MATERIAL_SAMPLE": "Material sample",
    "LIVING_SPECIMEN": "Living specimen",
    "OCCURRENCE": "Occurrence",
}
INTRODUCED = {"INTRODUCED", "INVASIVE", "NATURALISED", "MANAGED"}


class GbifError(RuntimeError):
    pass


def retryable(resp: httpx.Response) -> bool:
    return resp.status_code == 429 or resp.status_code >= 500


def polygon(bbox: tuple[float, float, float, float]) -> str:
    w, s, e, n = bbox
    return f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"


class GbifAdapter:
    name = "GBIF"
    licence = "CC0 1.0 or CC BY 4.0 (per record)"
    attribution = "GBIF.org occurrence data; rights holder per record"
    interval_minutes = 1440

    def __init__(self, client: httpx.Client | None = None, today: date | None = None, sleep=time.sleep):
        self._client = client
        self._today = today
        self._sleep = sleep

    def get(self, client: httpx.Client, params: list[tuple[str, str]] | None = None, url: str = URL) -> dict:
        """GET with up to 2 retries on 429 / 5xx, waiting 2 s then 4 s (GBIF has short outages under load).

        Network errors are not retried here: the transport already retries failed connects.
        """
        retrying = Retrying(
            retry=retry_if_result(retryable),
            stop=stop_after_attempt(3),
            wait=wait_incrementing(start=2, increment=2),
            sleep=self._sleep,
            retry_error_callback=lambda state: state.outcome.result(),  # last response, raised below
        )
        try:
            resp = retrying(client.get, url, params=params)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            raise GbifError(f"GBIF request failed: HTTP {exc.response.status_code}") from None
        except (httpx.HTTPError, ValueError) as exc:
            raise GbifError(f"GBIF request failed: {type(exc).__name__}") from None

    def enabled(self, settings: Settings) -> bool:
        return True  # no key needed

    def windows(self) -> list[tuple[date, date]]:
        """7-day eventDate windows covering WINDOW_DAYS, newest first."""
        end = self._today or datetime.now(UTC).date()
        oldest = end - timedelta(days=WINDOW_DAYS)
        out = []
        while end >= oldest:
            start = max(oldest, end - timedelta(days=STEP_DAYS - 1))
            out.append((start, end))
            end = start - timedelta(days=1)
        return out

    def fetch(self, client: httpx.Client, bbox: tuple[float, float, float, float]) -> list[dict]:
        base = [
            ("geometry", polygon(bbox)),
            ("hasCoordinate", "true"),
            ("hasGeospatialIssue", "false"),
            ("occurrenceStatus", "PRESENT"),
            ("license", "CC0_1_0"),
            ("license", "CC_BY_4_0"),
            ("limit", str(PAGE)),
        ]
        out: list[dict] = []
        requests = 0
        for start, end in self.windows():
            offset = 0
            while len(out) < MAX_RECORDS and requests < MAX_REQUESTS:
                params = [*base, ("eventDate", f"{start},{end}"), ("offset", str(offset))]
                body = self.get(client, params)
                requests += 1
                results = body.get("results", [])
                out.extend(results)
                if body.get("endOfRecords", True) or not results:
                    break
                offset += PAGE
            if len(out) >= MAX_RECORDS or requests >= MAX_REQUESTS:
                break
        return out[:MAX_RECORDS]

    def run(self, session: Session, settings: Settings) -> int:
        regions = {r.key: r for r in session.scalars(select(Region))}
        changed = skipped = 0
        client = self._client or http_client()
        try:
            for key, bbox in PILOT_BBOX.items():
                records = {}
                for r in self.fetch(client, bbox):
                    values = to_occurrence(r, regions.get(key), key)
                    if values is None:
                        skipped += 1
                    else:
                        records[values["external_id"]] = values
                changed += self._upsert(session, records)
            titled = self._titles(session, client)
        finally:
            if self._client is None:
                client.close()
        source = session.get(DataSource, self.name)
        if source:
            source.state = "Connected"
        session.commit()
        log.info(
            "GBIF: %s occurrences added or updated, %s skipped, %s dataset titles added",
            changed,
            skipped,
            titled,
        )
        return changed

    def _titles(self, session: Session, client: httpx.Client) -> int:
        """Store the title of each stored live dataset key that has none yet, up to TITLE_LIMIT per run."""
        missing = session.scalars(
            select(Occurrence.dataset_key)
            .where(
                Occurrence.source == self.name,
                Occurrence.is_demo.is_(False),
                Occurrence.dataset_key.is_not(None),
                Occurrence.dataset_key.not_in(select(GbifDataset.key)),
            )
            .group_by(Occurrence.dataset_key)
            .order_by(func.count().desc(), Occurrence.dataset_key)  # most-cited datasets first
            .limit(TITLE_LIMIT)
        ).all()
        added = 0
        for key in missing:
            try:
                body = self.get(client, url=DATASET_URL + key)
            except GbifError as exc:
                log.warning("GBIF dataset %s: title lookup skipped (%s)", key, exc)
                continue
            title = dataset_title(body.get("title") if isinstance(body, dict) else None)
            if title:
                session.add(GbifDataset(key=key, title=title))
                added += 1
        return added

    def _upsert(self, session: Session, records: dict[str, dict]) -> int:
        if not records:
            return 0
        existing = {
            o.external_id: o
            for o in session.scalars(
                select(Occurrence).where(Occurrence.source == self.name, Occurrence.external_id.in_(records))
            )
        }
        for ext_id, values in records.items():
            row = existing.get(ext_id)
            if row is None:
                session.add(Occurrence(**values))
            else:
                for k, v in values.items():
                    setattr(row, k, v)
        return len(records)


def parse_date(value: str | None) -> date | None:
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


def dataset_key(value: object) -> str | None:
    """A GBIF dataset key is a UUID. Anything else is dropped rather than stored or linked."""
    try:
        return str(uuid.UUID(str(value))) if value else None
    except ValueError:
        return None


def dataset_title(value: object) -> str | None:
    """A dataset title as plain text on one line, cut to fit the column. Not a string means no title."""
    if not isinstance(value, str):
        return None
    title = " ".join(value.split())
    return (title[: TITLE_MAX - 1] + "…" if len(title) > TITLE_MAX else title) or None


def to_occurrence(r: dict, region: Region | None, region_key: str) -> dict | None:
    licence = LICENCES.get((r.get("license") or "").replace("https://", "http://"))
    species = r.get("species")
    lat, lon = r.get("decimalLatitude"), r.get("decimalLongitude")
    if licence is None or not species or lat is None or lon is None:
        return None  # never store non-commercial licences, genus-only or unlocated records
    key = str(r["key"])
    holder = r.get("rightsHolder") or r.get("institutionCode") or "the data publisher"
    means = (r.get("establishmentMeans") or "").upper()
    return {
        "id": f"GBIF-{key}",
        "external_id": key,
        "source": GbifAdapter.name,
        "region_key": region_key if region else None,
        "country": region.country if region else None,
        "region_name": region.name if region else None,
        "ecosystem": region.ecosystem if region else None,
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "species": species[:160],
        "iucn_status": None,  # not stored: IUCN terms restrict commercial use
        "basis": BASIS.get(r.get("basisOfRecord", ""), (r.get("basisOfRecord") or "").title() or None),
        "observed_on": parse_date(r.get("eventDate")),
        "invasive": True if means in INTRODUCED else None,  # unknown unless the record says so
        "dataset_key": dataset_key(r.get("datasetKey")),
        "licence": licence,
        "attribution": f"{holder} via GBIF.org (gbif.org/occurrence/{key}, dataset {r.get('datasetKey')})"[
            :200
        ],
        "fetched_at": datetime.now(UTC),
        "is_demo": False,
    }
