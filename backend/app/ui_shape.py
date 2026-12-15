"""Mapping between database rows and the record shape the current frontend uses.

The frontend (frontend/index.html) was written against short keys (`rk`, `ha`, `conf`, ...).
These maps keep the database readable while the API returns exactly what the page expects.
Each entry: (ui_key, column_name, kind) where kind is "date" for ISO dates, else plain.
"""

from datetime import date
from typing import Any

from app.models import Alert, Evidence, HumanActivity, Occurrence, RestorationSite

COMMON = [
    ("id", "id", ""),
    ("rk", "region_key", ""),
    ("country", "country", ""),
    ("region", "region_name", ""),
    ("eco", "ecosystem", ""),
    ("lat", "lat", ""),
    ("lon", "lon", ""),
    ("source", "attribution", ""),
]

OPTIONAL_KEYS = {"lat", "lon"}

FIELDS: dict[type, tuple[str, list[tuple[str, str, str]]]] = {
    Alert: (
        "alert",
        [
            ("cat", "category", ""),
            ("type", "type", ""),
            ("ha", "area_ha", ""),
            ("conf", "confidence", ""),
            ("src", "detection_source", ""),
            ("date", "observed_on", "date"),
            ("status", "status", ""),
        ],
    ),
    RestorationSite: (
        "restoration",
        [
            ("name", "name", ""),
            ("ha", "area_ha", ""),
            ("start", "started_on", "date"),
            ("prog", "progress_pct", ""),
            ("field", "field_status", ""),
            ("ndvi", "ndvi", ""),
            ("obj", "objective", ""),
        ],
    ),
    HumanActivity: (
        "human",
        [
            ("name", "name", ""),
            ("ref", "reference", ""),
            ("alerts", "alert_ids", ""),
            ("oblig", "obligation", ""),
            ("open", "open_questions", ""),
        ],
    ),
    Occurrence: (
        "bio",
        [
            ("species", "species", ""),
            ("iucn", "iucn_status", ""),
            ("basis", "basis", ""),
            ("date", "observed_on", "date"),
            ("invasive", "invasive", ""),
        ],
    ),
    Evidence: (
        "evidence",
        [
            ("cat", "category", ""),
            ("link", "linked_id", ""),
            ("org", "org", ""),
            ("url", "url", ""),
            ("obs", "observed_on", "date"),
            ("proc", "processed_on", "date"),
            ("method", "method", ""),
            ("conf", "confidence", ""),
            ("status", "status", ""),
            ("reviewer", "reviewer", ""),
            ("notes", "notes", ""),
            ("ver", "version", ""),
        ],
    ),
}


def to_ui(row: Any) -> dict[str, Any]:
    kind, fields = FIELDS[type(row)]
    out: dict[str, Any] = {}
    for ui_key, col, typ in COMMON + fields:
        value = getattr(row, col)
        if value is None and ui_key in OPTIONAL_KEYS:
            continue  # e.g. evidence has no coordinates; the UI expects the key to be absent
        out[ui_key] = value.isoformat() if typ == "date" and value is not None else value
    if not row.is_demo:
        out["licence"] = row.licence  # live data: show the licence with every record (CC BY requires it)
    out["kind"] = kind
    return out


def from_ui(model: type, item: dict[str, Any]) -> dict[str, Any]:
    """Column values for `model` from a record in the frontend shape."""
    _, fields = FIELDS[model]
    values: dict[str, Any] = {}
    for ui_key, col, typ in COMMON + fields:
        if ui_key not in item:
            continue
        value = item[ui_key]
        values[col] = date.fromisoformat(value) if typ == "date" and value else value
    return values
