from __future__ import annotations

from pathlib import Path

from .model import Transcript
from .render_html import render_pages, render_single
from .render_md import render_markdown


def write_outputs(t: Transcript, out: Path, fmt: str = "both", single: bool = False, max_lines: int = 80) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    if fmt in ("md", "both"):
        p = out / "transcript.md"
        p.write_text(render_markdown(t, max_lines), encoding="utf-8")
        written.append(p)
    if fmt in ("html", "both"):
        files = {"transcript.html": render_single(t, max_lines)} if single else render_pages(t, max_lines)
        for name, text in files.items():
            p = out / name
            p.write_text(text, encoding="utf-8")
            written.append(p)
    return written
