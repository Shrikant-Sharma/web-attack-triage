"""Fixed before inspecting split or model results. Incomplete signs only."""
import re

SIGNS = tuple(map(re.compile, (
    r"\bunion[\s+]+(?:all[\s+]+)?select\b",
    r"\binformation_schema\b",
    r"\bselect[\s+]+.{0,64}[\s+]+from\b",
    r"\b(?:sleep|benchmark)\s*\(",
    r"\b(?:drop|alter)[\s+]+table\b",
    r"\b(?:or|and)[\s+]+['\x22]?\d+\s*=",
    r"<\s*script\b",
    r"\b(?:onerror|onload|onfocus)\s*=",
    r"javascript\s*:",
    r"<\s*(?:svg|iframe)\b",
    r"\bdocument\.cookie\b",
    r"\.\.[/\\]",
    r"/etc/(?:passwd|shadow)\b",
    r"\bwin\.ini\b",
    r"\x00",
    r"\b(?:php|file|data)://",
    r"<\?(?:php|=)",
    r"\b(?:eval|system|exec|passthru)\s*\(",
    r"\bbase64_decode\s*\(",
    r"[;|]\s*(?:curl|wget|sh|bash)\b",
    r"\$\{jndi:",
    r"<!entity\b",
    r"/\.git/",
    r"/\.env\b",
    r"\b(?:sqlmap|nikto|acunetix)\b",
)))


def pattern_score(text):
    return sum(sign.search(text) is not None for sign in SIGNS)
