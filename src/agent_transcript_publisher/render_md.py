"""GitHub-flavoured Markdown: tool calls folded in <details>, long outputs cut with a line count."""

from __future__ import annotations

import json

from .model import Block, Round, Step, Transcript, Turn, rounds

DEFAULT_MAX_LINES = 80


def fence(text: str, lang: str = "") -> str:
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}{lang}\n{text}\n{ticks}"


def cut(text: str, max_lines: int) -> str:
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text
    return "\n".join(lines[:max_lines]) + f"\n… ({len(lines) - max_lines} more lines)"


def target(block: Block) -> str:
    i = block.input
    for key in ("file_path", "path", "notebook_path", "command", "cmd", "pattern", "query", "url", "description"):
        v = i.get(key)
        if isinstance(v, str) and v:
            return " ".join(v.split())[:70]
        if isinstance(v, list) and v:
            return " ".join(str(x) for x in v)[:70]
    return ""


def summary_label(block: Block) -> str:
    return f"Tool: {block.name} {target(block)}".strip()


def tool_md(step: Step, max_lines: int, depth: int) -> str:
    b = step.block
    inp = json.dumps(b.input, indent=2, ensure_ascii=False)
    parts = [
        f"<details><summary>{_esc(summary_label(b))}</summary>",
        "",
        "Input:",
        "",
        fence(cut(inp, max_lines), "json"),
    ]
    if step.result is not None:
        parts += [
            "",
            "Error output:" if step.result.is_error else "Output:",
            "",
            fence(cut(step.result.text, max_lines)),
        ]
    if b.children:
        parts += [
            "",
            f"<details><summary>Subagent ({len(b.children)} messages)</summary>",
            "",
            sub_md(b.children, max_lines, depth + 1),
            "",
            "</details>",
        ]
    parts += ["", "</details>"]
    return "\n".join(parts)


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def sub_md(turns: list[Turn], max_lines: int, depth: int) -> str:
    out: list[str] = []
    for r in rounds(turns):
        out.append(round_md(r, max_lines, depth, heading=False))
    return "\n\n".join(out)


def round_md(r: Round, max_lines: int, depth: int = 0, heading: bool = True) -> str:
    out: list[str] = []
    if heading:
        out.append(f"## Turn {r.number}")
    for b in r.user:
        out.append("**User**\n\n" + b.text.strip())
    for s in r.steps:
        b = s.block
        if b.kind == "text":
            out.append("**Assistant**\n\n" + b.text.strip())
        elif b.kind == "thinking":
            out.append(f"<details><summary>Thinking</summary>\n\n{b.text.strip()}\n\n</details>")
        elif b.kind == "tool_call":
            out.append(tool_md(s, max_lines, depth))
        elif b.kind == "image":
            out.append("_[image omitted]_")
    return "\n\n".join(out)


def meta_line(t: Transcript) -> str:
    return " · ".join(
        x
        for x in (
            f"agent: {t.agent}",
            f"model: {t.model}" if t.model else "",
            f"started: {t.started}" if t.started else "",
            f"cwd: {t.cwd}" if t.cwd else "",
        )
        if x
    )


def render_markdown(t: Transcript, max_lines: int = DEFAULT_MAX_LINES) -> str:
    body = "\n\n".join(round_md(r, max_lines) for r in rounds(t.turns))
    return f"# {t.title}\n\n{meta_line(t)}\n\n{body}\n"
