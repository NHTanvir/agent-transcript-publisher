from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Block:
    kind: str  # text | thinking | tool_call | tool_result | image
    text: str = ""
    name: str = ""
    id: str = ""
    input: dict[str, Any] = field(default_factory=dict)
    is_error: bool = False
    children: list[Turn] = field(default_factory=list)  # subagent turns nested under a tool_call


@dataclass
class Turn:
    role: str  # user | assistant
    at: str = ""
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Transcript:
    agent: str
    id: str
    title: str = ""
    model: str = ""
    cwd: str = ""
    started: str = ""
    turns: list[Turn] = field(default_factory=list)
    path: str = ""


@dataclass
class Step:
    block: Block
    result: Block | None = None  # the matching tool_result for a tool_call


@dataclass
class Round:
    number: int
    user: list[Block] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)


def rounds(turns: list[Turn]) -> list[Round]:
    """Group turns into rounds: one real user prompt, then everything the agent did until the next one."""
    results: dict[str, Block] = {}
    for turn in turns:
        for b in turn.blocks:
            if b.kind == "tool_result":
                results[b.id] = b
    out: list[Round] = []
    for turn in turns:
        has_prompt = turn.role == "user" and any(b.kind == "text" and b.text.strip() for b in turn.blocks)
        if has_prompt or not out:
            out.append(Round(len(out) + 1))
        cur = out[-1]
        for b in turn.blocks:
            if b.kind == "tool_result":
                continue
            if turn.role == "user" and b.kind == "text":
                cur.user.append(b)
            elif b.kind == "tool_call":
                cur.steps.append(Step(b, results.get(b.id)))
            else:
                cur.steps.append(Step(b))
    return out
