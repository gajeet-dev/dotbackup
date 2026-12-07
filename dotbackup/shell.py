"""Minimal subprocess helpers."""

import os
import shutil
import subprocess
import sys


def run(
    cmd: list[str], check: bool = True, env: dict | None = None, cwd: str | None = None
) -> subprocess.CompletedProcess:
    print(f"\n$ {' '.join(cmd)}\n")
    full_env = {**os.environ, **env} if env else None
    result = subprocess.run(cmd, env=full_env, cwd=cwd)
    if check and result.returncode != 0:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        sys.exit(result.returncode)
    return result


def run_capture(
    cmd: list[str],
    check: bool = True,
    env: dict | None = None,
    cwd: str | None = None,
    input_text: str | None = None,
) -> subprocess.CompletedProcess:
    full_env = {**os.environ, **env} if env else None
    result = subprocess.run(
        cmd, env=full_env, cwd=cwd, input=input_text, capture_output=True, text=True
    )
    if check and result.returncode != 0:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        sys.exit(result.returncode)
    return result


def command_exists(cmd: str) -> bool:
    return shutil.which(cmd) is not None
