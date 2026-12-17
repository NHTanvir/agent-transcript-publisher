"""Incremental archive: re-render only sessions whose size, mtime or content hash changed."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .locate import Found, all_sessions
from .output import write_outputs
from .parse import load
from .render_html import e, page

MANIFEST = ".atp-manifest.json"


@dataclass
class Stats:
    rendered: int = 0
    skipped: int = 0


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(
    out: Path,
    agent: str = "all",
    fmt: str = "both",
    single: bool = False,
    max_lines: int = 80,
    sessions: list[Found] | None = None,
) -> Stats:
    out.mkdir(parents=True, exist_ok=True)
    mf = out / MANIFEST
    manifest: dict[str, dict[str, object]] = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {}
    stats = Stats()
    rows: list[tuple[str, str, str]] = []
    for f in sessions if sessions is not None else all_sessions(agent):
        st = f.path.stat()
        key = str(f.path)
        old = manifest.get(key)
        sub = f"{f.agent}-{f.path.stem[-12:]}"
        if (
            old
            and old.get("size") == st.st_size
            and old.get("mtime") == st.st_mtime
            and (out / str(old["out"])).exists()
        ):
            stats.skipped += 1
            rows.append((sub, str(old.get("title", sub)), f.agent))
            continue
        digest = _sha(f.path)
        if old and old.get("sha256") == digest and (out / str(old["out"])).exists():
            manifest[key] = {**old, "size": st.st_size, "mtime": st.st_mtime}
            stats.skipped += 1
            rows.append((sub, str(old.get("title", sub)), f.agent))
            continue
        t = load(f)
        write_outputs(t, out / sub, fmt, single, max_lines)
        manifest[key] = {"size": st.st_size, "mtime": st.st_mtime, "sha256": digest, "out": sub, "title": t.title}
        stats.rendered += 1
        rows.append((sub, t.title, f.agent))
    items = "".join(
        f'<li><a href="{e(s)}/{"transcript.html" if single else "index.html"}">{e(t)}</a> <span class="meta">{e(a)}</span></li>'
        for s, t, a in rows
    )
    (out / "index.html").write_text(page("Transcript archive", f"<ul>{items}</ul>"), encoding="utf-8")
    mf.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return stats
