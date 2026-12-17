"""Redaction rules. Each rule has a name so the count per rule can be printed."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_-]{16,}")),
    ("openai-key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("bearer", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("url-credentials", re.compile(r"(?<=://)[^\s/:@]*:[^\s/@]+(?=@)")),
    (
        "secret-assignment",
        re.compile(r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b(\s*[=:]\s*)(['\"]?)[^\s'\",;]{6,}\2"),
    ),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]


class Redactor:
    def __init__(self, extra: list[str] | None = None, home: str | None = None) -> None:
        self.counts: Counter[str] = Counter()
        self.extra = [re.compile(p) for p in extra or []]
        self.home = home if home is not None else str(Path.home())

    def __call__(self, text: str) -> str:
        for name, rx in RULES:
            if name == "secret-assignment":
                text, n = rx.subn(lambda m: f"{m.group(0).split(m.group(1))[0]}{m.group(1)}[redacted]", text)
            else:
                text, n = rx.subn(f"[redacted:{name}]", text)
            self.counts[name] += n
        for i, rx in enumerate(self.extra):
            text, n = rx.subn("[redacted:custom]", text)
            self.counts[f"custom-{i + 1}"] += n
        if self.home and len(self.home) > 1:
            n = text.count(self.home)
            if n:
                text = text.replace(self.home, "~")
                self.counts["home-path"] += n
        return text

    def report(self) -> str:
        found = {k: v for k, v in self.counts.items() if v}
        return ", ".join(f"{k}: {v}" for k, v in sorted(found.items())) or "nothing matched"
