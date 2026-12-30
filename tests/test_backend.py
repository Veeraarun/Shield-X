import pytest
from fastapi.testclient import TestClient

import backend

client = TestClient(backend.app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "file:///etc/passwd",
        "example.com",
        "https://user:password@example.com",
        "https://example.com:invalid",
    ],
)
def test_rejects_invalid_url(url):
    response = client.post("/api/v1/check", json={"url": url})
    assert response.status_code == 422


def test_rejects_overlong_url():
    response = client.post(
        "/api/v1/check",
        json={"url": "https://example.com/" + "a" * 2100},
    )
    assert response.status_code == 422


def test_missing_api_key_returns_service_unavailable(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    response = client.post("/api/v1/check", json={"url": "https://example.com"})
    assert response.status_code == 503


def test_reports_known_threat(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"matches": [{"threatType": "SOCIAL_ENGINEERING"}]}

    def fake_post(*args, **kwargs):
        assert kwargs["timeout"] == backend.REQUEST_TIMEOUT_SECONDS
        return FakeResponse()

    monkeypatch.setattr(backend.requests, "post", fake_post)
    response = client.post("/api/v1/check", json={"url": "https://malware.example"})
    assert response.status_code == 200
    assert response.json()["status"] == "threat_detected"
    assert response.json()["threat_types"] == ["SOCIAL_ENGINEERING"]


def test_no_match_is_not_labelled_guaranteed_safe(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {}

    monkeypatch.setattr(backend.requests, "post", lambda *args, **kwargs: FakeResponse())
    response = client.post("/api/v1/check", json={"url": "https://example.com"})
    assert response.status_code == 200
    assert response.json()["status"] == "no_known_threat"
    assert "does not guarantee" in response.json()["message"]


def test_non_object_upstream_json_returns_bad_gateway(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return ["unexpected", "upstream", "payload"]

    monkeypatch.setattr(backend.requests, "post", lambda *args, **kwargs: FakeResponse())
    response = client.post("/api/v1/check", json={"url": "https://example.com"})

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The threat-intelligence service returned an invalid response."
    )


def test_upstream_timeout_returns_gateway_timeout(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    def timeout(*args, **kwargs):
        raise backend.requests.Timeout()

    monkeypatch.setattr(backend.requests, "post", timeout)
    response = client.post("/api/v1/check", json={"url": "https://example.com"})
    assert response.status_code == 504


def test_upstream_error_returns_bad_gateway(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    def fail(*args, **kwargs):
        raise backend.requests.ConnectionError()

    monkeypatch.setattr(backend.requests, "post", fail)
    response = client.post("/api/v1/check", json={"url": "https://example.com"})
    assert response.status_code == 502


@pytest.mark.parametrize(
    "matches",
    ["unexpected", {"threatType": "MALWARE"}, [None], [{"threatType": 123}]],
)
def test_malformed_matches_payload_returns_bad_gateway(monkeypatch, matches):
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"matches": matches}

    monkeypatch.setattr(backend.requests, "post", lambda *args, **kwargs: FakeResponse())
    response = client.post("/api/v1/check", json={"url": "https://example.com"})

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The threat-intelligence service returned an invalid response."
    )
