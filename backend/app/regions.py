"""Bounding boxes for the five pilot regions: (west, south, east, north) in degrees.

Approximate study areas around each region's centre, used to query sources by area.
Refine with real boundaries in phase 3 (PDOK for NL, others from official sources).
"""

PILOT_BBOX: dict[str, tuple[float, float, float, float]] = {
    "UT": (77.5, 28.7, 81.1, 31.5),  # Uttarakhand, India
    "NL": (3.3, 50.7, 7.3, 53.6),  # Netherlands
    "AM": (-65.0, -8.0, -55.0, 1.0),  # Central Amazon, Brazil
    "ID": (108.0, -4.5, 119.0, 4.5),  # Borneo (Kalimantan), Indonesia
    "EA": (33.0, -6.0, 41.0, 2.0),  # Kenya / northern Tanzania
}


def region_for(lat: float, lon: float) -> str | None:
    for key, (w, s, e, n) in PILOT_BBOX.items():
        if w <= lon <= e and s <= lat <= n:
            return key
    return None
