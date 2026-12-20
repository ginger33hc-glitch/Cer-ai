"""Public presentation contracts; no clinical scoring or patient data."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import public_site
import clinical_entry


class PageStructure(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def attributes(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


@pytest.fixture
def public_app():
    # Install the actual public route owner, not a copied route or scorer.
    core = SimpleNamespace(app=FastAPI())
    public_site.install(core)
    clinical_entry.install(core)
    return core.app


def test_product_page_explains_category_ai_boundaries_and_examples(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/corneal-ectasia-risk-assessment")
    assert response.status_code == 200
    html = response.text
    for phrase in (
        "clinical decision support platform for preoperative corneal ectasia risk screening",
        "How does CER-AI use artificial intelligence?",
        "Extracted measurements can be incorrect, incomplete or conflicting",
        "canonical rule-based assessment engine",
        "does not acquire the corneal scan",
        "not a claim that CER-AI is an externally validated autonomous",
        "From Pentacam images to an assessment report",
        "anonymized real archived cases with saved analysis results, not live assessments",
        "do not constitute external validation",
    ):
        assert phrase in html
    assert "Relevant search concepts include" not in html
    assert "Search terminology associated with CER-AI" not in html
    structure = PageStructure(html)
    assert len(structure.attributes("h1")) == 1
    assert len(structure.attributes("title")) == 1
    assert not [m for m in structure.attributes("meta") if m.get("name") == "keywords"]
    assert not structure.attributes("form")
    assert not structure.attributes("input")
    assert len([m for m in structure.attributes("meta") if m.get("name") == "description"]) == 1


@pytest.mark.parametrize(
    ("path", "language", "counterpart", "required_phrase"),
    (
        ("/what-is-recommended-for-corneal-ectasia-screening", "en", "/tr/korneal-ektazi-taramasi-onerileri", "No single map, score or software result is sufficient by itself."),
        ("/tr/korneal-ektazi-taramasi-onerileri", "tr", "/what-is-recommended-for-corneal-ectasia-screening", "Tek bir harita, skor veya yazılım sonucu tek başına yeterli değildir."),
        ("/corneal-ectasia-screening-systems", "en", "/tr/korneal-ektazi-tarama-sistemleri", "Corneal ectasia screening systems and their roles"),
        ("/tr/korneal-ektazi-tarama-sistemleri", "tr", "/corneal-ectasia-screening-systems", "Korneal ektazi tarama sistemleri ve rolleri"),
    ),
)
def test_surgeon_question_pages_are_indexable_bilingual_and_product_led(
    public_app, path, language, counterpart, required_phrase
):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
    assert response.status_code == 200
    assert response.headers["x-robots-tag"].startswith("index,follow")
    assert required_phrase in response.text
    assert "CER-AI — Corneal Ectasia Risk Assessment Intelligence" in response.text
    structure = PageStructure(response.text)
    assert structure.attributes("html")[0]["lang"] == language
    alternates = {
        (item.get("hreflang"), item.get("href"))
        for item in structure.attributes("link")
        if item.get("rel") == "alternate"
    }
    other_language = "tr" if language == "en" else "en"
    assert (language, f"https://cer-ai.com{path}") in alternates
    assert (other_language, f"https://cer-ai.com{counterpart}") in alternates
    schema_match = re.search(
        r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>',
        response.text,
        re.S,
    )
    assert schema_match is not None
    schema = json.loads(schema_match.group(1))
    assert schema["inLanguage"] == language
    assert schema["mainEntity"] == {"@id": "https://cer-ai.com/#software"}
    assert len(schema["citation"]) >= 5
    assert all(source.startswith("https://") for source in schema["citation"])
    assert any(
        heading in response.text
        for heading in (
            "Selected primary sources",
            "Seçilmiş birincil kaynaklar",
            "Selected validation and comparison sources",
            "Seçilmiş doğrulama ve karşılaştırma kaynakları",
        )
    )


def test_indexnow_key_is_public_only_on_canonical_host(public_app):
    key = "731d2001b05e7e15840a00e98f53447d"
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(f"/{key}.txt")
    assert response.status_code == 200
    assert response.text.strip() == key
    assert response.headers["x-robots-tag"] == "noindex, nofollow"

    with TestClient(public_app, base_url="https://cer-ai-staging-staging.up.railway.app") as client:
        response = client.get(f"/{key}.txt")
    assert response.status_code == 404


@pytest.mark.parametrize("path,language,other", [
    ("/corneal-ectasia-risk-assessment", "en", "/tr/korneal-ektazi-risk-degerlendirmesi"),
    ("/tr/korneal-ektazi-risk-degerlendirmesi", "tr", "/corneal-ectasia-risk-assessment"),
])
def test_product_languages_are_separately_crawlable(public_app, path, language, other):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
        assert response.status_code == 200
        assert f'<html lang="{language}">' in response.text
        assert f'rel="canonical" href="https://cer-ai.com{path}"' in response.text
        assert f'href="https://cer-ai.com{other}"' in response.text
        assert 'public-i18n.js' not in response.text
        assert "id='real-case-report'" in response.text
        assert path in client.get('/sitemap.xml').text


def test_product_public_links_resolve_without_patient_submission(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/corneal-ectasia-risk-assessment")
        structure = PageStructure(response.text)
        links = {a.get("href", "") for a in structure.attributes("a")}
        assert "/learning/clinical-cases" in links
        assert "/tr/korneal-ektazi-risk-degerlendirmesi" in links
        for path in sorted(links):
            if path.startswith("/") and not path.startswith("//"):
                result = client.get(path)
                assert result.status_code == 200, path
        # Real Pentacam demo assets have not yet been approved for publication.
        assert "/demo" not in links


@pytest.mark.parametrize("agent", [
    "OAI-SearchBot", "Googlebot", "Bingbot", "PerplexityBot",
    "Claude-SearchBot", "ChatGPT-User", "Claude-User", "UnknownCrawler",
])
def test_existing_public_crawl_permissions_do_not_expose_private_paths(public_app, agent):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/robots.txt")
    assert response.status_code == 200
    groups = []
    for block in response.text.split("\n\n"):
        directives = [line.split(":", 1) for line in block.splitlines()
                      if ":" in line and not line.startswith("#")]
        names = [value.strip() for key, value in directives if key == "User-agent"]
        rules = [(key, value.strip()) for key, value in directives if key in ("Allow", "Disallow")]
        if names:
            groups.append((names, rules))
    matches = [rules for names, rules in groups if agent in names]
    if not matches:
        matches = [rules for names, rules in groups if "*" in names]
    assert len(matches) == 1
    rules = matches[0]
    # This site's rules are literal prefixes. Check longest-match precedence,
    # not urllib.robotparser's first-matching-rule behavior.
    assert all("*" not in prefix and "$" not in prefix for _, prefix in rules)

    def public_path_allowed(path):
        allow = max([len(prefix) for kind, prefix in rules
                     if kind == "Allow" and path.startswith(prefix)] or [0])
        block = max([len(prefix) for kind, prefix in rules
                     if kind == "Disallow" and prefix and path.startswith(prefix)] or [0])
        return allow >= block

    for path in ("/", "/corneal-ectasia-risk-assessment", "/learning/clinical-cases"):
        assert public_path_allowed(path), (agent, path)
    for path in ("/app", "/testing-app", "/api/example", "/analyze", "/archive", "/report/example"):
        assert not public_path_allowed(path), (agent, path)


@pytest.mark.parametrize("path", ["/", "/corneal-ectasia-risk-assessment", "/learning/clinical-cases"])
def test_staging_pages_remain_noindex(public_app, path):
    with TestClient(public_app, base_url="https://cer-ai-staging-staging.up.railway.app") as client:
        response = client.get(path)
    assert response.status_code == 200
    assert response.headers["x-robots-tag"] == "noindex,nofollow"
    assert '<meta name="robots" content="noindex,nofollow">' in response.text


def test_production_canonical_and_real_software_identity_remain_intact(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/corneal-ectasia-risk-assessment")
        structure = PageStructure(response.text)
        canonicals = [a["href"] for a in structure.attributes("link") if a.get("rel") == "canonical"]
        assert canonicals == ["https://cer-ai.com/corneal-ectasia-risk-assessment"]
        assert response.headers["x-robots-tag"].startswith("index,follow")
        home = client.get("/")
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', home.text, re.S)
    assert match
    graph = json.loads(match.group(1))["@graph"]
    software = next(item for item in graph if item.get("@id") == "https://cer-ai.com/#software")
    assert software["name"] == "CER-AI"
    assert software["url"] == "https://cer-ai.com/"
    assert "does not merge, blend, harmonize, average, or add" in software["description"]
    home_structure = PageStructure(home.text)
    assert [
        meta["content"]
        for meta in home_structure.attributes("meta")
        if meta.get("property") == "og:url"
    ] == ["https://cer-ai.com/"]
    assert [
        meta["content"]
        for meta in home_structure.attributes("meta")
        if meta.get("name") == "twitter:card"
    ] == ["summary"]


@pytest.mark.parametrize(
    ("path", "schema_type", "title"),
    (
        (
            "/corneal-ectasia-risk-assessment",
            "MedicalWebPage",
            "Preoperative Refractive Surgery Risk Screening Software | CER-AI",
        ),
        (
            "/iol-calculation-software",
            "MedicalWebPage",
            "Cataract IOL Selection Software | Multifocal EDOF Toric – CER-AI",
        ),
        (
            "/toric-iol-calculator",
            "MedicalWebPage",
            "Toric IOL Calculator and Astigmatism Planning Software | CER-AI",
        ),
        (
            "/clinical-evidence",
            "MedicalWebPage",
            "Clinical Evidence for Corneal Ectasia Risk Assessment | CER-AI",
        ),
        (
            "/references",
            "CollectionPage",
            "Corneal Ectasia and Refractive Surgery References | CER-AI",
        ),
        (
            "/about/huseyin-cengiz",
            "ProfilePage",
            "Hüseyin Cengiz, M.D. — Clinical Author and CER-AI Developer",
        ),
        (
            "/editorial-policy",
            "WebPage",
            "Medical Editorial and Evidence Policy | CER-AI",
        ),
    ),
)
def test_static_public_pages_have_page_specific_discovery_identity(
    public_app, path, schema_type, title
):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
    assert response.status_code == 200
    structure = PageStructure(response.text)
    assert [m["content"] for m in structure.attributes("meta") if m.get("property") == "og:title"] == [title]
    assert [m["content"] for m in structure.attributes("meta") if m.get("property") == "og:url"] == [f"https://cer-ai.com{path}"]
    assert [m["content"] for m in structure.attributes("meta") if m.get("name") == "twitter:card"] == ["summary"]
    schema_match = re.search(
        r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>',
        response.text,
        re.S,
    )
    assert schema_match is not None
    schema = json.loads(schema_match.group(1))
    assert schema["@type"] == schema_type
    assert schema["url"] == f"https://cer-ai.com{path}"
    assert schema["name"] == title
    expected_date = {
        "/corneal-ectasia-risk-assessment": "2026-12-16",
        "/iol-calculation-software": "2026-11-23",
        "/toric-iol-calculator": "2026-10-12",
        "/clinical-evidence": "2026-09-12",
        "/references": "2026-09-12",
        "/about/huseyin-cengiz": "2026-10-11T00:00:00Z",
        "/editorial-policy": "2026-09-11",
    }[path]
    assert schema["dateModified"] == expected_date
    if schema_type == "ProfilePage":
        assert schema["mainEntity"]["@type"] == "Person"
        assert schema["mainEntity"]["name"] == "Hüseyin Cengiz, M.D."
        assert schema["mainEntity"]["@id"] == "https://cer-ai.com/#clinical-author"
        assert schema["mainEntity"]["url"] == "https://cer-ai.com/about/huseyin-cengiz"
    assert schema["author"] == {"@id": "https://cer-ai.com/#clinical-author"}


def test_product_page_discovery_schema_points_to_canonical_software(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/corneal-ectasia-risk-assessment")
    schema_match = re.search(
        r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>',
        response.text,
        re.S,
    )
    assert schema_match is not None
    schema = json.loads(schema_match.group(1))
    assert schema["mainEntity"] == {"@id": "https://cer-ai.com/#ectasia-risk-assessment"}
    assert schema["keywords"][:3] == [
        "corneal ectasia",
        "corneal ectasia risk assessment",
        "corneal ectasia screening",
    ]
    software_match = re.search(
        r'<script id="cerai-software-identity" type="application/ld\+json">(.*?)</script>',
        response.text,
        re.S,
    )
    assert software_match is not None
    software = json.loads(software_match.group(1))
    assert software["@id"] == "https://cer-ai.com/#ectasia-risk-assessment"
    assert software["url"] == "https://cer-ai.com/corneal-ectasia-risk-assessment"
    assert "independently interpretable pathways" in software["description"]


@pytest.mark.parametrize("path", (
    "/clinical-evidence", "/references", "/about/huseyin-cengiz", "/editorial-policy",
))
def test_english_only_pages_do_not_advertise_a_nonexistent_translation(public_app, path):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
    assert response.status_code == 200
    assert response.headers["x-robots-tag"].startswith("index,follow")
    structure = PageStructure(response.text)
    assert structure.attributes("html")[0]["lang"] == "en"
    assert {
        (link["hreflang"], link["href"])
        for link in structure.attributes("link")
        if link.get("rel") == "alternate"
    } == {("en", f"https://cer-ai.com{path}")}


@pytest.mark.parametrize("path,metadata", [
    (path, metadata) for path, metadata in public_site._PUBLIC_PAGE_METADATA.items()
    if metadata.get("alternate_path")
])
def test_explicit_translations_keep_distinct_reciprocal_hreflang(public_app, path, metadata):
    counterpart = metadata["alternate_path"]
    assert counterpart != path
    assert public_site._PUBLIC_PAGE_METADATA[counterpart]["alternate_path"] == path
    language = metadata.get("in_language", "en")
    other_language = "tr" if language == "en" else "en"
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
    assert response.status_code == 200
    assert {
        (link["hreflang"], link["href"])
        for link in PageStructure(response.text).attributes("link")
        if link.get("rel") == "alternate"
    } == {(language, f"https://cer-ai.com{path}"), (other_language, f"https://cer-ai.com{counterpart}")}


def test_product_page_serves_physician_ectasia_intent_without_topography_repositioning(
    public_app,
):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/corneal-ectasia-risk-assessment")
    assert response.status_code == 200
    assert "Corneal ectasia screening before refractive surgery" in response.text
    assert "For a refractive surgeon" in response.text
    assert "Pentacam ectasia screening is therefore one evidence source" in response.text
    assert 'href="/learning/corneal-ectasia-basics">corneal ectasia screening guide</a>' in response.text
    assert "Corneal topography risk assessment software" not in response.text


def test_iol_product_page_states_the_integrated_lens_decision_workflow(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/iol-calculation-software")
    assert response.status_code == 200
    for text in (
        "IOL calculation begins with lens eligibility",
        "EDOF, or multifocal categories",
        "whether the measured regular corneal astigmatism requires toric planning",
        "The surgeon selects the preferred lens family",
        "Calculate spherical IOL power with Cooke K6",
    ):
        assert text in response.text
    assert "not a claim that competing systems lack IOL or toric calculation" in response.text
    assert "CER-AI 3.0: From report photos to IOL and toric planning" in response.text
    assert "including Toric mode for supported toric lenses" in response.text
    assert "automatic import of its results into CER-AI is not claimed" in response.text


def test_toric_product_page_exposes_prototype_validation_boundary(public_app):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get("/toric-iol-calculator")
    assert response.status_code == 200
    for text in (
        "Toric need, model and axis in the cataract workflow",
        "toric model candidate, marker axis and predicted residual astigmatism",
        "TEST ONLY — NOT CLINICALLY VALIDATED",
        "manufacturer’s validated calculator",
    ):
        assert text in response.text
    schema_match = re.search(
        r'<script id="cerai-software-identity" type="application/ld\+json">(.*?)</script>',
        response.text,
        re.S,
    )
    assert schema_match is not None
    software = json.loads(schema_match.group(1))
    assert software["@id"] == "https://cer-ai.com/#toric-calculator"
    assert "test-only, clinically unvalidated prototype" in software["description"]


@pytest.mark.parametrize(
    "path",
    (
        "/learning/corneal-ectasia-basics",
        "/learning/pentacam-education",
    ),
)
def test_relevant_learning_pages_link_to_physician_ectasia_assessment(public_app, path):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
    assert response.status_code == 200
    assert (
        'href="/corneal-ectasia-risk-assessment">CER-AI corneal ectasia risk assessment</a>'
        in response.text
    )


@pytest.mark.parametrize('path,language,other', [
    ('/iol-calculation-software', 'en', '/tr/akilli-mercek-iol-hesaplama'),
    ('/tr/akilli-mercek-iol-hesaplama', 'tr', '/iol-calculation-software'),
])
def test_iol_locales_have_consistent_metadata_and_crawlable_links(public_app, path, language, other):
    with TestClient(public_app, base_url='https://cer-ai.com') as client:
        response = client.get(path)
        sitemap = client.get('/sitemap.xml')
    assert response.status_code == 200
    assert response.headers['x-robots-tag'].startswith('index,follow')
    html = response.text
    page = PageStructure(html)
    assert page.attributes('html')[0]['lang'] == language
    assert 'public-i18n.js' not in html
    assert 'data-language-variant' not in html
    assert len(page.attributes('h1')) == 1
    assert len(page.attributes('title')) == 1
    links = page.attributes('link')
    assert [a['href'] for a in links if a.get('rel') == 'canonical'] == [f'https://cer-ai.com{path}']
    assert {(a['hreflang'], a['href']) for a in links if a.get('rel') == 'alternate'} == {
        ('en', 'https://cer-ai.com/iol-calculation-software'),
        ('tr', 'https://cer-ai.com/tr/akilli-mercek-iol-hesaplama'),
    }
    assert other in {a.get('href') for a in page.attributes('a')}
    schema = json.loads(re.search(r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    assert schema['inLanguage'] == language
    assert schema['mainEntity']['@id'] == 'https://cer-ai.com/#iol-calculation-software'
    assert schema['lastReviewed'] == '2026-09-29'
    title = re.search(r'<title>(.*?)</title>', html)[1]
    descriptions = [a['content'] for a in page.attributes('meta') if a.get('name') == 'description']
    assert descriptions == [schema['description']]
    assert title == schema['name']
    lastmod = '2026-12-03' if language == 'tr' else '2026-11-23'
    assert f'<loc>https://cer-ai.com{path}</loc><lastmod>{lastmod}</lastmod>' in sitemap.text
    if language == 'tr':
        for phrase in ('göz içi mercek', 'akıllı mercek'):
            assert phrase.casefold() in title.replace("İ", "i").casefold()
            assert phrase in descriptions[0]
            assert phrase in html
        assert 'Mersin Vizyon Göz Hastanesi' in html
        assert 'nihai lens kararı cerrahın sorumluluğundadır' in html
        assert 'klinik olarak doğrulanmamıştır' in html
        assert 'Cooke K6' in html
        assert 'akıllı lens' in schema['keywords']


def test_turkish_iol_is_not_indexable_on_staging(public_app):
    with TestClient(public_app, base_url='https://cer-ai-staging.up.railway.app') as client:
        response = client.get('/tr/akilli-mercek-iol-hesaplama')
        assert response.status_code == 200
        assert response.headers['x-robots-tag'] == 'noindex,nofollow'
        assert '<loc>' not in client.get('/sitemap.xml').text


def test_turkish_toric_route_is_indexable_and_has_reciprocal_language_links(public_app):
    path = '/tr/torik-mercek-hesaplayici'
    with TestClient(public_app, base_url='https://cer-ai.com') as client:
        response = client.get(path)
        english = client.get('/toric-iol-calculator')
        home = client.get('/')
        sitemap = client.get('/sitemap.xml')
    assert response.status_code == 200
    assert response.headers['x-robots-tag'].startswith('index,follow')
    page = PageStructure(response.text)
    assert page.attributes('html')[0]['lang'] == 'tr'
    assert len(page.attributes('h1')) == 1
    assert 'public-i18n.js' not in response.text
    assert 'KLİNİK OLARAK DOĞRULANMAMIŞTIR' in response.text
    schema = json.loads(re.search(r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>', response.text, re.S)[1])
    assert schema['inLanguage'] == 'tr'
    assert schema['name'] == re.search(r'<title>(.*?)</title>', response.text)[1]
    assert [m['content'] for m in page.attributes('meta') if m.get('name') == 'description'] == [schema['description']]
    assert [a['href'] for a in page.attributes('link') if a.get('rel') == 'canonical'] == ['https://cer-ai.com'+path]
    expected = {('tr', 'https://cer-ai.com'+path), ('en', 'https://cer-ai.com/toric-iol-calculator')}
    for html in (response.text, english.text):
        assert {(a['hreflang'], a['href']) for a in PageStructure(html).attributes('link') if a.get('rel') == 'alternate'} == expected
    assert f'<loc>https://cer-ai.com{path}</loc>' in sitemap.text
    for route in ('/toric-iol-calculator', '/corneal-ectasia-risk-assessment', '/iol-calculation-software'):
        assert any(a.get('href') == route for a in PageStructure(home.text).attributes('a'))
    assert 'public-i18n.js' not in english.text
    with TestClient(public_app, base_url='https://cer-ai-staging.up.railway.app') as client:
        assert client.get(path).headers['x-robots-tag'] == 'noindex,nofollow'


@pytest.mark.parametrize("path,title,phrases", [
    ("/corneal-ectasia-risk-assessment", "Preoperative Refractive Surgery Risk Screening Software | CER-AI", (
        "preoperative refractive surgery risk screening software",
        "LASIK eligibility screening software",
        "refractive surgery risk assessment program",
        "AI-assisted refractive surgery screening software",
        "AI-based refractive surgery screening software",
        "a reassuring score is not surgical clearance",
    )),
    ("/tr/korneal-ektazi-risk-degerlendirmesi", "Preoperatif Refraktif Cerrahi Risk Tarama Programı | CER-AI", (
        "preoperatif refraktif cerrahi risk tarama programı",
        "LASIK uygunluk taraması",
        "yapay zekâ destekli refraktif cerrahi taraması",
        "son karar göz cerrahına aittir",
    )),
])
def test_refractive_screening_search_intent(public_app, path, title, phrases):
    with TestClient(public_app, base_url="https://cer-ai.com") as client:
        response = client.get(path)
        sitemap = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert response.headers["x-robots-tag"].startswith("index,follow")
    html = response.text
    assert re.search(r"<title>(.*?)</title>", html)[1] == title
    for phrase in phrases:
        assert phrase.casefold() in html.casefold()
    schema = json.loads(re.search(r'<script id="cerai-page-discovery" type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    assert schema["name"] == title
    expected_date = "2026-12-20" if path.startswith("/tr/") else "2026-12-16"
    assert schema["dateModified"] == expected_date
    assert f"<loc>https://cer-ai.com{path}</loc><lastmod>{expected_date}</lastmod>" in sitemap.text

