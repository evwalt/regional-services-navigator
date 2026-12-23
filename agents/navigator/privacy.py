"""Remove obvious personal information before a question reaches a model, a log, or a cache."""

import re

PATTERNS = [
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("phone", re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}(?!\d)")),
    ("date", re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-](?:\d{4}|\d{2})\b")),
    ("client id", re.compile(r"\b\d{7}\b")),
    ("name", re.compile(r"(?i:\b(?:my name is|named|i am called)\s+)([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)*)")),
]


def redact(text):
    found = False
    for label, pattern in PATTERNS:
        text, count = pattern.subn(
            lambda match, label=label: match[0].replace(match[1], f"[{label}]") if match.re.groups else f"[{label}]", text)
        found = found or count > 0
    return text, found
