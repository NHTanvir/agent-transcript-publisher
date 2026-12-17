"""Find sessions: Claude projects and Codex sessions, by id prefix or 'last'."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Found:
    agent: str
    path: Path
    mtime: float


def claude_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def codex_dir() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"


def all_sessions(agent: str = "all") -> list[Found]:
    out: list[Found] = []
    if agent in ("all", "claude") and claude_dir().exists():
        for p in claude_dir().glob("*/*.jsonl"):
            out.append(Found("claude", p, p.stat().st_mtime))
    if agent in ("all", "codex") and codex_dir().exists():
        for p in codex_dir().rglob("rollout-*.jsonl"):
            out.append(Found("codex", p, p.stat().st_mtime))
    return sorted(out, key=lambda f: -f.mtime)


def resolve(ref: str, agent: str = "all") -> Found:
    p = Path(ref)
    if p.is_file():
        return Found("codex" if p.name.startswith("rollout-") else "claude", p, p.stat().st_mtime)
    found = all_sessions(agent)
    if ref == "last" and found:
        return found[0]
    hits = [f for f in found if ref != "last" and (f.path.stem.startswith(ref) or ref in f.path.stem)]
    if not hits:
        raise LookupError(f"no session matches '{ref}'")
    return hits[0]
