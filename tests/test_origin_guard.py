import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from origin_guard import OriginGuard

SECRET = "synthetic-origin-test-secret-" + "x" * 43


def make_client(required=True, secret=SECRET):
    app = FastAPI()

    @app.api_route("/{path:path}", methods=["GET", "POST"])
    async def endpoint(request: Request):
        return {"path": request.url.path, "secret_visible":
                "x-cerai-origin-secret" in request.headers}

    app.add_middleware(OriginGuard, required=required, secret=secret)
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/auth/login", "/app", "/iol",
                                   "/keratoconus/jobs", "/archive/cases", "/report/pdf"])
def test_direct_origin_and_forged_cloudflare_headers_are_denied(path):
    client = make_client()
    for headers in ({}, {"CF-Connecting-IP": "1.1.1.1", "CF-Ray": "spoofed",
                        "Host": "cer-ai.com", "X-CERAI-Origin-Secret": "wrong"}):
        response = client.post(path, headers=headers, json={})
        assert response.status_code == 403
        assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("path", ["/", "/auth/login", "/app", "/iol/extract",
                                   "/keratoconus/jobs", "/report/pdf"])
def test_verified_requests_reach_routes_without_exposing_secret(path):
    response = make_client().post(path, headers={"X-CERAI-Origin-Secret": SECRET})
    assert response.status_code == 200
    assert response.json() == {"path": path, "secret_visible": False}
    assert SECRET not in response.text


def test_only_exact_readonly_health_is_public():
    client = make_client()
    assert client.get("/health").json() == {"status": "ok"}
    assert client.head("/health").status_code == 200
    for path in ("/health/", "/health/../auth/login", "/healthcheck"):
        assert client.get(path).status_code == 403
    assert client.post("/health").status_code == 403


def test_duplicate_secret_headers_are_rejected():
    response = make_client().get("/", headers=[
        ("X-CERAI-Origin-Secret", SECRET), ("X-CERAI-Origin-Secret", SECRET)])
    assert response.status_code == 403


def test_enabled_guard_fails_closed_without_valid_configuration():
    for secret in ("", "short", "é" * 50):
        with pytest.raises(RuntimeError):
            make_client(secret=secret).get("/")


def test_unconfigured_local_development_works():
    assert make_client(required=False, secret="").get("/").status_code == 200
