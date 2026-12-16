"""The page loads three.js and Inter from the app, not from third-party CDNs (#20)."""

import re

import pytest

from app.config import Settings

FRONTEND = Settings(_env_file=None).frontend_dir


def test_page_loads_no_third_party_scripts_or_styles():
    html = (FRONTEND / "index.html").read_text()
    refs = re.findall(r'<(?:script|link)\b[^>]*\b(?:src|href)="([^"]+)"', html)
    assert refs, "expected script and stylesheet tags"
    assert [r for r in refs if re.match(r"(https?:)?//", r)] == []


def test_inter_css_uses_only_local_font_files():
    css = (FRONTEND / "vendor/inter/inter.css").read_text()
    urls = re.findall(r"url\(([^)]+)\)", css)
    assert len(urls) == 28
    assert all("/" not in u and (FRONTEND / "vendor/inter" / u).is_file() for u in urls)


@pytest.mark.parametrize(
    ("path", "content_type"),
    [
        ("/vendor/three/three.min.js", "javascript"),
        ("/vendor/inter/inter.css", "text/css"),
        ("/vendor/inter/inter-latin.woff2", "font/woff2"),
    ],
)
def test_vendored_files_are_served(client, path, content_type):
    r = client.get(path)
    assert r.status_code == 200 and content_type in r.headers["content-type"]


def test_licences_ship_with_vendored_files():
    assert "MIT License" in (FRONTEND / "vendor/three/LICENSE").read_text()
    assert "SIL OPEN FONT LICENSE Version 1.1" in (FRONTEND / "vendor/inter/OFL.txt").read_text()
