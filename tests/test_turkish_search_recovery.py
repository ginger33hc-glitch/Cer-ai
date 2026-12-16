"""Search recovery contracts against the real public routes, without clinical data."""
from html.parser import HTMLParser
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import public_site

PAIRS = {
    "/tr/keratokonus-tarama": "/keratoconus-screening",
    "/tr/korneal-ektazi-risk-degerlendirmesi": "/corneal-ectasia-risk-assessment",
    "/tr/akilli-mercek-iol-hesaplama": "/iol-calculation-software",
    "/tr/learning/cer-ai-methodology": "/learning/cer-ai-methodology",
}
BASE = "https://cer-ai.com"


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.items = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.items.append((tag, dict(attrs)))


@pytest.fixture
def client():
    core = SimpleNamespace(app=FastAPI())
    public_site.install(core)
    with TestClient(core.app, base_url=BASE) as test_client:
        yield test_client


@pytest.mark.parametrize("path", ["/", "/tr/learning-center", *PAIRS])
def test_turkish_guides_are_discoverable_without_javascript(client, path):
    response = client.get(path)
    assert response.status_code == 200
    tags = Tags(response.text).items
    links = {attrs.get("href") for tag, attrs in tags if tag == "a"}
    assert PAIRS.keys() <= links
    canonicals = [a["href"] for t, a in tags if t == "link" and a.get("rel") == "canonical"]
    assert canonicals == [BASE + path]
    assert response.headers["x-robots-tag"].startswith("index,follow")


def test_sitemap_language_pairs_are_reciprocal_and_resolve(client):
    root = ET.fromstring(client.get("/sitemap.xml").text)
    entries = {entry.find("{*}loc").text: entry for entry in root}
    for tr, en in PAIRS.items():
        expected = {"tr": BASE + tr, "en": BASE + en}
        for path in (tr, en):
            entry = entries[BASE + path]
            actual = {link.attrib["hreflang"]: link.attrib["href"]
                      for link in entry.findall("{http://www.w3.org/1999/xhtml}link")}
            assert actual == expected
            assert client.get(path).status_code == 200
        expected_lastmod = "2026-12-16" if tr == "/tr/korneal-ektazi-risk-degerlendirmesi" else "2026-12-03"
        assert entries[BASE + tr].find("{*}lastmod").text == expected_lastmod


def test_preview_cannot_publish_indexable_turkish_pages(client):
    with TestClient(client.app, base_url="https://preview.example") as preview:
        for path in PAIRS:
            response = preview.get(path)
            assert response.headers["x-robots-tag"] == "noindex,nofollow"
        assert len(ET.fromstring(preview.get("/sitemap.xml").text)) == 0
