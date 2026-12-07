"""Snapshot listing, repository stats, lock cleanup, and retention/pruning."""

import json
import sys

from . import shell
from .check import require_ready
from .env import restic_env


def _prune(env: dict[str, str]) -> None:
    print("\nPruning now-unreferenced data (this can take a while)...")
    shell.run(["restic", "prune"], env=env)


def snapshots() -> None:
    """List existing snapshots in the restic repository."""
    if not require_ready("listing snapshots"):
        return
    shell.run(["restic", "snapshots"], env=restic_env())


def stats() -> None:
    """Show post-dedup, post-compression repository size."""
    if not require_ready("fetching repo stats"):
        return
    shell.run(["restic", "stats", "--mode", "raw-data"], env=restic_env())


def unlock(remove_all: bool = False) -> None:
    """Remove stale repository locks (or all locks if `remove_all` is True)."""
    if not require_ready("unlocking the repository"):
        return
    cmd = ["restic", "unlock"]
    if remove_all:
        cmd.append("--remove-all")
    shell.run(cmd, env=restic_env())


def forget(keep_last: int = 1, tag: str | None = None) -> None:
    """Forget old snapshots (`--keep-last` per tag) or wipe all snapshots for a specific `tag`."""
    if not require_ready("forgetting snapshots"):
        return

    env = restic_env()
    if tag is not None:
        result = shell.run_capture(
            ["restic", "snapshots", "--tag", tag, "--json"], check=False, env=env
        )
        if result.returncode != 0:
            print(f"Could not list snapshots for tag '{tag}'.", file=sys.stderr)
            return

        snaps = json.loads(result.stdout or "[]")
        if not snaps:
            print(f"No snapshots found with tag '{tag}'.")
            return

        ids = [s["short_id"] for s in snaps]
        print(f"Forgetting {len(ids)} snapshot(s) tagged '{tag}': {', '.join(ids)}")
        shell.run(["restic", "forget", *ids], env=env)
        _prune(env)
        return

    shell.run(
        ["restic", "forget", "--keep-last", str(keep_last), "--group-by", "tags"],
        env=env,
    )
    _prune(env)
