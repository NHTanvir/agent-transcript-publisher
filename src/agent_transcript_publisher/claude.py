"""Claude Code JSONL -> Transcript. Subagent sidechains are nested under the call that started them."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .model import Block, Transcript, Turn

WRAPPERS = (
    "<command-name>", "<command-message>", "<local-command-stdout>", "<local-command-caveat>",
    "<system-reminder>", "Caveat:", "[Request interrupted",
)  # fmt: skip


def _result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            c.get("text", "") if isinstance(c, dict) and c.get("type") == "text" else "[non-text]" for c in content
        )
    return ""


def _blocks(content: Any) -> list[Block]:
    if isinstance(content, str):
        return [Block("text", text=content)]
    out: list[Block] = []
    for b in content or []:
        t = b.get("type")
        if t == "text":
            out.append(Block("text", text=str(b.get("text", ""))))
        elif t == "thinking":
            out.append(Block("thinking", text=str(b.get("thinking", ""))))
        elif t == "tool_use":
            out.append(
                Block("tool_call", name=str(b.get("name", "")), id=str(b.get("id", "")), input=b.get("input") or {})
            )
        elif t == "tool_result":
            out.append(
                Block(
                    "tool_result",
                    id=str(b.get("tool_use_id", "")),
                    text=_result_text(b.get("content")),
                    is_error=bool(b.get("is_error")),
                )
            )
        elif t == "image":
            out.append(Block("image", text="[image omitted]"))
    return out


def _rows(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def parse_claude(path: Path) -> Transcript:
    t = Transcript(agent="claude", id=path.stem, path=str(path))
    side: list[Turn] = []
    side_calls: list[Block] = []
    last_call: Block | None = None
    for row in _rows(path):
        t.id = str(row.get("sessionId") or t.id)
        t.cwd = t.cwd or str(row.get("cwd") or "")
        t.started = t.started or str(row.get("timestamp") or "")
        if row.get("type") not in ("user", "assistant") or not isinstance(row.get("message"), dict):
            continue
        msg = row["message"]
        blocks = _blocks(msg.get("content"))
        if not blocks:
            continue
        if row["type"] == "assistant" and msg.get("model") and msg["model"] != "<synthetic>":
            t.model = str(msg["model"])
        turn = Turn(row["type"], str(row.get("timestamp") or ""), blocks)
        if row.get("isSidechain") is True:
            side.append(turn)
            continue
        if side and last_call is not None:
            last_call.children = side
            side = []
        t.turns.append(turn)
        for b in blocks:
            if b.kind == "tool_call" and b.name in ("Task", "Agent"):
                last_call = b
                side_calls.append(b)
        if row.get("isMeta") is not True and not t.title and row["type"] == "user":
            for b in blocks:
                if b.kind == "text" and b.text.strip() and not b.text.strip().startswith(WRAPPERS):
                    t.title = " ".join(b.text.split())[:80]
                    break
    if side and last_call is not None:
        last_call.children = side
    t.title = t.title or "(no prompt)"
    return t
