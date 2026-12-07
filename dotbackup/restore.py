"""Snapshot restoration to staging or original target paths."""

import json
import sys
from pathlib import Path

from . import shell, targets
from .check import require_ready
from .env import CONFIG, restic_env


def _resolve_dest(tag: str, original: bool) -> Path | None:
    target = targets.find(tag)
    if original:
        if not target:
            print(
                f"No target named '{tag}' in {CONFIG['targets_file']} - can't determine its\n"
                "original path. Omit --original to stage into ~/restic-restore, or run\n"
                f"'dotbackup add {tag} <path>' first if you want it tracked again.",
                file=sys.stderr,
            )
            return None
        return Path(target["path"]).expanduser()

    basename = Path(target["path"]).name if target else tag
    return Path(CONFIG["restore_staging_dir"]).expanduser() / tag / basename


def _run_restore(snapshot_args: list[str], dest: Path, label: str) -> bool:
    dest.mkdir(parents=True, exist_ok=True)
    result = shell.run(
        [
            "restic",
            "restore",
            *snapshot_args,
            "--target",
            str(dest),
            "-o",
            "rclone.connections=1",
        ],
        check=False,
        env=restic_env(),
    )
    if result.returncode != 0:
        print(f"  restore failed for {label}")
        return False
    return True


def _restore_tag(tag: str, original: bool) -> bool:
    dest = _resolve_dest(tag, original)
    if dest is None:
        return False

    if original:
        print(
            f"Restoring latest '{tag}' snapshot to its ORIGINAL location: {dest}\n"
            "This overwrites any existing files there."
        )
    else:
        print(f"Restoring latest '{tag}' snapshot to staging: {dest}")

    return _run_restore(["latest", "--tag", tag], dest, f"'{tag}'")


def _restore_snapshot(snapshot_id: str) -> bool:
    result = shell.run_capture(
        ["restic", "snapshots", snapshot_id, "--json"],
        check=False,
        env=restic_env(),
    )
    if result.returncode != 0:
        print(f"Could not find snapshot '{snapshot_id}'.", file=sys.stderr)
        return False

    snaps = json.loads(result.stdout or "[]")
    if not snaps:
        print(f"No snapshot found matching '{snapshot_id}'.")
        return False

    snap = snaps[0]
    tags = snap.get("tags") or []
    tag_label = "+".join(tags) if tags else "untagged"
    short_id = snap.get("short_id", snapshot_id)

    dest = Path(CONFIG["restore_staging_dir"]).expanduser() / f"{tag_label}-{short_id}"
    print(f"Restoring snapshot '{short_id}' (tag: {tag_label}) to staging: {dest}")
    return _run_restore([snapshot_id], dest, f"snapshot '{snapshot_id}'")


def restore(
    tag: str | None = None,
    *,
    all_targets: bool = False,
    original: bool = False,
    snapshot_id: str | None = None,
) -> bool:
    """Restore a specific snapshot ID, latest snapshot for `tag`, or all configured targets."""
    if not require_ready("restoring"):
        return False

    if snapshot_id is not None:
        return _restore_snapshot(snapshot_id)

    if all_targets:
        configured = targets.load()
        if not configured:
            print("No backup targets configured.")
            return False
        ok = True
        for t in configured:
            print()
            ok &= _restore_tag(t["name"], original=original)
        return ok

    if tag is not None:
        return _restore_tag(tag, original=original)

    raise ValueError("must specify a target tag, all_targets=True, or snapshot_id")
