"""HTML: paginated (index + page-NNN) or one file with inline search. markdown-it runs with html=False."""

from __future__ import annotations

import html
import json
from importlib import resources

from markdown_it import MarkdownIt

from .model import Round, Step, Transcript, Turn, rounds
from .render_md import DEFAULT_MAX_LINES, cut, meta_line, summary_label

_md = MarkdownIt("commonmark", {"html": False, "linkify": False})
PAGE_ROUNDS = 25


def asset(name: str) -> str:
    return (resources.files("agent_transcript_publisher") / "assets" / name).read_text(encoding="utf-8")


def e(s: str) -> str:
    return html.escape(s, quote=True)


def md(text: str) -> str:
    return str(_md.render(text))


def step_html(s: Step, max_lines: int) -> str:
    b = s.block
    if b.kind == "text":
        return f'<div class="assistant">{md(b.text)}</div>'
    if b.kind == "thinking":
        return f"<details><summary>Thinking</summary>{md(b.text)}</details>"
    if b.kind == "image":
        return "<p><em>[image omitted]</em></p>"
    inp = cut(json.dumps(b.input, indent=2, ensure_ascii=False), max_lines)
    out = (
        f'<p class="label">{"Error output" if s.result.is_error else "Output"}</p><pre>{e(cut(s.result.text, max_lines))}</pre>'
        if s.result is not None
        else ""
    )
    kids = (
        f"<details><summary>Subagent ({len(b.children)} messages)</summary>{turns_html(b.children, max_lines)}</details>"
        if b.children
        else ""
    )
    return f'<details><summary>{e(summary_label(b))}</summary><p class="label">Input</p><pre>{e(inp)}</pre>{out}{kids}</details>'


def round_html(r: Round, max_lines: int) -> str:
    user = "".join(f'<div class="user">{md(b.text)}</div>' for b in r.user)
    steps = "".join(step_html(s, max_lines) for s in r.steps)
    return f'<section class="round" id="turn-{r.number}"><h2>Turn {r.number}</h2>{user}{steps}</section>'


def turns_html(turns: list[Turn], max_lines: int) -> str:
    return "".join(round_html(r, max_lines) for r in rounds(turns))


def page(title: str, body: str, nav: str = "", search: bool = False) -> str:
    script = f"<script>{asset('search.js')}</script>" if search else ""
    box = (
        '<input id="q" type="search" placeholder="Search this transcript" aria-label="Search"><span id="count"></span>'
        if search
        else ""
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'\">"
        f"<title>{e(title)}</title><style>{asset('style.css')}</style></head><body><main>"
        f"<h1>{e(title)}</h1>{box}{nav}{body}{nav}</main>{script}</body></html>"
    )


def render_pages(t: Transcript, max_lines: int = DEFAULT_MAX_LINES, per_page: int = PAGE_ROUNDS) -> dict[str, str]:
    rs = rounds(t.turns)
    chunks = [rs[i : i + per_page] for i in range(0, max(len(rs), 1), per_page)] or [[]]
    files: dict[str, str] = {}
    toc = "".join(
        f'<li><a href="page-{i + 1:03d}.html">Turns {c[0].number}–{c[-1].number}</a></li>'
        for i, c in enumerate(chunks)
        if c
    )
    files["index.html"] = page(t.title, f'<p class="meta">{e(meta_line(t))}</p><ul>{toc}</ul>')
    for i, chunk in enumerate(chunks):
        prev = f'<a href="page-{i:03d}.html">← previous</a> ' if i > 0 else ""
        nxt = f'<a href="page-{i + 2:03d}.html">next →</a>' if i + 1 < len(chunks) else ""
        nav = f'<nav><a href="index.html">index</a> {prev}{nxt}</nav>'
        files[f"page-{i + 1:03d}.html"] = page(t.title, "".join(round_html(r, max_lines) for r in chunk), nav)
    return files


def render_single(t: Transcript, max_lines: int = DEFAULT_MAX_LINES) -> str:
    return page(
        t.title,
        f'<p class="meta">{e(meta_line(t))}</p>' + "".join(round_html(r, max_lines) for r in rounds(t.turns)),
        search=True,
    )
