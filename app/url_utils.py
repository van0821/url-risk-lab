
from urllib.parse import urlsplit, urlunsplit


def normalize_url(raw_url):
    parts = urlsplit(raw_url)

    scheme = parts.scheme.lower()
    host = parts.hostname or ""

    if scheme not in ("http", "https"):
        raise ValueError(
            "业务规则不允许，请使用http/https",
        )
    if not host:
        raise ValueError(
            "请求结构不完整，域名不能为空，请重新输入",
        )

    try:
        port = parts.port
    except ValueError:
        raise ValueError(
            "URL端口不合法",
        ) from None

    if scheme == "https":
        default_port = 443
    elif scheme == "http":
        default_port = 80
    else:
        default_port = None

    host_for_netloc = f"[{host}]" if ":" in host else host

    if port is None or port == default_port:
        netloc = host_for_netloc
    else:
        netloc = f"{host_for_netloc}:{port}"

    path = parts.path or "/"

    canonical = urlunsplit(
        (scheme, netloc, path, parts.query, "")
    )

    return canonical
