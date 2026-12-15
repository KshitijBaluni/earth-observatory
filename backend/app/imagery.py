"""Copernicus Sentinel-2 thumbnails for alerts, rendered on first request and cached on disk.

API:      Copernicus Data Space Ecosystem (CDSE) Sentinel Hub Process API,
          POST {CDSE_BASE_URL}/api/v1/process with an OAuth2 client-credentials token from CDSE_TOKEN_URL.
          Request body as in sentinelhub-py 3.12 (`SentinelHubRequest.body`): input.bounds, input.data,
          output.responses, evalscript. Called with httpx directly so tests can mock it with MockTransport.
Licence:  Copernicus Sentinel data are free for any use, including commercial, with the credit
          "Contains modified Copernicus Sentinel data [year]" (Copernicus data legal notice / CDSE terms).
          Re-check against the CDSE terms page before launch (not reachable from the build agent).
Quota:    the free CDSE account has a capped monthly processing quota. Each render is one 256x256 request
          (well under one processing unit). IMAGERY_DAILY_LIMIT caps new renders per UTC day; cached images
          are always served.

Per alert: true colour and NDVI, "before" (least cloudy scene in the BEFORE_DAYS before the alert date)
and "after" (least cloudy scene from the alert date up to AFTER_DAYS later, never past today).
A thumbnail shows what the satellite saw in that window. It is context for a reviewer, not proof that
the detected change happened or what caused it.
"""

import math
import re
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Literal

import httpx

from app.config import Settings

Kind = Literal["truecolor", "ndvi"]
Period = Literal["before", "after"]
KINDS: tuple[Kind, ...] = ("truecolor", "ndvi")
PERIODS: tuple[Period, ...] = ("before", "after")

PROVIDER = "Copernicus Data Space"
LICENCE = "Copernicus Sentinel data terms (free, incl. commercial use)"
BEFORE_DAYS = 60
AFTER_DAYS = 30
HALF_SIZE_DEG = 0.0125  # about 1.4 km each side of the alert at the equator -> about 2.8 km square
SIZE_PX = 256  # about 11 m per pixel, close to Sentinel-2's 10 m bands
MAX_CLOUD_PCT = 60
CRS84 = "http://www.opengis.net/def/crs/OGC/1.3/CRS84"  # lon/lat order

EVALSCRIPTS: dict[str, str] = {
    "truecolor": """//VERSION=3
function setup() {
  return { input: ["B02", "B03", "B04", "dataMask"], output: { bands: 4 } };
}
function evaluatePixel(s) {
  return [2.5 * s.B04, 2.5 * s.B03, 2.5 * s.B02, s.dataMask];
}
""",
    "ndvi": """//VERSION=3
function setup() {
  return { input: ["B04", "B08", "dataMask"], output: { bands: 4 } };
}
function evaluatePixel(s) {
  const ndvi = (s.B08 - s.B04) / (s.B08 + s.B04);
  const c = colorBlend(ndvi, [-0.2, 0, 0.2, 0.4, 0.6, 0.8], [
    [0.5, 0.5, 0.5], [0.8, 0.7, 0.5], [0.9, 0.9, 0.4], [0.6, 0.8, 0.3], [0.3, 0.6, 0.2], [0.1, 0.4, 0.1],
  ]);
  return [c[0], c[1], c[2], s.dataMask];
}
""",
}


class ImageryError(RuntimeError):
    pass


def attribution(year: int) -> str:
    return f"Contains modified Copernicus Sentinel data {year}"


def configured(settings: Settings) -> bool:
    return bool(settings.cdse_client_id and settings.cdse_client_secret)


def bbox_around(lat: float, lon: float) -> list[float]:
    """Square box (west, south, east, north) of about 2.8 km around a point."""
    dlon = HALF_SIZE_DEG / max(math.cos(math.radians(lat)), 0.1)
    return [
        round(lon - dlon, 6),
        round(max(lat - HALF_SIZE_DEG, -90), 6),
        round(lon + dlon, 6),
        round(min(lat + HALF_SIZE_DEG, 90), 6),
    ]


def window(observed_on: date, period: Period, today: date) -> tuple[date, date]:
    if period == "before":
        return observed_on - timedelta(days=BEFORE_DAYS), observed_on - timedelta(days=1)
    return observed_on, max(observed_on, min(observed_on + timedelta(days=AFTER_DAYS), today))


def process_body(bbox: list[float], start: date, end: date, kind: Kind) -> dict:
    return {
        "input": {
            "bounds": {"bbox": bbox, "properties": {"crs": CRS84}},
            "data": [
                {
                    "type": "sentinel-2-l2a",
                    "dataFilter": {
                        "timeRange": {"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"},
                        "maxCloudCoverage": MAX_CLOUD_PCT,
                        "mosaickingOrder": "leastCC",
                    },
                }
            ],
        },
        "output": {
            "width": SIZE_PX,
            "height": SIZE_PX,
            "responses": [{"identifier": "default", "format": {"type": "image/png"}}],
        },
        "evalscript": EVALSCRIPTS[kind],
    }


def file_path(settings: Settings, record_id: str, kind: Kind, period: Period) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", record_id)[:64].lstrip(".") or "_"  # never "." or ".."
    return settings.imagery_dir / safe / f"{kind}-{period}.png"


@dataclass
class _Token:
    value: str = ""
    expires: float = 0.0


class CdseClient:
    """OAuth2 client-credentials token (cached until shortly before expiry) and Process API renders."""

    def __init__(self, settings: Settings, client: httpx.Client | None = None, clock=time.monotonic):
        self._settings = settings
        self._client = client
        self._clock = clock
        self._token = _Token()

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=httpx.Timeout(60.0, connect=10.0),
                headers={"User-Agent": "earth-observatory/0.1"},
            )
        return self._client

    def token(self) -> str:
        if self._token.value and self._clock() < self._token.expires:
            return self._token.value
        s = self._settings
        try:
            resp = self._http().post(
                s.cdse_token_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": s.cdse_client_id,
                    "client_secret": s.cdse_client_secret,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            self._token = _Token(data["access_token"], self._clock() + int(data.get("expires_in", 300)) - 60)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            # Never include the response or the request: either can echo credentials.
            raise ImageryError(f"CDSE token request failed: {type(exc).__name__}") from None
        return self._token.value

    def render(self, body: dict) -> bytes:
        url = f"{self._settings.cdse_base_url.rstrip('/')}/api/v1/process"
        for attempt in range(2):
            try:
                resp = self._http().post(
                    url,
                    json=body,
                    headers={"Authorization": f"Bearer {self.token()}", "Accept": "image/png"},
                )
            except httpx.HTTPError as exc:
                raise ImageryError(f"CDSE process request failed: {type(exc).__name__}") from None
            if resp.status_code == 401 and attempt == 0:
                self._token = _Token()  # token revoked or expired early: fetch a new one once
                continue
            if resp.status_code != 200:
                raise ImageryError(f"CDSE process request failed: HTTP {resp.status_code}")
            if not resp.content.startswith(b"\x89PNG"):
                raise ImageryError("CDSE process request returned something other than a PNG")
            return resp.content
        raise ImageryError("CDSE process request failed: HTTP 401")


def today_utc() -> date:
    return datetime.now(UTC).date()
