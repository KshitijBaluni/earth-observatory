"""NASA FIRMS active-fire detections (VIIRS 375 m, near real time).

API:      GET https://firms.modaps.eosdis.nasa.gov/api/area/csv/{MAP_KEY}/{SOURCE}/{W,S,E,N}/{DAYS}
Limits:   5,000 transactions per 10 minutes per key; each day in the range counts.
          One run = len(SENSORS) x 5 regions x DAY_RANGE days = 20 transactions.
Licence:  NASA open data, no restriction on commercial use. Credit requested (see ATTRIBUTION).
          Terms re-checked 2026-12-15.
Sensors:  VIIRS_SNPP_NRT stopped updating on 2026-11-02 (FIRMS data_availability), so NOAA-20/21 are used.

Each detection becomes one Alert row (category "Fire event", status "Detected").
A detection is an indicator of a thermal anomaly, not proof of a wildfire or of illegal burning.
The MAP_KEY sits in the URL path, so URLs are never logged and errors are redacted.
"""

import csv
import io
import logging
from datetime import UTC, date, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Alert, DataSource, Region
from app.regions import PILOT_BBOX

# httpx logs every request URL at INFO, which would leak the MAP_KEY.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger(__name__)

BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
SENSORS = ("VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT")
DAY_RANGE = 2  # overlap between 3-hourly runs, so late-arriving detections are caught
EXPECTED_HEADER = "latitude,longitude,bright_ti4"
TIMEOUT = httpx.Timeout(60.0, connect=10.0)
# FIRMS VIIRS confidence is categorical. Mapped to an ordinal score for sorting, not a probability.
CONFIDENCE = {"l": 0.3, "n": 0.6, "h": 0.9}
SATELLITE = {"N20": "NOAA-20", "N21": "NOAA-21", "N": "Suomi NPP"}


class FirmsError(RuntimeError):
    pass


class FirmsAdapter:
    name = "NASA FIRMS"
    licence = "NASA open data (no restrictions)"
    attribution = "NASA FIRMS (LANCE / EOSDIS), VIIRS 375 m active fire product"
    interval_minutes = 180

    def __init__(self, client: httpx.Client | None = None):
        self._client = client

    def enabled(self, settings: Settings) -> bool:
        return bool(settings.firms_map_key)

    @staticmethod
    def default_client() -> httpx.Client:
        # FIRMS publishes an IPv6 address that times out on some networks, and httpx does not fall
        # back to IPv4 the way browsers and curl do. Binding to 0.0.0.0 forces IPv4.
        return httpx.Client(
            timeout=TIMEOUT, transport=httpx.HTTPTransport(local_address="0.0.0.0", retries=2)
        )

    def fetch_csv(
        self, client: httpx.Client, settings: Settings, sensor: str, bbox: tuple[float, ...]
    ) -> str:
        key = settings.firms_map_key
        url = f"{BASE_URL}/{key}/{sensor}/{','.join(str(v) for v in bbox)}/{DAY_RANGE}"
        try:
            resp = client.get(url)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            # str(exc) can contain the URL, and the URL contains the key.
            raise FirmsError(f"{sensor}: HTTP error {type(exc).__name__}".replace(key, "<key>")) from None
        text = resp.text
        if not text.startswith(EXPECTED_HEADER):
            # FIRMS answers 200 with a plain-text message for a bad key or bad parameters.
            raise FirmsError(f"{sensor}: unexpected response: {text[:120].strip()}".replace(key, "<key>"))
        return text

    def run(self, session: Session, settings: Settings) -> int:
        regions = {r.key: r for r in session.scalars(select(Region))}
        changed = 0
        client = self._client or self.default_client()
        try:
            for region_key, bbox in PILOT_BBOX.items():
                for sensor in SENSORS:
                    text = self.fetch_csv(client, settings, sensor, bbox)
                    rows = list(csv.DictReader(io.StringIO(text)))
                    changed += self._upsert(session, rows, regions.get(region_key), region_key)
        finally:
            if self._client is None:
                client.close()
        source = session.get(DataSource, self.name)
        if source:
            source.state = "Connected"
        session.commit()
        log.info("FIRMS: %s detections added or updated", changed)
        return changed

    def _upsert(self, session: Session, rows: list[dict], region: Region | None, region_key: str) -> int:
        if not rows:
            return 0
        records = {}
        for r in rows:
            values = to_alert(r, region, region_key)
            records[values["external_id"]] = values
        existing = {
            a.external_id: a
            for a in session.scalars(
                select(Alert).where(Alert.source == self.name, Alert.external_id.in_(records))
            )
        }
        for ext_id, values in records.items():
            row = existing.get(ext_id)
            if row is None:
                session.add(Alert(**values))
            else:
                for k, v in values.items():
                    setattr(row, k, v)
        return len(records)


def to_alert(r: dict, region: Region | None, region_key: str) -> dict:
    lat, lon = round(float(r["latitude"]), 5), round(float(r["longitude"]), 5)
    acq_date = date.fromisoformat(r["acq_date"])
    acq_time = r["acq_time"].zfill(4)
    sat = r.get("satellite", "")
    ext_id = f"{sat}-{acq_date:%Y%m%d}-{acq_time}-{lat:.4f}-{lon:.4f}"
    return {
        "id": f"FIRMS-{ext_id}",
        "external_id": ext_id,
        "source": FirmsAdapter.name,
        "region_key": region_key if region else None,
        "country": region.country if region else None,
        "region_name": region.name if region else None,
        "ecosystem": region.ecosystem if region else None,
        "lat": lat,
        "lon": lon,
        "category": "Fire event",
        "type": f"Active fire detection ({r.get('instrument', 'VIIRS')} 375 m, {r.get('daynight', '?')})",
        "area_ha": None,  # a detection is a pixel-level thermal anomaly, not a burned-area estimate
        "confidence": CONFIDENCE.get(r.get("confidence", "").lower()),
        "detection_source": f"NASA FIRMS {SATELLITE.get(sat, sat)} VIIRS {r.get('version', '')}".strip(),
        "observed_on": acq_date,
        "status": "Detected",
        "licence": FirmsAdapter.licence,
        "attribution": FirmsAdapter.attribution,
        "fetched_at": datetime.now(UTC),
        "is_demo": False,
    }
