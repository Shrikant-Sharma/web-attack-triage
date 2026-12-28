"""The part of a request that a stranger can write, as one line of text. Never fetch a logged URL."""
import re
from urllib.parse import unquote

AUTHORITY = re.compile(r"^https?://[^/?#]*", re.I)
# The same characters in Python and in the Worker, so both read the same text.
SPACE = re.compile("[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+")
BREAK = re.compile(r"[\r\n]+")
# A header value counts only when it holds a sign that ordinary values rarely need.
ODD = re.compile(r"""['<>`\\]|\$[({]|\{ *[:;|]|\.\.[/\\]|/etc/|\|\||[\x00-\x08\n-\x1f]""")
UNREAD = {"host", "authorization", "proxy-authorization", "content-length", "date", "etag",
          "priority", "te", "x-client-data"}
LIMIT = 4000


def decode(value):
    return unquote(unquote(value))


def scored_text(target, headers=(), body=""):
    """Path and query, body, then odd header values. The method and the browser's name are not in it."""
    target = AUTHORITY.sub("", target) or "/"
    if target.startswith("?"):
        target = "/" + target
    # A line break inside an address or a header is a sign of its own.
    parts = [BREAK.sub("␤", decode(target))]
    if body:
        parts.append(decode(body))
    for name, value in headers:
        name = name.lower()
        if not value or name in UNREAD or name.startswith(("if-", "sec-")):
            continue
        for piece in value.split(";") if name == "cookie" else [value]:
            piece = decode(piece)
            if name in ("referer", "origin"):
                piece = AUTHORITY.sub("", piece)
            if ODD.search(piece):
                parts.append(BREAK.sub("␤", piece))
    return SPACE.sub(" ", "\n".join(parts).replace("+", " ")).strip(" ").lower()[:LIMIT]


COLUMNS = {"user-agent": "request_user_agent", "referer": "request_referer", "origin": "request_origin",
           "cookie": "request_cookie", "content-type": "request_content_type", "accept": "request_accept",
           "accept-language": "request_accept_language", "accept-encoding": "request_accept_encoding",
           "dnt": "request_do_not_track", "connection": "request_connection"}


def from_sr(row):
    return scored_text(row["request_http_request"], [(k, row[c]) for k, c in COLUMNS.items()],
                       row["request_body"])


REQUEST = re.compile(r"^[A-Z]+ https?://\S+ HTTP/1\.[01]$", re.M)


def from_csic(content):
    starts = [m.start() for m in REQUEST.finditer(content)] + [len(content)]
    for start, end in zip(starts, starts[1:]):
        first, _, rest = content[start:end].rstrip("\n").partition("\n")
        fields, _, body = rest.partition("\n\n")
        pairs = (line.partition(":") for line in fields.splitlines())
        yield scored_text(first.split()[1], [(k, v.strip()) for k, colon, v in pairs if colon], body)


LOG = re.compile(r'"((?:[^"\\]|\\.)*)" (?:\d{3}|-) \S+ "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"')
LINE = re.compile(r"^\S+ (.*?)(?: HTTP/[\d.]+)?$")


def from_log(lines):
    """Combined access logs: the address, the referrer and the browser's name."""
    for line in lines:
        entry = LOG.search(line)
        request = LINE.match(entry[1]) if entry else None
        if request:
            target, referer, agent = (v.replace('\\"', '"') for v in (request[1], entry[2], entry[3]))
            yield scored_text(target, [(k, v) for k, v in (("referer", referer), ("user-agent", agent))
                                       if v != "-"])


def group_key(text):
    return re.sub(r"\d", "0", text)
