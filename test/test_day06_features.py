from scripts.day06_features import extract_features
from scripts.day06_features import (
    extract_features,
    extract_last_path_segment_length,
)

def test_extract_features_return_30_numeric_features():
    features = extract_features(
        "https://secure-login.example.com/accoun/verify?id=123"
    )

    assert len(features) == 30
    assert all(
        isinstance(value, (int, float))
        for value in features.values()
    )

def test_ip_and_encoded_http_are_detected():
    features = extract_features(
        "http://192.168.1.10/login?next=http%3A%2F%2Fevil.example"
    )

    assert features["has_ip_address"] == 1
    assert features["has_encoded_http"] == 1

def test_last_path_segment_length_handles_trailing_slash():
    cases = [
        ("https://example.com/account/verify/", 6),
        ("https://example.com/", 0),
        ("https://example.com/account/verify", 6),
    ]

    for url, expected in cases:
        assert extract_last_path_segment_length(url) == expected
