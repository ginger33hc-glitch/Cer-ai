"""Turkish discovery links must resolve to indexable, source-backed answers."""
import json
import re
from html.parser import HTMLParser
from types import SimpleNamespace
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.testclient import TestClient

import public_site


class Structure(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])


def test_turkish_product_links_resolve_to_canonical_answer_sections():
    core = SimpleNamespace(app=FastAPI())
    public_site.install(core)
    with TestClient(core.app, base_url="https://cer-ai.com") as client:
        product = client.get("/tr/korneal-ektazi-risk-degerlendirmesi")
        links = [link for link in Structure(product.text).links
                 if link.startswith("/tr/korneal-ektazi-taramasi-onerileri#")]
        assert len(links) >= 2
        for link in links:
            url = urlsplit(link)
            response = client.get(url.path, follow_redirects=False)
            assert response.status_code == 200
            assert response.headers["x-robots-tag"].startswith("index,follow")
            assert url.fragment in Structure(response.text).ids
            assert response.text.count("<h1>") == 1
            assert f'rel="canonical" href="https://cer-ai.com{url.path}"' in response.text
        html = response.text
        schema = json.loads(re.search(
            r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>',
            html, re.S).group(1))
        assert schema["dateModified"] == "2026-12-20"
        # A content update must not invent a new physician review date.
        assert schema["lastReviewed"] == "2026-10-12"
        for doi in ("10.1016/j.ophtha.2007.03.073", "10.1016/j.ajo.2014.04.002"):
            assert "https://doi.org/" + doi in Structure(html).links


def test_llms_exposes_all_three_turkish_screening_resources():
    text = public_site._llms_txt("https://cer-ai.com")
    for path in ("/tr/korneal-ektazi-risk-degerlendirmesi",
                 "/tr/korneal-ektazi-taramasi-onerileri",
                 "/tr/korneal-ektazi-tarama-sistemleri"):
        assert "](https://cer-ai.com" + path + ")" in text
    # Keep private clinical paths excluded while public discovery is improved.
    robots = public_site._robots_txt("https://cer-ai.com")
    assert "Disallow: /api/" in robots
