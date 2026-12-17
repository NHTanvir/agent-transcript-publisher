from __future__ import annotations

from .claude import parse_claude
from .codex import parse_codex
from .locate import Found
from .model import Transcript


def load(f: Found) -> Transcript:
    return parse_codex(f.path) if f.agent == "codex" else parse_claude(f.path)
