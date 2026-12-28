"""Use the same request fields in both collections. Never fetch a logged URL."""
import re
from urllib.parse import unquote

from get_data import DATA, START

HEADERS = {
    "user-agent": "request_user_agent",
    "referer": "request_referer",
    "origin": "request_origin",
    "cookie": "request_cookie",
    "content-type": "request_content_type",
    "accept": "request_accept",
    "accept-language": "request_accept_language",
    "accept-encoding": "request_accept_encoding",
    "dnt": "request_do_not_track",
    "connection": "request_connection",
}
AUTHORITY = re.compile(r"^https?://[^/?#]*", re.I)
DIGIT = re.compile(r"\d")


def request_text(method, target, headers, body):
    if not method or not target:
        raise ValueError("Missing method or request target")
    target = AUTHORITY.sub("", target) or "/"
    if target.startswith("?"):
        target = "/" + target
    parts = [f"{method} {target}"]
    for name in HEADERS:
        value = headers.get(name)
        if value:
            # The corrected CSV serializes numeric DNT flags as decimals.
            if name == "dnt" and value in {"0.0", "1.0"}:
                value = value[0]
            parts.append(f"{name}: {value}")
    if body:
        parts.extend(("", body))
    return unquote(unquote("\n".join(parts))).lower()


def from_sr(row):
    return request_text(row["request_http_method"], row["request_http_request"],
                        {key: row[field] for key, field in HEADERS.items()}, row["request_body"])


def group_key(text):
    return DIGIT.sub("0", text)


def csic_requests(name):
    content = (DATA / name).read_text(encoding="latin1")
    starts = [match.start() for match in START.finditer(content)] + [len(content)]
    for start, end in zip(starts, starts[1:]):
        block = content[start:end].rstrip("\n")
        first, _, rest = block.partition("\n")
        method, target, _ = first.split()
        fields, _, body = rest.partition("\n\n")
        headers = {}
        for line in fields.splitlines():
            key, separator, value = line.partition(":")
            if separator:
                headers[key.lower()] = value.strip()
        yield request_text(method, target, headers, body)
