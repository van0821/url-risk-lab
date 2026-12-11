import pytest
from app.url_utils import normalize_url

def test_normalize_url_removes_default_port_and_fragment():
    raw_url = "HTTPS://Example.COM:443/login?next=/account#top"

    result = normalize_url(raw_url)

    assert result == "https://example.com/login?next=/account"

def test_normalize_url_rejects_ftp():
    with pytest.raises(ValueError, match="http/https"):
        normalize_url("ftp://example.com/file")


def test_normalize_url_preserves_ipv6_brackets():
    assert normalize_url(
        "https://[2001:db8::1]/status"
    ) == "https://[2001:db8::1]/status"
    assert normalize_url(
        "https://[2001:db8::1]:8443/status"
    ) == "https://[2001:db8::1]:8443/status"
