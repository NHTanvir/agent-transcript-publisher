"""`gh gist create` through argv, never a shell. Secret unless public is asked for."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path


class GhMissing(RuntimeError):
    pass


def command(files: list[Path], public: bool, description: str = "") -> list[str]:
    cmd = ["gh", "gist", "create"]
    if public:
        cmd.append("--public")
    if description:
        cmd += ["--desc", description]
    return cmd + [str(f) for f in files]


def create(
    files: list[Path], public: bool = False, description: str = "", runner: Callable[[list[str]], str] | None = None
) -> str:
    if runner is None and shutil.which("gh") is None:
        raise GhMissing("the GitHub CLI (gh) is not installed or not on PATH; install it or upload the files yourself")
    cmd = command(files, public, description)
    if runner is not None:
        return runner(cmd)
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
    if done.returncode != 0:
        raise RuntimeError(f"gh failed: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.strip()
