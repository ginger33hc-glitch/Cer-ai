"""Synthetic UI checks. No patient images or upstream model calls."""

import json
import os
import shutil
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright, expect

from test_keratoconus import fixture_case
from canonical_runtime_service import _evaluate_keratoconus_case as evaluate_extracted

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "locale,width,needs_input",
    [("en", 1280, False), ("tr", 390, False), ("en", 1280, True), ("tr", 390, True)],
)
@pytest.mark.parametrize("pdf_failure", [False, True])
def test_screening_browser(locale, width, needs_input, pdf_failure):
    extracted, refs = fixture_case()
    result = evaluate_extracted(extracted, refs)
    result["archive"] = {"case_id": "synthetic-case", "revision_id": "synthetic-revision"}
    result["patient"] = {"name": "SYNTHETIC PATIENT", "age": 30}
    pending = {
        "assessment_token": "opaque-test-token",
        "workflow_status": "NEEDS_INPUT",
        "input_requests": [
            {
                "eye": "OD",
                "key": "BAD_D",
                "label": "Final BAD-D",
                "kind": "number",
                "destination": "measurement",
            },
            {
                "eye": "OD",
                "key": "srax",
                "label": "SRAX >20°?",
                "kind": "select",
                "destination": "measurement",
                "options": ["YES", "NO"],
            },
        ],
    }
    with sync_playwright() as p:
        executable = (
            os.environ.get("CERAI_CHROMIUM_EXECUTABLE")
            or shutil.which("chromium")
            or shutil.which("google-chrome")
            or p.chromium.executable_path
        )
        if not Path(executable).is_file():
            pytest.skip("Chromium unavailable")
        browser = p.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": width, "height": 900}, accept_downloads=True)
        context.add_init_script(
            "localStorage.setItem('cerai-language'," + json.dumps(locale) + ");"
        )
        page = context.new_page()
        errors, uploads, polls, pdf_requests = [], [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def route(request):
            path = urlparse(request.request.url).path
            if path == "/keratoconus":
                request.fulfill(
                    content_type="text/html",
                    body=(ROOT / "static/keratoconus.html").read_text(),
                )
            elif path in {"/static/keratoconus.js", "/static/keratoconus-report.js"}:
                request.fulfill(
                    content_type="application/javascript",
                    body=(ROOT / path.lstrip("/")).read_text(),
                )
            elif path == "/archive/cases/synthetic-case/revisions/synthetic-revision/report/pdf":
                pdf_requests.append(request.request.url)
                if pdf_failure and len(pdf_requests) == 1:
                    request.fulfill(status=401, json={"detail": "Sign in required."})
                else:
                    request.fulfill(content_type="application/pdf", body=b"%PDF-1.4 synthetic report")
            elif path == "/keratoconus/jobs":
                uploads.append(request.request.post_data_buffer)
                request.fulfill(status=202, json={"job_id": "synthetic-job"})
            elif path == "/keratoconus/jobs/synthetic-job":
                polls.append(True)
                if len(polls) < 3:
                    request.fulfill(json={"status": "PROCESSING", "progress": {"code": "ANALYZING_IMAGES", "percent": len(polls)*20, "completed_images": len(polls), "total_images": 5}})
                else:
                    request.fulfill(json={"status": "COMPLETED", "progress": {"code": "WAITING_INPUT" if needs_input else "COMPLETED", "percent": 85 if needs_input else 100}, "result": pending if needs_input else result})
            elif path == "/keratoconus/complete":
                payload = request.request.post_data_json
                assert payload == {
                    "assessment_token": "opaque-test-token",
                    "clinical_overrides": {"OD": {"BAD_D": 1, "srax": "NO"}},
                    "source_confirmations": {},
                }
                request.fulfill(json={**result, "workflow_status": "READY"})
            else:
                request.fulfill(status=404, body="")

        page.route("**/*", route)
        page.goto("https://cerai.test/keratoconus")
        expect(page.locator("h1")).to_have_text(
            "Keratokonus Tarama" if locale == "tr" else "Keratoconus Screening"
        )
        expect(page.locator("label.file-picker span")).to_have_text("5 Pentacam görüntüsü seçin" if locale == "tr" else "Choose 5 Pentacam images")
        assert page.locator("input[type=number]").count() == 7
        assert (
            page.locator("select").count() == 1
        )  # Language only; no procedure selector.
        page.locator("#patientName").fill("SYNTHETIC PATIENT")
        page.locator("#patientAge").fill("30")
        for eye in ("OD", "OS"):
            page.locator(f"#{eye}_sphere").fill("-3")
            page.locator(f"#{eye}_cylinder").fill("-1")
            page.locator(f"#{eye}_axis").fill("90")
        files = [
            {
                "name": f"synthetic-{i}.png",
                "mimeType": "image/png",
                "buffer": b"synthetic",
            }
            for i in range(5)
        ]
        page.locator("#images").set_input_files(files)
        page.locator("#analyze").click()
        expect(page.locator("#progressPercent")).to_have_text("20%")
        expect(page.locator("#progressPercent")).to_have_text("40%")
        if needs_input:
            expect(page.locator("#completionPanel")).to_be_visible()
            expect(page.locator("#output")).to_be_hidden()
            expect(page.locator("#progressPercent")).to_have_text("85%")
            expect(page.locator("#patientName")).to_have_value("SYNTHETIC PATIENT")
            expect(page.locator("#patientAge")).to_have_value("30")
            assert (
                page.locator('#completionForm [data-key="patient_name"]').count() == 0
            )
            assert page.locator('#completionForm [data-key="procedure"]').count() == 0
            page.locator('#completionForm [data-key="BAD_D"]').fill("1")
            page.locator('#completionForm [data-key="srax"]').select_option("NO")
            page.locator("#completeScreening").click()
        expect(page.locator("#results .NEGATIVE")).to_have_count(2)
        expect(page.locator("#results .score-details")).to_have_count(2)
        expect(page.locator("#results .score-details").first).to_contain_text("NICE")
        expect(page.locator("#results .score-details").first).to_contain_text("PS3")
        expect(page.locator("#results .score-details").first).to_contain_text("Final BAD-D")
        expect(page.locator("#results .score-details").first).to_contain_text("ERSS")
        expect(page.locator("#results .notice h4")).to_have_count(2)
        expect(page.locator("#results .notice h4").first).to_have_text("Progresyon — hekim değerlendirmesi" if locale == "tr" else "Progression — physician review")
        expect(page.locator("#output")).to_be_visible()
        expect(page.locator("#progressPercent")).to_have_text("100%")
        expect(page.locator("#progressBar")).to_have_attribute("value", "100")
        expect(page.locator("#pdfReport")).to_be_visible()
        if pdf_failure:
            expect(page.locator("#pdfStatus")).to_contain_text("Oturumunuz" if locale == "tr" else "Your session expired")
            expect(page.locator("#openPDF")).to_be_disabled()
            assert page.url == "https://cerai.test/keratoconus"
            expect(page.locator("#patientName")).to_have_value("SYNTHETIC PATIENT")
            expect(page.locator("#results .NEGATIVE")).to_have_count(2)
            page.locator("#retryPDF").click()
        expect(page.locator("#openPDF")).to_be_enabled()
        # All actions use the already authenticated PDF, never a protected navigation.
        page.evaluate("window.open = (url) => { window.openedPDF = url; return {opener:null,addEventListener(){}}; }")
        page.locator("#openPDF").click()
        assert page.evaluate("window.openedPDF.startsWith('blob:')")
        page.locator("#print").click()
        assert page.url == "https://cerai.test/keratoconus"
        expect(page.locator("#patientName")).to_have_value("SYNTHETIC PATIENT")
        with page.expect_download() as download_info:
            page.locator("#downloadPDF").click()
        download = download_info.value
        assert download.suggested_filename == "CER-AI_Keratoconus_Screening.pdf"
        assert download.url.startswith("blob:")
        alternate = "en" if locale == "tr" else "tr"
        page.locator("#language").select_option(alternate)
        expect(page.locator("#openPDF")).to_be_enabled()
        assert pdf_requests[-1].endswith(f"locale={alternate}")
        page.locator("#language").select_option(locale)
        expect(page.locator("#openPDF")).to_be_enabled()
        assert b"patient_name" in uploads[0] and b"SYNTHETIC PATIENT" in uploads[0]
        assert b"patient_age" in uploads[0]
        assert len(uploads) == 1
        assert b"manifest_entered_sphere_D" in uploads[0]
        assert b"procedure" not in uploads[0] and b"intended" not in uploads[0]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=f"/tmp/keratoconus-{locale}.png", full_page=True)
        page.locator("#OD_sphere").fill("-4")
        expect(page.locator("#output")).to_be_hidden()
        page.locator("#images").set_input_files(files[:4])
        page.locator("#analyze").click()
        expect(page.locator("#error")).not_to_be_empty()
        assert len(uploads) == 1
        assert errors == []
        browser.close()
