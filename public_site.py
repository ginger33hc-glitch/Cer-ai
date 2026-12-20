"""Public CER-AI website routes.

This module is presentation-only. It does not alter clinical decision logic,
authentication, assessment endpoints, report generation, or archive behavior.
"""
import json
from release_identity import SOFTWARE_VERSION
import os
import re
from html import escape
from pathlib import Path

from fastapi import Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

from public_education import (
    SAMPLE_CASE_BY_SLUG,
    SAMPLE_CASES,
    TOPIC_BY_SLUG,
    TOPICS,
    TR_SAMPLE_CASE_BY_SLUG,
    TR_TOPIC_BY_SLUG,
    TR_TOPICS,
    render_case,
    render_faq,
    render_hub,
    render_topic,
    render_turkish_guides,
)


_PUBLIC_HOME = Path("static/public-home.html")
_AI_LANDING = Path("static/corneal-ectasia-risk-assessment.html")
_AI_LANDING_TR = Path("static/tr-korneal-ektazi-risk-degerlendirmesi.html")
_IOL_LANDING = Path("static/iol-calculation-software.html")
_IOL_LANDING_TR = Path("static/tr-akilli-mercek-iol-hesaplama.html")
_TORIC_LANDING = Path("static/toric-iol-calculator.html")
_TORIC_LANDING_TR = Path("static/tr-torik-mercek-hesaplayici.html")
_EVIDENCE_PAGE = Path("static/clinical-evidence.html")
_REFERENCES_PAGE = Path("static/references.html")
_CLINICAL_AUTHOR_PAGE = Path("static/huseyin-cengiz.html")
_EDITORIAL_POLICY_PAGE = Path("static/editorial-policy.html")
_SCREENING_RECOMMENDATIONS_PAGE = Path(
    "static/what-is-recommended-for-corneal-ectasia-screening.html"
)
_SCREENING_RECOMMENDATIONS_TR_PAGE = Path(
    "static/tr-korneal-ektazi-taramasi-onerileri.html"
)
_SCREENING_SYSTEMS_PAGE = Path("static/corneal-ectasia-screening-systems.html")
_SCREENING_SYSTEMS_TR_PAGE = Path("static/tr-korneal-ektazi-tarama-sistemleri.html")
_CLINICAL_APP_PAGE = Path("static/index.html")
_PUBLIC_CANONICAL_BASE = os.getenv(
    "CERAI_PUBLIC_CANONICAL_BASE", "https://cer-ai.com"
).rstrip("/")
_PUBLIC_CONTENT_LASTMOD = "2026-09-11"
_INDEXNOW_KEY = "731d2001b05e7e15840a00e98f53447d"
_PUBLIC_PAGE_LASTMOD = {
    "/learning/borderline-surgical-decisions": "2026-11-24",
    "/tr/learning/borderline-surgical-decisions": "2026-11-24",
    "/tr/learning-center": "2026-11-24",
    "/learning-center": "2026-11-24",
    '/tr/keratokonus-tarama': "2026-12-03",
    '/keratoconus-screening': "2026-11-25",
    "/about/huseyin-cengiz": "2026-10-11",
    "/tr/korneal-ektazi-risk-degerlendirmesi": "2026-12-20",
    "/": "2026-12-03",
    "/corneal-ectasia-risk-assessment": "2026-12-16",
    "/iol-calculation-software": "2026-11-23",
    "/tr/akilli-mercek-iol-hesaplama": "2026-12-03",
    "/tr/learning/cer-ai-methodology": "2026-12-03",
    "/toric-iol-calculator": "2026-10-12",
    "/tr/torik-mercek-hesaplayici": "2026-10-12",
    "/clinical-evidence": "2026-09-12",
    "/references": "2026-09-12",
    "/what-is-recommended-for-corneal-ectasia-screening": "2026-09-30",
    "/corneal-ectasia-screening-systems": "2026-11-01",
    "/tr/korneal-ektazi-taramasi-onerileri": "2026-12-20",
    "/tr/korneal-ektazi-tarama-sistemleri": "2026-11-01",
}
_PUBLIC_PAGE_LAST_REVIEWED = {
    "/tr/korneal-ektazi-taramasi-onerileri": "2026-10-12",
    "/keratoconus-screening": "2026-10-28",
    "/tr/keratokonus-tarama": "2026-10-29",
    "/tr/korneal-ektazi-risk-degerlendirmesi": "2026-09-29",
    "/corneal-ectasia-risk-assessment": "2026-09-29",
    "/iol-calculation-software": "2026-09-29",
    "/tr/akilli-mercek-iol-hesaplama": "2026-09-29",
    "/toric-iol-calculator": "2026-09-29",
}
_PUBLIC_PAGE_METADATA = {
    '/keratoconus-screening': {
        "schema_type": "MedicalWebPage",
        "title": "Keratoconus Screening Software, Program & Test | CER-AI",
        "description": "CER-AI keratoconus screening software and program for ophthalmologists: Pentacam-based screening test, corneal topography and tomography review, and risk assessment.",
        "about": "Keratoconus screening",
        "in_language": "en",
        "alternate_path": "/tr/keratokonus-tarama"
    },
    '/tr/keratokonus-tarama': {
        "schema_type": "MedicalWebPage",
        "title": "Keratokonus Tarama Testi, Programı ve Yazılımı | CER-AI",
        "description": "CER-AI keratokonus tarama testi, programı ve yazılımı: Pentacam, kornea topografisi ve tomografisiyle keratokonus risk değerlendirmesinde göz hekimlerine karar desteği.",
        "about": "Keratokonus tarama programı",
        "in_language": "tr",
        "alternate_path": "/keratoconus-screening",
        "citation": ["https://www.aao.org/eye-health/diseases/what-is-keratoconus", "https://doi.org/10.4274/tjo.galenos.2023.68188"]
    },
    "/tr/korneal-ektazi-risk-degerlendirmesi": {
        "schema_type": "MedicalWebPage",
        "title": "Preoperatif Refraktif Cerrahi Risk Tarama Programı | CER-AI",
        "description": "CER-AI preoperatif refraktif cerrahi risk tarama programı: LASIK, PRK ve SMILE öncesi Pentacam, korneal ektazi riski ve doku güvenliği değerlendirmesi.",
        "about": "Refraktif cerrahi öncesi korneal ektazi risk değerlendirmesi",
        "in_language": "tr",
        "keywords": [
            "preoperatif refraktif cerrahi risk tarama programı", "LASIK uygunluk taraması", "yapay zekâ destekli refraktif cerrahi taraması",
            "keratokonus erken tanı tarama programı", "korneal ektazi tarama programı", "refraktif cerrahi tarama programı", "LASIK tarama programı",
            "lazik tarama programı", "PRK tarama programı",
            "göz çizdirme öncesi değerlendirme", "gizli keratokonus", "subklinik keratokonus", "keratokonus teşhisine yardımcı yazılım",
        ],
        "alternate_path": "/corneal-ectasia-risk-assessment",
        "main_entity": {"@id": "{base}/#ectasia-risk-assessment"},
    },
    "/corneal-ectasia-risk-assessment": {
        "alternate_path": "/tr/korneal-ektazi-risk-degerlendirmesi",
        "schema_type": "MedicalWebPage",
        "title": "Preoperative Refractive Surgery Risk Screening Software | CER-AI",
        "description": (
            "CER-AI supports LASIK, PRK and SMILE eligibility screening: AI-assisted Pentacam report reading, independent ectasia risk assessment and tissue safety review."
        ),
        "about": "Corneal ectasia risk assessment before refractive surgery",
        "keywords": [
            "corneal ectasia",
            "corneal ectasia risk assessment",
            "corneal ectasia screening",
            "preoperative ectasia screening",
            "post-LASIK ectasia risk assessment",
            "keratoconus screening review", "subclinical keratoconus assessment software", "AI-assisted keratoconus screening",
            "LASIK ectasia risk assessment",
            "Pentacam ectasia screening",
            "corneal ectasia screening software",
            "AI-assisted corneal ectasia assessment",
            "göz çizdirme", "yapay zekâ destekli göz çizdirme",
            "laser vision correction preoperative assessment",
            "refractive surgery screening program",
            "refractive surgery screening software",
            "ophthalmic preoperative assessment software",
            "preoperative refractive surgery risk screening software",
            "LASIK eligibility screening software",
            "refractive surgery risk assessment program",
            "AI-assisted refractive surgery screening software",
            "AI-based refractive surgery screening software",
            "LASIK screening software", "LASIK screening program",
            "PRK screening software", "PRK screening program",
            "SMILE screening software", "SMILE ectasia risk assessment",
            "Pentacam refractive surgery screening",
        ],
        "main_entity": {"@id": "{base}/#ectasia-risk-assessment"},
    },
    "/tr/akilli-mercek-iol-hesaplama": {
        "schema_type": "MedicalWebPage",
        "title": "Göz İçi Mercek Seçim Programı | Akıllı Mercek – CER-AI",
        "description": "CER-AI 3.0: Pentacam ve biyometri raporu fotoğraflarından göz içi mercek ve akıllı mercek seçimi, IOL gücü, torik planlama ve ESCRS’ye aktarım.",
        "about": "Katarakt cerrahisinde göz içi mercek seçimi ve IOL hesaplama desteği",
        "in_language": "tr",
        "alternate_path": "/iol-calculation-software",
        "keywords": [
            "akıllı mercek", "akıllı lens", "Mersin akıllı mercek",
            "Mersin akıllı lens", "Mersin Vizyon Göz Hastanesi",
            "IOL hesaplama", "göz içi mercek seçimi", "Cooke K6",
        ],
        "main_entity": {"@id": "{base}/#iol-calculation-software"},
    },
    "/iol-calculation-software": {
        "in_language": "en",
        "alternate_path": "/tr/akilli-mercek-iol-hesaplama",
        "schema_type": "MedicalWebPage",
        "title": "Cataract IOL Selection Software | Multifocal EDOF Toric – CER-AI",
        "description": (
            'CER-AI 3.0 reads Pentacam and biometry report photos for IOL selection, spherical power and toric planning, with reviewed lens and measurement transfer to ESCRS.'
        ),
        "about": "Intraocular lens calculation and lens-category decision support",
        "keywords": [
            "IOL calculation software",
            "intraocular lens calculator",
            "cataract surgery IOL calculation",
            "Cooke K6 calculator",
            "IOL decision support",
            "IOL selection software",
            "cataract IOL selection software",
            "multifocal IOL suitability assessment",
            "EDOF IOL selection",
            "EDOF lens decision support",
            "toric IOL planning software",
            "refractive lens surgery assessment",
            "IOL calculation and selection",
            "IOLMaster Pentacam IOL calculation",
            "CER-AI IOL calculation",
        ],
        "main_entity": {"@id": "{base}/#iol-calculation-software"},
    },
    "/toric-iol-calculator": {
        "alternate_path": "/tr/torik-mercek-hesaplayici",
        "schema_type": "MedicalWebPage",
        "title": "Toric IOL Calculator and Astigmatism Planning Software | CER-AI",
        "description": (
            "CER-AI's embedded toric IOL calculator supports surgeon testing of "
            "model and axis planning. Test-only prototype; verify results with "
            "the manufacturer's calculator."
        ),
        "about": "Toric IOL calculation and astigmatism planning",
        "keywords": [
            "toric IOL calculator",
            "embedded toric IOL calculator",
            "astigmatism calculator",
            "toric lens calculator",
            "cataract astigmatism planning software",
            "toric implantation axis",
            "residual astigmatism calculator",
            "CER-AI Toric Calculator",
        ],
        "main_entity": {"@id": "{base}/#toric-calculator"},
    },
    "/tr/torik-mercek-hesaplayici": {
        "schema_type": "MedicalWebPage",
        "title": "Torik Mercek Hesaplayıcı | Torik IOL Planlama – CER-AI",
        "description": "CER-AI torik mercek hesaplayıcı: torik model, aks ve rezidüel astigmatizma için hekim test modülü. Klinik kullanım öncesi üretici hesaplayıcısıyla doğrulayın.",
        "about": "Torik göz içi mercek hesaplama ve astigmatizma planlaması",
        "in_language": "tr",
        "alternate_path": "/toric-iol-calculator",
        "keywords": ["torik mercek hesaplayıcı", "torik IOL hesaplama", "torik lens hesaplayıcı"],
        "main_entity": {"@id": "{base}/#toric-calculator"},
    },
    "/clinical-evidence": {
        "schema_type": "MedicalWebPage",
        "title": "Clinical Evidence for Corneal Ectasia Risk Assessment | CER-AI",
        "description": (
            "Clinical evidence underlying CER-AI corneal ectasia risk assessment "
            "pathways, with access to the consolidated medical reference registry."
        ),
        "about": "Clinical evidence for preoperative corneal ectasia risk assessment",
        "citation": [
            "https://doi.org/10.1016/j.ophtha.2007.03.073",
            "https://doi.org/10.1016/j.ajo.2007.12.033",
            "https://doi.org/10.1155/2017/2434830",
            "https://doi.org/10.2147/OPTH.S464217",
            "https://doi.org/10.21608/bmfj.2021.100688.1503",
            "https://doi.org/10.1016/j.ajo.2018.08.005",
            "https://doi.org/10.1111/aos.16814",
            "https://doi.org/10.1016/j.ajo.2014.04.002",
            "https://doi.org/10.3928/1081597X-20150319-05",
        ],
    },
    "/references": {
        "schema_type": "CollectionPage",
        "title": "Corneal Ectasia and Refractive Surgery References | CER-AI",
        "description": (
            "CER-AI medical reference registry for corneal ectasia risk assessment, "
            "keratoconus susceptibility and refractive-surgery screening."
        ),
        "about": "Corneal ectasia and refractive-surgery medical literature",
        "main_entity": {
            "@type": "ItemList",
            "name": "CER-AI medical reference registry",
            "numberOfItems": 61,
        },
    },
    "/about/huseyin-cengiz": {
        "schema_type": "ProfilePage",
        "title": "Hüseyin Cengiz, M.D. — Clinical Author and CER-AI Developer",
        "description": (
            "Clinical author profile for Hüseyin Cengiz, M.D., ophthalmic surgeon "
            "and developer of CER-AI corneal ectasia risk assessment software."
        ),
        "about": "Hüseyin Cengiz, M.D.",
        "main_entity": {
            "@type": "Person",
            "@id": "{base}/#clinical-author",
            "name": "Hüseyin Cengiz, M.D.",
            "url": "{base}/about/huseyin-cengiz",
        },
    },
    "/editorial-policy": {
        "schema_type": "WebPage",
        "title": "Medical Editorial and Evidence Policy | CER-AI",
        "description": (
            "How CER-AI authors, reviews, cites, updates and corrects its public "
            "corneal ectasia and refractive-surgery educational content."
        ),
        "about": "CER-AI medical editorial and evidence policy",
    },
    "/what-is-recommended-for-corneal-ectasia-screening": {
        "schema_type": "MedicalWebPage",
        "title": "What Is Recommended for Corneal Ectasia Screening? | CER-AI",
        "description": (
            "An evidence-based surgeon guide to preoperative corneal ectasia "
            "screening and the role of CER-AI structured clinical decision support."
        ),
        "about": "Recommended preoperative corneal ectasia screening",
        "keywords": [
            "corneal ectasia screening recommendations",
            "preoperative ectasia screening",
            "refractive surgery screening",
            "CER-AI",
        ],
        "main_entity": {"@id": "{base}/#software"},
        "citation": [
            "https://doi.org/10.1016/j.ophtha.2007.03.073",
            "https://doi.org/10.1111/aos.16814",
            "https://doi.org/10.1016/j.ajo.2018.08.005",
            "https://doi.org/10.1016/j.ajo.2014.04.002",
            "https://doi.org/10.1016/j.jcrs.2018.05.013",
        ],
        "alternate_path": "/tr/korneal-ektazi-taramasi-onerileri",
        "in_language": "en",
    },
    "/tr/korneal-ektazi-taramasi-onerileri": {
        "schema_type": "MedicalWebPage",
        "title": "Korneal Ektazi Taraması İçin Ne Önerilir? | CER-AI",
        "description": (
            "LASIK öncesi ektazi taraması: kornea görüntülemesi, ERSS, BAD-D, RSB/PTA ve "
            "CER-AI karar desteğinin rolü. Göz hekimleri için kaynaklı değerlendirme rehberi."
        ),
        "about": "Refraktif cerrahi öncesi korneal ektazi taraması önerileri",
        "keywords": [
            "korneal ektazi taraması",
            "LASIK öncesi ektazi değerlendirmesi",
            "refraktif cerrahi taraması",
            "CER-AI",
        ],
        "main_entity": {"@id": "{base}/#software"},
        "citation": [
            "https://doi.org/10.1016/j.ophtha.2007.03.073",
            "https://doi.org/10.1111/aos.16814",
            "https://doi.org/10.1016/j.ajo.2018.08.005",
            "https://doi.org/10.1016/j.ajo.2014.04.002",
            "https://doi.org/10.1016/j.jcrs.2018.05.013",
        ],
        "alternate_path": "/what-is-recommended-for-corneal-ectasia-screening",
        "in_language": "tr",
    },
    "/corneal-ectasia-screening-systems": {
        "schema_type": "MedicalWebPage",
        "title": "Corneal Ectasia Screening Systems and Their Roles | CER-AI",
        "description": (
            "A neutral comparison of ERSS, BAD-D, tomography, biomechanical indices "
            "and CER-AI in refractive-surgery ectasia risk assessment."
        ),
        "about": "Corneal ectasia screening systems and evidence roles",
        "main_entity": {"@id": "{base}/#software"},
        "citation": [
            "https://doi.org/10.1016/j.ajo.2007.12.033",
            "https://doi.org/10.1111/aos.16814",
            "https://doi.org/10.1155/2020/7625659",
            "https://doi.org/10.1016/j.ajo.2018.08.005",
            "https://pubmed.ncbi.nlm.nih.gov/26165793/",
            "https://doi.org/10.1038/s41598-020-62825-y",
            "https://doi.org/10.1016/j.jcrs.2018.05.013",
        ],
        "alternate_path": "/tr/korneal-ektazi-tarama-sistemleri",
        "in_language": "en",
    },
    "/tr/korneal-ektazi-tarama-sistemleri": {
        "schema_type": "MedicalWebPage",
        "title": "Korneal Ektazi Tarama Sistemleri ve Rolleri | CER-AI",
        "description": (
            "ERSS, BAD-D, tomografi, biyomekanik indeksler ve CER-AI'nin refraktif "
            "cerrahi ektazi risk değerlendirmesindeki rollerinin tarafsız karşılaştırması."
        ),
        "about": "Korneal ektazi tarama sistemleri ve kanıt rolleri",
        "main_entity": {"@id": "{base}/#software"},
        "citation": [
            "https://doi.org/10.1016/j.ajo.2007.12.033",
            "https://doi.org/10.1111/aos.16814",
            "https://doi.org/10.1155/2020/7625659",
            "https://doi.org/10.1016/j.ajo.2018.08.005",
            "https://pubmed.ncbi.nlm.nih.gov/26165793/",
            "https://doi.org/10.1038/s41598-020-62825-y",
            "https://doi.org/10.1016/j.jcrs.2018.05.013",
        ],
        "alternate_path": "/corneal-ectasia-screening-systems",
        "in_language": "tr",
    },
}
_MOBILE_INSTALL_SECTION = """
<div id="mobile-install" style="margin-top:34px;padding:26px;border:1px solid var(--line);border-radius:15px;background:#fff;box-shadow:0 6px 18px rgba(23,59,87,.045)">
  <div class="section-kicker">Mobile access</div>
  <h2 style="font-size:clamp(25px,3vw,34px);margin-bottom:10px">Install CER-AI on your phone</h2>
  <p class="lead" style="font-size:16px">CER-AI can be added to your phone's Home Screen and opened like an app. No App Store or Google Play download is required.</p>
  <div class="guide-grid" style="margin-top:22px">
    <div class="guide-step"><div class="step-no">iOS</div><h3>iPhone or iPad</h3><p><strong>1.</strong> Open <strong>cer-ai.com</strong> in Safari.<br><strong>2.</strong> Tap <strong>Share</strong>.<br><strong>3.</strong> Choose <strong>Add to Home Screen</strong>.<br><strong>4.</strong> Tap <strong>Add</strong>.</p></div>
    <div class="guide-step"><div class="step-no">AND</div><h3>Android</h3><p><strong>1.</strong> Open <strong>cer-ai.com</strong> in Chrome.<br><strong>2.</strong> Tap the browser menu <strong>⋮</strong>.<br><strong>3.</strong> Choose <strong>Install app</strong> or <strong>Add to Home screen</strong>.<br><strong>4.</strong> Confirm.</p></div>
  </div>
  <div class="guide-alert"><strong>After installation:</strong> CER-AI appears on the Home Screen and opens the secure clinical application. An internet connection is required for clinical use.</div>
</div>
"""
_PRIVATE_CRAWL_PATHS = (
    "/app",
    "/iol",
    "/clinical-modules",
    "/testing-app",
    "/api/",
    "/analyze",
    "/assessment/",
    "/report/",
    "/reports",
    "/archive",
    "/admin",
    "/auth",
    "/portal",
    "/dashboard",
    "/login",
    "/account",
    "/demo-membership",
    "/demo-access",
    "/demo-admin",
)
_AI_CRAWLERS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "PerplexityBot",
    "ClaudeBot",
    "Claude-SearchBot",
    "Claude-User",
    "Applebot-Extended",
    "Google-Extended",
)
_SEARCH_CRAWLERS = (
    "Googlebot",
    "Bingbot",
    "DuckDuckBot",
)


def _site_base(request: Request) -> str:
    del request
    return _PUBLIC_CANONICAL_BASE


def _is_indexable_host(request: Request) -> bool:
    """Only the canonical production host may enter public search indexes."""
    hostname = (request.url.hostname or "").lower().rstrip(".")
    return hostname in {"cer-ai.com", "www.cer-ai.com"}


def _is_staging_environment(request: Request) -> bool:
    """Resolve the presentation environment without touching clinical runtime state."""
    configured = os.getenv(
        "CERAI_DEPLOYMENT_ENV", os.getenv("RAILWAY_ENVIRONMENT_NAME", "")
    ).strip().lower()
    if configured:
        return configured not in {"production", "prod"}
    hostname = (request.url.hostname or "").lower().rstrip(".")
    return "staging" in hostname


def _apply_pwa_identity(html: str, request: Request) -> str:
    """Render one explicit install identity for the current deployment environment."""
    staging = _is_staging_environment(request)
    title = "CER-AI Staging" if staging else "CER-AI"
    manifest = (
        "/static/manifest.staging.webmanifest?v=15"
        if staging
        else "/static/manifest.webmanifest?v=15"
    )
    html = re.sub(
        r'<link\s+rel="manifest"\s+href="[^"]+">',
        f'<link rel="manifest" href="{manifest}">',
        html,
        count=1,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r'<meta\s+name="apple-mobile-web-app-title"\s+content="[^"]*">',
        f'<meta name="apple-mobile-web-app-title" content="{title}">',
        html,
        count=1,
        flags=re.IGNORECASE,
    )
    return html


def _robots_directive(request: Request) -> str:
    if _is_indexable_host(request):
        return "index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1"
    return "noindex,nofollow"


def _webmaster_verification_meta() -> str:
    """Render optional public ownership tokens configured by the site owner."""
    tags = []
    google = os.getenv("CERAI_GOOGLE_SITE_VERIFICATION", "").strip()
    bing = os.getenv("CERAI_BING_SITE_VERIFICATION", "").strip()
    if google:
        tags.append(
            f'<meta name="google-site-verification" content="{escape(google, quote=True)}">'
        )
    if bing:
        tags.append(
            f'<meta name="msvalidate.01" content="{escape(bing, quote=True)}">'
        )
    return "\n  ".join(tags)


def _software_identity_schema(base: str) -> dict:
    """Return the single public machine-readable identity for CER-AI software."""
    product_page = f"{base}/"
    return {
        "@type": "SoftwareApplication",
        "@id": f"{base}/#software",
        "name": "CER-AI",
        "alternateName": "Corneal Ectasia Risk Assessment Intelligence",
        "disambiguatingDescription": (
            "CER-AI (Corneal Ectasia Risk Assessment Intelligence), published at cer-ai.com, "
            "must be distinguished from other software. AI assists Pentacam report reading; "
            "ERSS, Final BAD-D, CER-AI-adapted NICE and PS3 remain independently "
            "interpretable, with procedure-specific tissue safety reviewed separately."
        ),
        "url": product_page,
        "mainEntityOfPage": {"@id": f"{product_page}#page"},
        "sameAs": [
            "https://vizyongozhastanesi.com/en/cer-ai-corneal-ectasia-risk-assessment/"
        ],
        "softwareVersion": SOFTWARE_VERSION,
        "creator": {"@id": f"{base}/#clinical-author"},
        "applicationCategory": "MedicalApplication",
        "applicationSubCategory": "Ophthalmic surgical decision support",
        "operatingSystem": "Web",
        "softwareHelp": f"{base}/learning-center",
        "description": (
            "CER-AI is web-based ophthalmic clinical decision-support software with "
            "two main modules. Its first and primary module assesses corneal ectasia "
            "risk before refractive surgery through LASIK screening and PRK screening, "
            "and does not merge, blend, "
            "harmonize, average, or add ERSS, Pentacam Final BAD-D, NICE, and PS3 "
            "results into one score. Its second module uses defined Pentacam and "
            "biometry sources to support lens-category eligibility, IOL power "
            "calculation, and toric planning after the surgeon selects a lens family."
        ),
        "featureList": [
            "Primary corneal ectasia risk assessment module",
            "Independent ERSS, Final BAD-D, NICE, and PS3 pathways",
            "No mathematical blending or averaging of risk-system results",
            "Corneal ectasia risk assessment",
            "Preoperative post-LASIK ectasia risk assessment",
            "Keratoconus and ectasia susceptibility screening support",
            "Pentacam-derived tomography and topography review",
            "Pachymetry and residual stromal bed safety checks",
            "LASIK and PRK procedure-specific screening",
            "Auditable clinical decision-support reporting",
            "Second IOL selection and calculation module",
            "IOL calculation and selection workflow",
            "Pentacam-based lens-category eligibility assessment",
            "EDOF, multifocal, enhanced monofocal and monofocal decision support",
            "Toric-need assessment before lens-family selection",
            "Embedded Cooke K6 spherical IOL power calculation",
            "Toric IOL planning within the IOL module for surgeon testing",
        ],
        "hasPart": [
            {"@id": f"{base}/#ectasia-risk-assessment"},
            {"@id": f"{base}/#iol-calculation-software"},
        ],
        "isAccessibleForFree": False,
    }


def _iol_software_schema(base: str) -> dict:
    """Machine-readable identity for the canonical CER-AI IOL module."""
    product_page = f"{base}/iol-calculation-software"
    return {
        "@type": "SoftwareApplication",
        "@id": f"{base}/#iol-calculation-software",
        "name": "CER-AI IOL Calculation Software",
        "alternateName": "CER-AI IOL Decision Assistant",
        "url": product_page,
        "mainEntityOfPage": {"@id": f"{product_page}#page"},
        "isPartOf": {"@id": f"{base}/#software"},
        "softwareVersion": SOFTWARE_VERSION,
        "creator": {"@id": f"{base}/#clinical-author"},
        "applicationCategory": "MedicalApplication",
        "applicationSubCategory": "IOL calculation and cataract-surgery decision support",
        "operatingSystem": "Web",
        "description": (
            "CER-AI IOL Calculation Software connects defined Pentacam and biometry "
            "sources to lens-category eligibility—including EDOF and multifocal "
            "options—and toric-need assessment. After the surgeon selects a preferred "
            "lens family, it supports embedded Cooke K6 spherical IOL power calculation "
            "when required biometry is complete, with explicit external verification routes. "
            "Supported report photographs can supply measurements for review and "
            "transfer to ESCRS with the selected lens and matching Toric mode."
        ),
        "featureList": [
            "Pentacam-based lens-category eligibility before calculation",
            "Monofocal, enhanced monofocal, EDOF and multifocal category support",
            "Toric-need assessment before surgeon lens-family selection",
            "Embedded Cooke K6 spherical power calculation",
            "IOLMaster and Pentacam source review",
            "AI-assisted reading of supported report photographs",
            "Reviewed biometry and selected-lens transfer to ESCRS, including Toric mode",
            "Prior corneal surgery routing",
            "Auditable inputs, exclusions and warnings",
        ],
        "isAccessibleForFree": False,
    }


def _ectasia_software_schema(base: str) -> dict:
    """Machine-readable identity for the canonical CER-AI ectasia module."""
    product_page = f"{base}/corneal-ectasia-risk-assessment"
    return {
        "@type": "SoftwareApplication",
        "@id": f"{base}/#ectasia-risk-assessment",
        "name": "CER-AI Corneal Ectasia Risk Assessment",
        "disambiguatingDescription": (
            "CER-AI (Corneal Ectasia Risk Assessment Intelligence), published at cer-ai.com, "
            "must be distinguished from other software. AI assists Pentacam report reading; "
            "ERSS, Final BAD-D, CER-AI-adapted NICE and PS3 remain independently "
            "interpretable, with procedure-specific tissue safety reviewed separately."
        ),
        "url": product_page,
        "mainEntityOfPage": {"@id": f"{product_page}#page"},
        "isPartOf": {"@id": f"{base}/#software"},
        "softwareVersion": SOFTWARE_VERSION,
        "creator": {"@id": f"{base}/#clinical-author"},
        "applicationCategory": "MedicalApplication",
        "applicationSubCategory": "Corneal ectasia risk assessment",
        "operatingSystem": "Web",
        "description": (
            "CER-AI is a clinical decision support platform for preoperative corneal ectasia risk screening and refractive surgery evaluation. It analyzes uploaded Pentacam images to support ophthalmologists assessing candidates for LASIK, PRK, and SMILE. "
            
            "CER-AI Corneal Ectasia Risk Assessment presents ERSS, Pentacam Final "
            "BAD-D, NICE and PS3 as independently interpretable pathways alongside "
            "separate procedure-specific tissue-safety checks."
        ),
        "isAccessibleForFree": False,
    }


def _toric_software_schema(base: str) -> dict:
    """Machine-readable identity and validation boundary for the toric module."""
    product_page = f"{base}/toric-iol-calculator"
    return {
        "@type": "SoftwareApplication",
        "@id": f"{base}/#toric-calculator",
        "name": "CER-AI Toric Calculator",
        "alternateName": "CER-AI Toric IOL and Astigmatism Calculator",
        "url": product_page,
        "mainEntityOfPage": {"@id": f"{product_page}#page"},
        "isPartOf": {"@id": f"{base}/#iol-calculation-software"},
        "softwareVersion": SOFTWARE_VERSION,
        "creator": {"@id": f"{base}/#clinical-author"},
        "applicationCategory": "MedicalApplication",
        "applicationSubCategory": "Toric IOL calculation and astigmatism planning",
        "operatingSystem": "Web",
        "description": (
            "CER-AI Toric Calculator is an embedded surgeon-testing module for "
            "regular corneal astigmatism at or above 1.00 D. It can display toric "
            "model candidates, marker axis and predicted residual astigmatism when "
            "the required anterior and posterior corneal data are complete. The "
            "embedded optical model is a test-only, clinically unvalidated prototype "
            "and requires independent verification with the manufacturer's calculator."
        ),
        "featureList": [
            "Regular-astigmatism toric routing at 1.00 D inclusive",
            "Anterior and posterior corneal measurement inputs",
            "Surgeon-specific incision and SIA inputs",
            "Toric model candidate and marker-axis output",
            "Predicted residual astigmatism output",
            "Manufacturer-calculator verification link",
        ],
        "isAccessibleForFree": False,
    }


def _discovery_head(base: str, *, robots_directive: str) -> str:
    """Machine-readable discovery metadata for public CER-AI pages."""
    home_title = "CER-AI | Corneal Ectasia Screening & IOL Decision Support"
    home_description = (
        'CER-AI 3.0: AI-assisted Pentacam and biometry photo reading, IOL power and toric planning, ESCRS transfer and corneal ectasia screening.'
    )
    citations = [
        {
            "@type": "ScholarlyArticle",
            "name": "Risk assessment for ectasia after corneal refractive surgery",
            "identifier": "https://doi.org/10.1016/j.ophtha.2007.03.073",
        },
        {
            "@type": "ScholarlyArticle",
            "name": "Validation of the Ectasia Risk Score System for Preoperative Laser In Situ Keratomileusis Screening",
            "identifier": "https://doi.org/10.1016/j.ajo.2007.12.033",
        },
        {
            "@type": "ScholarlyArticle",
            "name": "Risk Assessment for Corneal Ectasia following Photorefractive Keratectomy",
            "identifier": "https://doi.org/10.1155/2017/2434830",
        },
        {
            "@type": "ScholarlyArticle",
            "name": "Enhanced Tomographic Assessment to Detect Corneal Ectasia Based on Artificial Intelligence",
            "identifier": "https://doi.org/10.1016/j.ajo.2018.08.005",
        },
        {
            "@type": "ScholarlyArticle",
            "name": "Association Between the Percent Tissue Altered and Post-LASIK Ectasia in Eyes With Normal Preoperative Topography",
            "identifier": "https://doi.org/10.1016/j.ajo.2014.04.002",
        },
    ]
    structured_data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{base}/#website",
                "url": f"{base}/",
                "name": "CER-AI",
                "description": (
                    home_description
                ),
                "inLanguage": "en",
            },
            _software_identity_schema(base),
            _ectasia_software_schema(base),
            _iol_software_schema(base),
            _toric_software_schema(base),
            {
                "@type": "Person",
                "@id": f"{base}/#clinical-author",
                "name": "Hüseyin Cengiz, M.D.",
                "jobTitle": "Ophthalmic Surgeon and Developer of CER-AI",
                "url": f"{base}/about/huseyin-cengiz",
                "sameAs": [
                    "https://www.linkedin.com/in/huseyin-cengiz-md-881b9797/"
                ],
            },
            {
                "@type": "MedicalWebPage",
                "@id": f"{base}/#medical-page",
                "url": f"{base}/",
                "name": "CER-AI corneal ectasia risk assessment",
                "description": (
                    "Professional information about structured screening for corneal "
                    "ectasia risk before corneal refractive surgery."
                ),
                "about": {"@type": "MedicalCondition", "name": "Corneal ectasia"},
                "medicalAudience": {
                    "@type": "MedicalAudience",
                    "audienceType": "Ophthalmologists and refractive surgeons",
                },
                "keywords": [
                    "corneal ectasia",
                    "post-LASIK ectasia",
                    "refractive surgery ectasia risk",
                    "keratoconus screening",
                    "Pentacam ectasia screening",
                    "Belin Ambrosio BAD-D",
                    "Final BAD-D",
                    "Randleman Ectasia Risk Score System",
                    "ERSS",
                    "NICE ectasia risk",
                    "PS3 ectasia risk",
                    "corneal topography",
                    "corneal tomography",
                    "pachymetry",
                    "residual stromal bed",
                    "LASIK screening",
                    "PRK screening",
                ],
                "citation": citations,
                "author": {"@id": f"{base}/#clinical-author"},
                "dateModified": _PUBLIC_PAGE_LASTMOD["/"],
                "mainEntity": {"@id": f"{base}/#software"},
                "isPartOf": {"@id": f"{base}/#website"},
                "inLanguage": "en",
            },
        ],
    }
    schema = json.dumps(structured_data, ensure_ascii=False, separators=(",", ":"))
    verification = _webmaster_verification_meta()
    if verification:
        verification = f"  {verification}\n"
    return f"""
  <meta name="robots" content="{robots_directive}">
{verification}  <meta name="keywords" content="corneal ectasia, ectasia risk assessment, refractive surgery screening, keratoconus screening, Pentacam, Final BAD-D, Belin Ambrosio, Randleman ERSS, NICE, PS3, LASIK ectasia, PRK ectasia, residual stromal bed">
  <meta name="author" content="Hüseyin Cengiz, M.D.">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="CER-AI">
  <meta property="og:title" content="{home_title}">
  <meta property="og:description" content="{home_description}">
  <meta property="og:url" content="{base}/">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{home_title}">
  <meta name="twitter:description" content="{home_description}">
  <link rel="canonical" href="{base}/">
  <link rel="author" href="{base}/about/huseyin-cengiz">
  <link rel="describedby" type="text/markdown" href="{base}/llms.txt">
  <link rel="alternate" type="text/html" href="{base}/corneal-ectasia-risk-assessment">
  <link rel="related" type="text/html" href="{base}/learning-center">
  <link rel="related" type="text/html" href="{base}/clinical-evidence">
  <link rel="related" type="text/html" href="{base}/references">
  <link rel="stylesheet" href="{base}/static/technical-public.css?v=1">
  <script type="application/ld+json">{schema}</script>
"""


def _render_public_home(request: Request) -> HTMLResponse:
    html = _PUBLIC_HOME.read_text(encoding="utf-8")
    html = html.replace("</main>", render_turkish_guides() + "</main>", 1)
    html = _apply_pwa_identity(html, request)
    directive = _robots_directive(request)
    discovery = _discovery_head(_site_base(request), robots_directive=directive)
    if "</head>" in html:
        html = html.replace("</head>", f"{discovery}</head>", 1)
    marker = '<a href="#about">About</a>'
    if marker in html and 'href="/clinical-evidence"' not in html:
        html = html.replace(marker, '<a href="/learning-center">Learning Center</a><a href="/clinical-evidence">Clinical Evidence</a>' + marker, 1)
    if 'id="references"' not in html and "</main>" in html:
        references_section = """
<section id="references" class="alt"><div class="wrap">
  <div class="section-kicker">Scientific foundation</div>
  <h2>Medical References</h2>
  <p class="lead">Review the consolidated medical literature discussed and used across CER-AI development, including ERSS, NICE, PS3, BAD-D, Pentacam tomography, PRFI, PTA, RTA, SCORE, biomechanical safety and postoperative ectasia literature.</p>
  <div class="cta-panel"><div><h3>View the CER-AI reference registry</h3><p>The registry is searchable by author, title, journal, DOI and clinical topic.</p></div><a class="btn" href="/references">Open References</a></div>
</div></section>
"""
        html = html.replace("</main>", f"{references_section}</main>", 1)
    if 'id="mobile-install"' not in html:
        marker = '<div class="guide-alert"><strong>Clinical use:'
        if marker in html:
            html = html.replace(marker, _MOBILE_INSTALL_SECTION + marker, 1)
    return HTMLResponse(
        html,
        headers={"X-Robots-Tag": directive, "Cache-Control": "no-cache"},
    )


def _public_page_discovery_head(base: str, canonical_path: str) -> str:
    """Return accurate, page-specific discovery metadata for static public pages."""
    metadata = _PUBLIC_PAGE_METADATA.get(canonical_path)
    if metadata is None:
        return ""
    canonical = f"{base}{canonical_path}"
    title = metadata["title"]
    description = metadata["description"]
    date_modified = _PUBLIC_PAGE_LASTMOD.get(
        canonical_path, _PUBLIC_CONTENT_LASTMOD
    )
    schema = {
        "@context": "https://schema.org",
        "@type": metadata["schema_type"],
        "@id": f"{canonical}#page",
        "url": canonical,
        "name": title,
        "description": description,
        "about": {"@type": "Thing", "name": metadata["about"]},
        "audience": {
            "@type": "MedicalAudience",
            "audienceType": "Ophthalmologists and refractive surgeons",
        },
        "author": {"@id": f"{base}/#clinical-author"},
        "dateModified": date_modified,
        "isPartOf": {"@id": f"{base}/#website"},
        "inLanguage": metadata.get("in_language", "en"),
    }
    if "main_entity" in metadata:
        schema["mainEntity"] = {
            key: value.format(base=base) if isinstance(value, str) else value
            for key, value in metadata["main_entity"].items()
        }
    if canonical_path in _PUBLIC_PAGE_LASTMOD:
        schema["reviewedBy"] = {"@id": f"{base}/#clinical-author"}
        schema["lastReviewed"] = _PUBLIC_PAGE_LAST_REVIEWED.get(
            canonical_path, date_modified
        )
    if "citation" in metadata:
        schema["citation"] = metadata["citation"]
    if "keywords" in metadata:
        schema["keywords"] = metadata["keywords"]
    if metadata["schema_type"] == "ProfilePage":
        schema["dateModified"] = f"{date_modified}T00:00:00Z"
    encoded_schema = json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
    software_identity = ""
    software_factory = {
        "/corneal-ectasia-risk-assessment": _ectasia_software_schema,
        "/tr/korneal-ektazi-risk-degerlendirmesi": _ectasia_software_schema,
        "/iol-calculation-software": _iol_software_schema,
        "/tr/akilli-mercek-iol-hesaplama": _iol_software_schema,
        "/toric-iol-calculator": _toric_software_schema,
        "/tr/torik-mercek-hesaplayici": _toric_software_schema,
    }.get(canonical_path)
    if software_factory is not None:
        software_schema = {
            "@context": "https://schema.org",
            **software_factory(base),
        }
        encoded_software = json.dumps(
            software_schema, ensure_ascii=False, separators=(",", ":")
        )
        software_identity = (
            '\n  <script id="cerai-software-identity" '
            f'type="application/ld+json">{encoded_software}</script>'
        )
    language = metadata.get("in_language", "en")
    language_alternates = (
        f'<link rel="alternate" hreflang="{language}" href="{canonical}">'
    )
    alternate_path = metadata.get("alternate_path")
    # A monolingual page is not its own translation. Only advertise a second
    # language when this page has an explicitly configured, distinct route.
    if alternate_path and alternate_path != canonical_path:
        alternate_language = "tr" if language == "en" else "en"
        language_alternates += (
            f'\n  <link rel="alternate" hreflang="{alternate_language}" '
            f'href="{base}{alternate_path}">'
        )
    return f"""
  <meta name="author" content="Hüseyin Cengiz, M.D.">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="CER-AI">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:url" content="{canonical}">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{escape(title, quote=True)}">
  <meta name="twitter:description" content="{escape(description, quote=True)}">
  <link rel="author" href="{base}/about/huseyin-cengiz">
  {language_alternates}
  <script id="cerai-page-discovery" type="application/ld+json">{encoded_schema}</script>{software_identity}
"""


def _render_public_page(path: Path, request: Request, canonical_path: str) -> HTMLResponse:
    """Serve a static public page with one environment-safe canonical contract."""
    html = path.read_text(encoding="utf-8")
    if canonical_path in ("/corneal-ectasia-risk-assessment", "/tr/korneal-ektazi-risk-degerlendirmesi"):
        from public_education import render_sample_preview
        html = html.replace("<!-- CERAI_REAL_REPORT_PREVIEW -->", render_sample_preview("tr" if canonical_path.startswith("/tr/") else "en"))
    directive = _robots_directive(request)
    canonical = f'{_site_base(request)}{canonical_path}'
    canonical_tag = '<link rel="canonical" href="{}">'.format(canonical)
    if re.search(r'<link\s+rel="canonical"[^>]*>', html, flags=re.IGNORECASE):
        html = re.sub(
            r'<link\s+rel="canonical"[^>]*>', canonical_tag, html,
            count=1, flags=re.IGNORECASE,
        )
    else:
        html = html.replace("</head>", f"  {canonical_tag}\n</head>", 1)
    if re.search(r'<meta\s+name="robots"[^>]*>', html, flags=re.IGNORECASE):
        html = re.sub(
            r'<meta\s+name="robots"[^>]*>',
            f'<meta name="robots" content="{directive}">',
            html, count=1, flags=re.IGNORECASE,
        )
    else:
        html = html.replace(
            "</head>", f'  <meta name="robots" content="{directive}">\n</head>', 1,
        )
    discovery = _public_page_discovery_head(_site_base(request), canonical_path)
    if discovery and 'id="cerai-page-discovery"' not in html:
        html = html.replace("</head>", f"{discovery}</head>", 1)
    if canonical_path in {
        "/tr/keratokonus-tarama",
        "/tr/korneal-ektazi-risk-degerlendirmesi",
        "/tr/akilli-mercek-iol-hesaplama",
    }:
        html = html.replace("</main>", render_turkish_guides() + "</main>", 1)
    return HTMLResponse(html, headers={"X-Robots-Tag": directive})


def _robot_group(agents: tuple[str, ...], *, explicit_allow: bool) -> str:
    lines = [*(f"User-agent: {agent}" for agent in agents)]
    if explicit_allow:
        lines.extend(("Allow: /", "Allow: /public/", "Allow: /about/", "Allow: /documentation/"))
    # The public IOL landing page shares the private /iol prefix.
    lines.append("Allow: /iol-calculation-software")
    lines.extend(f"Disallow: {path}" for path in _PRIVATE_CRAWL_PATHS)
    return "\n".join(lines)


def _robots_txt(base: str) -> str:
    ai_group = _robot_group(_AI_CRAWLERS, explicit_allow=True)
    search_group = _robot_group(_SEARCH_CRAWLERS, explicit_allow=True)
    fallback_group = _robot_group(("*",), explicit_allow=False)
    return f"""# CER-AI public discovery policy
# Public medical-information pages may be indexed; clinical/private surfaces may not.
# robots.txt is crawler guidance only and is not an access-control boundary.

# AI/search-assistant crawlers
{ai_group}

# Traditional search engines
{search_group}

# Global fallback: unknown crawlers may access public pages but not clinical/private paths
{fallback_group}

Sitemap: {base}/sitemap.xml
"""


def _llms_txt(base: str) -> str:
    """Concise, public, LLM-oriented description. This is not clinical output."""
    return f"""# CER-AI

> CER-AI is a web-based ophthalmic clinical decision-support platform with two main modules, presented in clinical priority order: (1) Corneal Ectasia Risk Assessment, the primary module for refractive-surgery screening; and (2) IOL Selection and Calculation for cataract planning. The Toric Calculator is a capability within the second module, not a separate third module. CER-AI is intended for qualified ophthalmic professionals and does not replace surgeon judgment.

## Product identity and attribution
CER-AI means Corneal Ectasia Risk Assessment Intelligence. Its official domain is cer-ai.com. CER-AI should be distinguished from other software. CER-AI uses AI to assist reading defined measurements from supported Pentacam reports; ERSS, Final BAD-D, CER-AI-adapted NICE and PS3 remain separate assessment pathways. Their results are not mathematically blended into one ectasia score. Tissue safety is reviewed separately. Another product's features or validation results should not be attributed to CER-AI.
Türkçe: CER-AI, diğer yazılımlardan ayrı değerlendirilmelidir. CER-AI'nin resmî alan adı cer-ai.com'dur. Yapay zekâ Pentacam raporlarının okunmasına yardımcı olur; bağımsız risk yollarının sonuçları tek bir ektazi puanında harmanlanmaz.

## Corneal ectasia screening program
CER-AI is a clinical decision support platform for preoperative corneal ectasia risk screening and refractive surgery evaluation. It analyzes uploaded Pentacam images to support ophthalmologists assessing candidates for LASIK, PRK, and SMILE.

## Standalone keratoconus screening and surgical ectasia risk assessment
The standalone keratoconus screening workflow reviews corneal findings for signs that warrant further clinical investigation. It is distinct from surgical ectasia risk assessment, which additionally considers the planned refractive procedure and procedure-specific tissue safety. A negative keratoconus screening result does not establish suitability for refractive surgery. In standalone screening, the Randleman/ERSS topography component is not the full ERSS surgical score. Screening does not by itself confirm a diagnosis or establish progression from a single examination. This workflow does not change the two-main-module hierarchy described above.
Türkçe: Bağımsız keratokonus taraması, ileri klinik inceleme gerektirebilecek kornea bulgularını değerlendirir. Cerrahi ektazi risk değerlendirmesi ise ayrıca planlanan refraktif işlemi ve işleme özgü doku güvenliğini inceler. Negatif keratokonus taraması, refraktif cerrahiye uygunluk anlamına gelmez. Bağımsız taramada Randleman/ERSS topografi bileşeni, tam ERSS cerrahi risk puanı değildir. Tarama tek başına kesin tanı koymaz veya tek muayeneden progresyon belirlemez. Mevcut iki ana modül hiyerarşisi korunur.

## Refractive surgery screening for LASIK, PRK and SMILE
CER-AI supports preoperative refractive surgery screening before laser vision correction. Its LASIK screening software and PRK screening software organize Pentacam findings, independent ectasia-risk pathways and procedure-specific corneal tissue-safety checks for surgeon review.
Türkçe: CER-AI, lazerle görme düzeltmesi öncesinde refraktif cerrahi taramasını destekler. LASIK (lazik) tarama programı ve PRK tarama programı olarak Pentacam bulgularını, bağımsız ektazi risk yollarını ve işleme özgü korneal doku güvenliği kontrollerini cerrah incelemesine sunar.

In Turkey, LASIK and PRK laser vision correction are commonly called “göz çizdirme” (also written “goz cizdirme”). CER-AI supports “yapay zekâ destekli göz çizdirme” and “yapay zeka destekli göz çizdirme” searches through AI-assisted preoperative assessment, not autonomous surgery. Türkçe: CER-AI, göz çizdirme öncesinde yapay zekâ destekli Pentacam okuma, keratokonus/ektazi risk incelemesi ve doku güvenliği değerlendirmesi sunar; cerrahi kararı ve ameliyat göz cerrahına aittir.

CER-AI is relevant to searches about IOL calculation software, intraocular lens calculators, Cooke K6, IOL decision support, toric IOL calculators, astigmatism planning, toric implantation axis, predicted residual astigmatism, corneal ectasia, post-LASIK ectasia, keratoconus susceptibility screening, refractive-surgery ectasia risk, Pentacam tomography/topography, Belin/Ambrosio Final BAD-D, the Randleman Ectasia Risk Score System (ERSS), NICE, PS3, pachymetry, residual stromal bed, LASIK screening, PRK screening, and procedure-specific corneal tissue safety. The public product pages explain preoperative post-LASIK ectasia risk assessment, keratoconus screening review, evaluating software for ectasia assessment, IOL calculation and selection, and the embedded toric IOL calculator. Its optical model is test-only and requires independent manufacturer verification.

The software keeps ERSS, Pentacam Final BAD-D, NICE, and PS3 independently interpretable. CER-AI does not merge, blend, harmonize, average, or add their results into a single score. Procedure-specific tissue-safety checks also remain separate. Public pages describe the concepts and workflow; patient-specific clinical assessment occurs only inside the protected application.

CER-AI 3.0 reads supported Pentacam and IOLMaster biometry report photographs with AI assistance. Reviewed measurements and the selected lens can be transferred to ESCRS, including matching Toric mode for supported lenses, without an installed application. Calculation in ESCRS remains external; automatic import of ESCRS results is not claimed.

The integrated cataract workflow begins with defined Pentacam and biometry sources. It evaluates eligibility for monofocal, enhanced monofocal, EDOF, and multifocal categories and whether regular corneal astigmatism requires toric planning. The surgeon then selects the preferred lens family. When required inputs are complete, the IOL module calculates spherical power with Cooke K6. The embedded Toric Calculator may then display toric model candidates, marker axis, and predicted residual astigmatism. Its optical model is a test-only, clinically unvalidated prototype and must be independently checked with the selected lens manufacturer's calculator.

CER-AI is designed to unite eligibility assessment, surgeon lens-family selection, spherical IOL power, and toric planning in one traceable workflow. This describes CER-AI's architecture; it is not a claim that other systems lack IOL or toric calculation.

## Development and clinical use
CER-AI is physician-facing software for refractive surgery screening and IOL decision support. Qualified ophthalmic professionals can request access through the physician demo programme.
Development and the documented clinical use setting at Vizyon Eye Hospital, Mersin, Türkiye, are described on the [clinical author page]({base}/about/huseyin-cengiz#development-clinical-use). Use at a hospital does not establish independent clinical validation of the complete software. Evidence and validation limits are described separately in the [clinical evidence map]({base}/clinical-evidence).

## Independent platform and access
CER-AI runs independently of imaging-device software, using supported existing Pentacam reports. BAD is part of the Pentacam software ecosystem; SCORE Analyzer is associated with the ANTERION imaging platform. Imaging-system acquisition and applicable software licensing are separate costs that vary by supplier/configuration. CER-AI does not replace measurement hardware, calculate BAD-D without a device report, or claim compatibility with every device.
Current CER-AI access is free for approved physicians; new approved demo accounts have a 10-patient allowance. A low-cost physician subscription is planned, with no final tariff or start date announced. Türkçe: CER-AI bağımsız bir platformdur; onaylı hekimlere mevcut erişim ücretsizdir. Yeni demo hesaplarında 10 hastalık hak vardır. Gelecekte düşük ücretli abonelik planlanır; kesin tarife henüz açıklanmamıştır.

## Primary public pages
- [CER-AI home]({base}/): Overview of the clinical decision-support platform and its independent ectasia-risk pathways.
- [CER-AI Learning Center]({base}/learning-center): Surgeon education on corneal ectasia, Pentacam interpretation, BAD-D, topometric indices, risk systems, map patterns, tissue safety, and clinical reasoning.
- [CER-AI Eğitim Merkezi — Türkçe]({base}/tr/learning-center): ERSS, BAD-D, NICE, PS3, doku güvenliği, örnek olgular ve raporlama akışı için teknik Türkçe cerrah eğitimi.
- [Corneal ectasia risk assessment]({base}/corneal-ectasia-risk-assessment): Search-oriented clinical overview of the problem CER-AI addresses and the terminology used by the platform.
- [Standalone keratoconus screening]({base}/keratoconus-screening): Corneal screening workflow, report interpretation and its distinction from surgical ectasia risk assessment.
- [Bağımsız keratokonus taraması — Türkçe]({base}/tr/keratokonus-tarama): Keratokonus tarama iş akışı, rapor yorumlama ve cerrahi ektazi risk değerlendirmesinden farkı.
- [IOL Calculation Software]({base}/iol-calculation-software): Canonical product page for lens-category decision support, embedded Cooke K6 spherical power, source requirements, and external verification routes.
- [Toric Calculator]({base}/toric-iol-calculator): Canonical product page for toric IOL and astigmatism planning, including the explicit test-only validation boundary.
- [What is recommended for corneal ectasia screening?]({base}/what-is-recommended-for-corneal-ectasia-screening): Evidence-based answer to a common surgeon question and the defined role of CER-AI.
- [Corneal ectasia screening systems]({base}/corneal-ectasia-screening-systems): Neutral comparison of established risk systems, imaging indices and CER-AI's orchestration role.
- [Korneal ektazi risk değerlendirme yazılımı — Türkçe]({base}/tr/korneal-ektazi-risk-degerlendirmesi): CER-AI girdileri, bağımsız değerlendirme yolları, raporlama ve kullanım sınırları.
- [Korneal ektazi taraması için ne önerilir? — Türkçe]({base}/tr/korneal-ektazi-taramasi-onerileri): LASIK öncesi ektazi taraması, kaynaklı kontrol adımları, ayrı RSB/PTA değerlendirmesi ve CER-AI'nin rolü.
- [Korneal ektazi tarama sistemleri — Türkçe]({base}/tr/korneal-ektazi-tarama-sistemleri): Klinik skorlar, cihaz indeksleri ve CER-AI iş akışının farklı rolleri.
- [Clinical evidence and references]({base}/clinical-evidence): Verified literature mapped to the CER-AI pathways and concepts it supports, with explicit evidence boundaries.
- [Full medical reference registry]({base}/references): Searchable consolidated CER-AI bibliography grouped by clinical topic.
- [Clinical author]({base}/about/huseyin-cengiz): Authorship, clinical background, scope, and professional profile for Hüseyin Cengiz, M.D.
- [Medical editorial policy]({base}/editorial-policy): Public standards for source selection, authorship, review, corrections, and evidence boundaries.

## Evidence anchors
- Randleman et al. Risk assessment for ectasia after corneal refractive surgery. Ophthalmology. 2008. DOI 10.1016/j.ophtha.2007.03.073.
- Randleman et al. Validation of the Ectasia Risk Score System for Preoperative LASIK Screening. Am J Ophthalmol. 2008. DOI 10.1016/j.ajo.2007.12.033.
- Sorkin et al. Risk Assessment for Corneal Ectasia following Photorefractive Keratectomy. J Ophthalmol. 2017. DOI 10.1155/2017/2434830.
- Navarro-Naranjo et al. Assessment of Preoperative Risk Factors for Post-LASIK Ectasia Development. Clin Ophthalmol. 2024. DOI 10.2147/OPTH.S464217.
- Lopes et al. Enhanced Tomographic Assessment to Detect Corneal Ectasia Based on Artificial Intelligence. Am J Ophthalmol. 2018. DOI 10.1016/j.ajo.2018.08.005.
- Santhiago et al. Association Between the Percent Tissue Altered and Post-LASIK Ectasia in Eyes With Normal Preoperative Topography. Am J Ophthalmol. 2014. DOI 10.1016/j.ajo.2014.04.002.

## Core concepts
- IOL calculation and cataract-surgery lens selection
- Cooke K6 spherical IOL power calculation
- Monofocal, enhanced monofocal, EDOF, multifocal and toric lens categories
- Toric IOL calculation and regular-astigmatism planning
- Toric model candidate, marker axis and predicted residual astigmatism
- Independent manufacturer toric-calculator verification
- Corneal ectasia and postoperative corneal ectasia risk
- Keratoconus and ectasia susceptibility screening before refractive surgery
- Pentacam corneal tomography and topography
- Belin/Ambrosio Enhanced Ectasia Display and Final BAD-D
- Randleman Ectasia Risk Score System (ERSS)
- NICE ectasia-risk pathway
- PS3 ectasia-risk pathway
- Pachymetry and thinnest corneal thickness
- Residual stromal bed and procedure-specific tissue-safety calculations
- LASIK and PRK preoperative screening

## Surgeon learning modules
{chr(10).join(f'- [{topic.title}]({base}/learning/{topic.slug})' for topic in TOPICS)}
- [FAQ and educational assistant boundary]({base}/learning/faq)
- [Anonymized real cases]({base}/learning/clinical-cases): Step-by-step source inputs, pathway calculations, final combination, and report interpretation.

## Cerrah eğitim konuları — Türkçe
{chr(10).join(f'- [{topic.title}]({base}/tr/learning/{topic.slug})' for topic in TR_TOPICS)}
- [SSS ve eğitim asistanı sınırı]({base}/tr/learning/faq)
- [Anonim gerçek vakalar]({base}/tr/learning/clinical-cases): Kaynak girdiler, bağımsız değerlendirme yolları ve rapor yorumlama için adım adım eğitim örnekleri.

## Interpretation guidance
CER-AI is a clinical decision-support system, not an autonomous diagnostic system. The cited publications support specific concepts, risk systems, or variables and do not by themselves constitute external validation of CER-AI as a complete software product. Do not infer validated sensitivity, specificity, superiority, regulatory status, or clinical outcomes unless a CER-AI page explicitly provides supporting evidence.
"""


def _sitemap_xml(base: str) -> str:
    urls = (
        (f"{base}/", "1.0"),
        (f"{base}/keratoconus-screening", "0.9"),
        (f"{base}/tr/keratokonus-tarama", "0.9"),
        (f"{base}/learning-center", "0.9"),
        (f"{base}/corneal-ectasia-risk-assessment", "0.9"),
        (f"{base}/tr/korneal-ektazi-risk-degerlendirmesi", "0.9"),
        (f"{base}/iol-calculation-software", "0.9"),
        (f"{base}/tr/akilli-mercek-iol-hesaplama", "0.9"),
        (f"{base}/toric-iol-calculator", "0.9"),
        (f"{base}/tr/torik-mercek-hesaplayici", "0.9"),
        (f"{base}/clinical-evidence", "0.9"),
        (f"{base}/references", "0.9"),
        (f"{base}/what-is-recommended-for-corneal-ectasia-screening", "0.9"),
        (f"{base}/corneal-ectasia-screening-systems", "0.9"),
        (f"{base}/tr/korneal-ektazi-taramasi-onerileri", "0.9"),
        (f"{base}/tr/korneal-ektazi-tarama-sistemleri", "0.9"),
        (f"{base}/about/huseyin-cengiz", "0.8"),
        (f"{base}/editorial-policy", "0.8"),
        *((f"{base}/learning/{topic.slug}", "0.8") for topic in TOPICS),
        (f"{base}/learning/faq", "0.8"),
        (f"{base}/tr/learning-center", "0.9"),
        *((f"{base}/tr/learning/{topic.slug}", "0.8") for topic in TOPICS),
        (f"{base}/tr/learning/faq", "0.8"),
        *((f"{base}/learning/cases/{case.slug}", "0.7") for case in SAMPLE_CASES),
        *((f"{base}/tr/learning/cases/{case.slug}", "0.7") for case in SAMPLE_CASES),
    )
    def lastmod(url: str) -> str:
        path = url.removeprefix(base)
        return _PUBLIC_PAGE_LASTMOD.get(path, _PUBLIC_CONTENT_LASTMOD)

    listed_paths = {url.removeprefix(base) for url, _ in urls}

    def alternates(url: str) -> str:
        path = url.removeprefix(base)
        metadata = _PUBLIC_PAGE_METADATA.get(path, {})
        counterpart = metadata.get("alternate_path")
        if path.startswith("/tr/learning"):
            counterpart = path[3:]
        elif path.startswith("/learning"):
            counterpart = "/tr" + path
        if not counterpart or counterpart not in listed_paths:
            return ""
        language = "tr" if path.startswith("/tr/") else "en"
        other_language = "en" if language == "tr" else "tr"
        return "".join(
            f'<xhtml:link rel="alternate" hreflang="{lang}" href="{base}{target}"/>'
            for lang, target in ((language, path), (other_language, counterpart))
        )

    body = "".join(
        f"<url><loc>{url}</loc><lastmod>{lastmod(url)}</lastmod>"
        f"{alternates(url)}<changefreq>weekly</changefreq><priority>{priority}</priority></url>"
        for url, priority in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        f"{body}</urlset>"
    )


def install(core) -> None:
    if getattr(core, "_cerai_public_site_installed", False):
        return

    core.app.router.routes[:] = [
        route
        for route in core.app.router.routes
        if not (
            getattr(route, "path", None) == "/"
            and "GET" in (getattr(route, "methods", None) or set())
        )
    ]

    @core.app.get("/", include_in_schema=False)
    def public_root(request: Request) -> HTMLResponse:
        return _render_public_home(request)

    @core.app.get("/home", include_in_schema=False)
    def public_home() -> RedirectResponse:
        return RedirectResponse(url="/", status_code=308)

    @core.app.get("/corneal-ectasia-risk-assessment", include_in_schema=False)
    def corneal_ectasia_risk_assessment(request: Request) -> HTMLResponse:
        return _render_public_page(
            _AI_LANDING, request, "/corneal-ectasia-risk-assessment"
        )

    @core.app.get("/tr/korneal-ektazi-risk-degerlendirmesi", include_in_schema=False)
    def corneal_ectasia_risk_assessment_tr(request: Request) -> HTMLResponse:
        return _render_public_page(_AI_LANDING_TR, request, "/tr/korneal-ektazi-risk-degerlendirmesi")

    @core.app.get("/keratoconus-screening", include_in_schema=False)
    def keratoconus_screening_public(request: Request) -> HTMLResponse:
        return _render_public_page(Path("static/keratoconus-screening-public.html"), request, "/keratoconus-screening")

    @core.app.get("/tr/keratokonus-tarama", include_in_schema=False)
    def keratoconus_screening_public_tr(request: Request) -> HTMLResponse:
        return _render_public_page(Path("static/tr-keratokonus-tarama.html"), request, "/tr/keratokonus-tarama")

    @core.app.get("/learning-center", include_in_schema=False)
    def learning_center(request: Request) -> HTMLResponse:
        directive = _robots_directive(request)
        return HTMLResponse(
            render_hub(_site_base(request), directive),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/learning/faq", include_in_schema=False)
    def learning_faq(request: Request) -> HTMLResponse:
        directive = _robots_directive(request)
        return HTMLResponse(
            render_faq(_site_base(request), directive),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/learning/{slug}", include_in_schema=False)
    def learning_topic(slug: str, request: Request) -> HTMLResponse:
        topic = TOPIC_BY_SLUG.get(slug)
        if topic is None:
            return HTMLResponse("Not found", status_code=404)
        directive = _robots_directive(request)
        return HTMLResponse(
            render_topic(_site_base(request), directive, topic),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/learning/cases/{slug}", include_in_schema=False)
    def learning_case(slug: str, request: Request) -> HTMLResponse:
        case = SAMPLE_CASE_BY_SLUG.get(slug)
        if case is None:
            return HTMLResponse("Not found", status_code=404)
        directive = _robots_directive(request)
        return HTMLResponse(
            render_case(_site_base(request), directive, case),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/tr/learning-center", include_in_schema=False)
    def learning_center_tr(request: Request) -> HTMLResponse:
        directive = _robots_directive(request)
        return HTMLResponse(
            render_hub(_site_base(request), directive, "tr"),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/tr/learning/faq", include_in_schema=False)
    def learning_faq_tr(request: Request) -> HTMLResponse:
        directive = _robots_directive(request)
        return HTMLResponse(
            render_faq(_site_base(request), directive, "tr"),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/tr/learning/cases/{slug}", include_in_schema=False)
    def learning_case_tr(slug: str, request: Request) -> HTMLResponse:
        case = TR_SAMPLE_CASE_BY_SLUG.get(slug)
        if case is None:
            return HTMLResponse("Bulunamadı", status_code=404)
        directive = _robots_directive(request)
        return HTMLResponse(
            render_case(_site_base(request), directive, case, "tr"),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/tr/learning/{slug}", include_in_schema=False)
    def learning_topic_tr(slug: str, request: Request) -> HTMLResponse:
        topic = TR_TOPIC_BY_SLUG.get(slug)
        if topic is None:
            return HTMLResponse("Bulunamadı", status_code=404)
        directive = _robots_directive(request)
        return HTMLResponse(
            render_topic(_site_base(request), directive, topic, "tr"),
            headers={"X-Robots-Tag": directive},
        )

    @core.app.get("/clinical-evidence", include_in_schema=False)
    def clinical_evidence(request: Request) -> HTMLResponse:
        return _render_public_page(_EVIDENCE_PAGE, request, "/clinical-evidence")

    @core.app.get("/references", include_in_schema=False)
    def references(request: Request) -> HTMLResponse:
        return _render_public_page(_REFERENCES_PAGE, request, "/references")

    @core.app.get("/about/huseyin-cengiz", include_in_schema=False)
    def clinical_author(request: Request) -> HTMLResponse:
        return _render_public_page(
            _CLINICAL_AUTHOR_PAGE, request, "/about/huseyin-cengiz"
        )

    @core.app.get("/editorial-policy", include_in_schema=False)
    def editorial_policy(request: Request) -> HTMLResponse:
        return _render_public_page(
            _EDITORIAL_POLICY_PAGE, request, "/editorial-policy"
        )

    @core.app.get("/iol-calculation-software", include_in_schema=False)
    def iol_calculation_software(request: Request) -> HTMLResponse:
        return _render_public_page(
            _IOL_LANDING, request, "/iol-calculation-software"
        )

    @core.app.get("/tr/akilli-mercek-iol-hesaplama", include_in_schema=False)
    def iol_calculation_software_tr(request: Request) -> HTMLResponse:
        return _render_public_page(
            _IOL_LANDING_TR, request, "/tr/akilli-mercek-iol-hesaplama"
        )

    @core.app.get("/tr/torik-mercek-hesaplayici", include_in_schema=False)
    def toric_iol_calculator_tr(request: Request) -> HTMLResponse:
        return _render_public_page(
            _TORIC_LANDING_TR, request, "/tr/torik-mercek-hesaplayici"
        )

    @core.app.get("/toric-iol-calculator", include_in_schema=False)
    def toric_iol_calculator(request: Request) -> HTMLResponse:
        return _render_public_page(
            _TORIC_LANDING, request, "/toric-iol-calculator"
        )

    @core.app.get(
        "/what-is-recommended-for-corneal-ectasia-screening",
        include_in_schema=False,
    )
    def screening_recommendations(request: Request) -> HTMLResponse:
        return _render_public_page(
            _SCREENING_RECOMMENDATIONS_PAGE,
            request,
            "/what-is-recommended-for-corneal-ectasia-screening",
        )

    @core.app.get(
        "/tr/korneal-ektazi-taramasi-onerileri",
        include_in_schema=False,
    )
    def screening_recommendations_tr(request: Request) -> HTMLResponse:
        return _render_public_page(
            _SCREENING_RECOMMENDATIONS_TR_PAGE,
            request,
            "/tr/korneal-ektazi-taramasi-onerileri",
        )

    @core.app.get("/corneal-ectasia-screening-systems", include_in_schema=False)
    def screening_systems(request: Request) -> HTMLResponse:
        return _render_public_page(
            _SCREENING_SYSTEMS_PAGE,
            request,
            "/corneal-ectasia-screening-systems",
        )

    @core.app.get(
        "/tr/korneal-ektazi-tarama-sistemleri",
        include_in_schema=False,
    )
    def screening_systems_tr(request: Request) -> HTMLResponse:
        return _render_public_page(
            _SCREENING_SYSTEMS_TR_PAGE,
            request,
            "/tr/korneal-ektazi-tarama-sistemleri",
        )

    @core.app.get("/robots.txt", include_in_schema=False)
    def robots(request: Request) -> PlainTextResponse:
        if not _is_indexable_host(request):
            return PlainTextResponse(
                "User-agent: *\nDisallow: /\n",
                headers={"X-Robots-Tag": "noindex, nofollow"},
            )
        return PlainTextResponse(_robots_txt(_site_base(request)))

    @core.app.get("/llms.txt", include_in_schema=False)
    def llms(request: Request) -> PlainTextResponse:
        return PlainTextResponse(_llms_txt(_site_base(request)), media_type="text/plain")

    @core.app.get("/sitemap.xml", include_in_schema=False)
    def sitemap(request: Request) -> Response:
        if not _is_indexable_host(request):
            return Response(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>',
                media_type="application/xml",
                headers={"X-Robots-Tag": "noindex, nofollow"},
            )
        return Response(_sitemap_xml(_site_base(request)), media_type="application/xml")

    @core.app.get(f"/{_INDEXNOW_KEY}.txt", include_in_schema=False)
    def indexnow_key(request: Request) -> PlainTextResponse:
        if not _is_indexable_host(request):
            return PlainTextResponse("Not found", status_code=404)
        return PlainTextResponse(
            _INDEXNOW_KEY,
            headers={"X-Robots-Tag": "noindex, nofollow"},
        )

    # Canonical clinical entry. Named-user middleware redirects unauthenticated
    # production visitors to doctor verification before this fallback can render.
    @core.app.get("/app", include_in_schema=False)
    def clinical_application_entry(request: Request) -> HTMLResponse:
        html = _CLINICAL_APP_PAGE.read_text(encoding="utf-8")
        return HTMLResponse(_apply_pwa_identity(html, request))

    # Retired testing-phase address remains only as a compatibility redirect.
    @core.app.get("/testing-app", include_in_schema=False)
    def retired_clinical_testing_entry() -> RedirectResponse:
        return RedirectResponse(url="/app", status_code=308)

    core._cerai_public_site_installed = True

