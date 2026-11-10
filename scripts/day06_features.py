from urllib.parse import urlsplit
from urllib.parse import parse_qsl
from urllib.parse import unquote
import ipaddress

def extract_url_length(url):
    return len(url)

def extract_hostname_length(url):
    parts = urlsplit(url)
    hostname = parts.hostname
    return len(hostname)

def extract_path_length(url):
    parts = urlsplit(url)
    path = parts.path
    return len(path)

def extract_query_length(url):
    parts = urlsplit(url)
    query = parts.query
    return len(query)

def extract_dot_count(url):
    return url.count('.')

def extract_hyphen_count(url):
    return url.count('-')

def extract_slash_count(url):
    return url.count('/')

def extract_at_count(url):
    return url.count('@')

def extract_percent_count(url):
    return url.count('%')

def extract_digit_count(url):
    count = 0
    for char in url:
        if char.isdigit():
            count += 1

    return count

def extract_features(url):
    return {
        "url_length": extract_url_length(url),
        "hostname_length": extract_hostname_length(url),
        "path_length": extract_path_length(url),
        "query_length": extract_query_length(url),
        "dot_count": extract_dot_count(url),
        "hyphen_count": extract_hyphen_count(url),
        "slash_count": extract_slash_count(url),
        "at_count": extract_at_count(url),
        "percent_count": extract_percent_count(url),
        "digit_count": extract_digit_count(url),
        "has_https": extract_uses_https(url),
        "has_port": extract_has_port(url),
        "starts_with_www": extract_starts_with_www(url),
        "has_punycode": extract_has_punycode(url),
        "has_double_slash_in_path": extract_has_double_slash_in_path(url),
        "hostname_label_count": extract_hostname_label_count(url),
        "longest_hostname_label_length": extract_longest_hostname_label_length(url),
        "hostname_hyphen_count": extract_hostname_hyphen_count(url),
        "hostname_digit_count": extract_hostname_digit_count(url),
        "tld_length": extract_tld_length(url),
        "path_depth": extract_path_depth(url),
        "query_parameter_count": extract_query_parameter_count(url),
        "colon_count": extract_colon_count(url),
        "equals_count": extract_equals_count(url),
        "ampersand_count": extract_ampersand_count(url),
        "question_mark_count": extract_question_mark_count(url),
        "has_ip_address": extract_has_ip_address(url),
        "has_encoded_http": extract_has_encoded_http(url),
        "suspicious_keyword_count": extract_suspicious_keyword_count(url),
        "last_path_segment_length": extract_last_path_segment_length(url),
    }

def extract_uses_https(url):
    parts = urlsplit(url)
    return int(parts.scheme == 'https')

def extract_has_port(url):
    parts = urlsplit(url)
    return int(parts.port is not None)

def extract_starts_with_www(url):
    parts = urlsplit(url)
    hostname = parts.hostname
    return int(hostname.startswith('www.'))

def extract_has_punycode(url):
    parts = urlsplit(url)
    hostname = parts.hostname
    return int("xn--" in hostname)

def extract_has_double_slash_in_path(url):
    parts = urlsplit(url)
    path = parts.path
    return int("//" in path)

def extract_hostname_label_count(url):
    hostname = urlsplit(url).hostname
    labels = hostname.split('.')
    return len(labels)

def extract_longest_hostname_label_length(url):
    hostname = urlsplit(url).hostname
    labels = hostname.split('.')
    return len(max(labels, key=len))

def extract_hostname_hyphen_count(url):
    hostname = urlsplit(url).hostname
    return hostname.count('-')

def extract_hostname_digit_count(url):
    hostname = urlsplit(url).hostname
    count = 0
    for char in hostname:
        if char.isdigit():
            count += 1

    return count

def extract_tld_length(url):
    hostname = urlsplit(url).hostname
    labels = hostname.split('.')
    return len(labels[-1])

def extract_path_depth(url):
    path = urlsplit(url).path
    labels = path.split('/')
    return len([x for x in labels if x != ""])

def extract_query_parameter_count(url):
    query = urlsplit(url).query
    labels = parse_qsl(query, keep_blank_values=True)
    return len(labels)

def extract_colon_count(url):
    return url.count(':')

def extract_equals_count(url):
    return url.count('=')

def extract_ampersand_count(url):
    return url.count('&')

def extract_question_mark_count(url):
    return url.count('?')

def extract_has_ip_address(url):
    hostname = urlsplit(url).hostname
    try:
        ipaddress.ip_address(hostname)
        return 1
    except ValueError:
        return 0

def extract_has_encoded_http(url):
    path = unquote(urlsplit(url).path)
    query = unquote(urlsplit(url).query)
    if "https://" in path or "http://" in path:
        return 1
    if "https://" in query or "http://" in query:
        return 1
    else:
        return 0

def extract_suspicious_keyword_count(url):
    keywords = ["login", "verify", "secure", "account", "update", "password", "signin", "bank", "pay"]
    text = url.lower()
    counts = sum(kw in text for kw in keywords)
    return counts

def extract_last_path_segment_length(url):
    path = urlsplit(url).path
    path = path.rstrip('/')

    if path == "":
        return 0

    parts = path.split('/')
    return len(parts[-1])

if __name__ == "__main__":
    sample = "http://192.168.1.10/login?next=http%3A%2F%2Fevil.example"
    sample1 = "https://secure-login.example.com:8443/account/verify?user=a@b.com&id=123"
    print(extract_features(sample))
    print(extract_features(sample1))
    print(len(extract_features(sample)))
    print(extract_last_path_segment_length("https://example.com/account/verify/"))
    print(extract_last_path_segment_length("https://example.com/"))
    print(extract_last_path_segment_length("https://example.com/account/verify"))