from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

def test_missing_url_returns_422():
    response = client.post("/api/scan", json={})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "url"]

def test_scan_preserves_raw_url():
    raw_url = "HTTPS://Example.COM:443/login?next=/account#top"

    response = client.post("/api/scan", json={"url": raw_url})
    body = response.json()

    assert response.status_code == 200
    assert body.get("url_raw") == raw_url

def test_scan_returns_complete_normalized_result():
    raw_url = "HTTPS://Example.COM:443/login?next=/account#top"

    response = client.post("/api/scan", json={"url": raw_url})
    body = response.json()

    assert response.status_code == 200
    assert body.get("url_raw") == raw_url
    assert (
        body.get("url_canonical")
        == "https://example.com/login?next=/account"
    )
    assert body.get("domain") == "example.com"
    assert body.get("url_length") == 39
    assert body.get("risk_score") == 0.2
    assert body.get("label") == "safe"

def test_scan_preserves_non_default_port():
    response = client.post(
        "/api/scan",
        json={"url": "https://Example.com:8443/login"},
    )

    body = response.json()

    assert response.status_code == 200
    assert(
        body.get("url_canonical")
        == "https://example.com:8443/login"
    )

def test_unsupported_url_returns_400():
    samples = [
        ("ftp://example.com/file", "http"),
        ("https://", "域名"),
    ]

    for raw_url, expected_word in samples:
        response = client.post(
            "/api/scan",
            json={"url": raw_url},
        )

        assert response.status_code == 400

        detail = response.json()["detail"].lower()
        assert expected_word in detail

def test_scans_limit_returns_requested_count():
    response = client.get(
        "/api/scans",
        params={"limit": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

def test_invalid_limit_returns_422():
    invalid_limits = [0, 11, "abc"]

    for limit in invalid_limits:
        response = client.get(
            "/api/scans",
            params={"limit": limit},
        )

        assert response.status_code == 422
        detail = response.json()["detail"][0]
        assert detail["loc"] == ["query", "limit"]

def test_invalid_port_returns_400():
    response = client.post(
        "/api/scan",
        json={"url": "https://example.com:notaport/login"},
    )

    assert response.status_code == 400
    body = response.json()
    assert "端口" in body["detail"]