
def test_missing_url_returns_422(client):
    response = client.post("/api/scan", json={})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "url"]

def test_scan_preserves_raw_url(client):
    raw_url = "HTTPS://Example.COM:443/login?next=/account#top"

    response = client.post("/api/scan", json={"url": raw_url})
    body = response.json()

    assert response.status_code == 200
    assert body.get("url_raw") == raw_url

def test_scan_returns_complete_normalized_result(client):
    raw_url = "HTTPS://Example.COM:443/login?next=/account#top"

    response = client.post("/api/scan", json={"url": raw_url})
    body = response.json()

    assert response.status_code == 200
    assert body.get("url_raw") == raw_url
    assert (
        body.get("url_canonical")
        == "https://example.com/login?next=/account"
    )
    assert set(body) == {
        "scan_id",
        "url_raw",
        "url_canonical",
        "risk_score",
        "label_result",
        "request_source",
        "model_version",
        "created_at",
        "key_features",
    }
    assert body["scan_id"].startswith("scan-")
    assert body["risk_score"] == 1.0
    assert body["label_result"] == "phishing"
    assert body["request_source"] == "api"
    assert body["model_version"] == "day06-random-forest-v1"
    assert body["created_at"]

def test_scan_preserves_non_default_port(client):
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

def test_unsupported_url_returns_400(client):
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

def test_scans_limit_is_forwarded_to_service(client, monkeypatch):
    captured = {}

    def fake_get_scan_history(session, limit, offset):
        captured["limit"] = limit
        captured["offset"] = offset
        return []

    monkeypatch.setattr(
        "app.main.get_scan_history",
        fake_get_scan_history,
    )

    response = client.get(
        "/api/scans",
        params={"limit": 1},
    )

    assert response.status_code == 200
    assert response.json() == []
    assert captured == {"limit": 1, "offset": 0}

def test_invalid_limit_returns_422(client):
    invalid_limits = [0, 11, "abc"]

    for limit in invalid_limits:
        response = client.get(
            "/api/scans",
            params={"limit": limit},
        )

        assert response.status_code == 422
        detail = response.json()["detail"][0]
        assert detail["loc"] == ["query", "limit"]

def test_cors_preflight_allows_history_get(client):
    response = client.options(
        "/api/scans",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == "http://127.0.0.1:5173"
    )
    assert "GET" in response.headers["access-control-allow-methods"]

def test_invalid_port_returns_400(client):
    response = client.post(
        "/api/scan",
        json={"url": "https://example.com:notaport/login"},
    )

    assert response.status_code == 400
    body = response.json()
    assert "端口" in body["detail"]

def test_scan_returns_key_features(client):
    response = client.post(
        "/api/scan",
        json={"url": "https://www.example.com/"},
    )
    body = response.json()

    assert response.status_code == 200
    assert "key_features" in body
    features = body["key_features"]
    assert len(features) == 5
    assert set(features[0]) == {"feature", "value", "importance"}
    assert features[0]["feature"] == "has_https"
    assert features[0]["value"] == 1
    assert features[0]["importance"] == 0.434499

    importances = [item["importance"] for item in features]
    assert importances == sorted(importances, reverse=True)
