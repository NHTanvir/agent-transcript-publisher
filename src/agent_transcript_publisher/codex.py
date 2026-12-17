"""Codex rollout JSONL -> Transcript."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .model import Block, Transcript, Turn

WRAPPERS = ("<environment_context>", "<user_instructions>", "<system-reminder>")


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return "".join(c.get("text", "") for c in content or [] if isinstance(c, dict))


def parse_codex(path: Path) -> Transcript:
    t = Transcript(agent="codex", id=path.stem.removeprefix("rollout-"), path=str(path))
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        p: dict[str, Any] = row["payload"] if isinstance(row.get("payload"), dict) else {}
        at = str(row.get("timestamp") or "")
        t.started = t.started or at
        kind = row.get("type")
        if kind == "session_meta":
            t.cwd = str(p.get("cwd") or t.cwd)
            t.id = str(p.get("id") or t.id)
        elif kind == "turn_context" and p.get("model"):
            t.model = str(p["model"])
        elif kind == "response_item":
            pt = p.get("type")
            if pt == "message" and p.get("role") in ("user", "assistant"):
                text = _text(p.get("content"))
                if not text:
                    continue
                if p["role"] == "user" and not t.title and not text.strip().startswith(WRAPPERS):
                    t.title = " ".join(text.split())[:80]
                t.turns.append(Turn(p["role"], at, [Block("text", text=text)]))
            elif pt == "reasoning":
                text = "\n".join(str(s.get("text", "")) for s in p.get("summary") or [] if isinstance(s, dict))
                if text:
                    t.turns.append(Turn("assistant", at, [Block("thinking", text=text)]))
            elif pt == "function_call":
                try:
                    args = json.loads(p.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {"arguments": p.get("arguments")}
                t.turns.append(
                    Turn(
                        "assistant",
                        at,
                        [
                            Block(
                                "tool_call",
                                name=str(p.get("name")),
                                id=str(p.get("call_id")),
                                input=args if isinstance(args, dict) else {},
                            )
                        ],
                    )
                )
            elif pt == "function_call_output":
                out = p.get("output")
                t.turns.append(
                    Turn(
                        "user",
                        at,
                        [
                            Block(
                                "tool_result",
                                id=str(p.get("call_id")),
                                text=out if isinstance(out, str) else json.dumps(out),
                            )
                        ],
                    )
                )
    t.title = t.title or "(no prompt)"
    return t
