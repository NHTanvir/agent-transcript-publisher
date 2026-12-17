"""Apply a Redactor to every string of a Transcript, returning a copy."""

from __future__ import annotations

import json
from typing import Any

from .model import Block, Transcript, Turn
from .redact import Redactor


def _deep(value: Any, r: Redactor) -> Any:
    if isinstance(value, str):
        return r(value)
    if isinstance(value, list):
        return [_deep(v, r) for v in value]
    if isinstance(value, dict):
        return {k: _deep(v, r) for k, v in value.items()}
    return value


def _block(b: Block, r: Redactor) -> Block:
    return Block(b.kind, r(b.text), r(b.name), b.id, _deep(b.input, r), b.is_error, [_turn(t, r) for t in b.children])


def _turn(t: Turn, r: Redactor) -> Turn:
    return Turn(t.role, t.at, [_block(b, r) for b in t.blocks])


def redact_transcript(t: Transcript, r: Redactor) -> Transcript:
    return Transcript(t.agent, t.id, r(t.title), t.model, r(t.cwd), t.started, [_turn(x, r) for x in t.turns], "")


def dumps(v: Any) -> str:
    return json.dumps(v, indent=2, ensure_ascii=False)
