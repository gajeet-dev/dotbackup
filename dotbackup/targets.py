"""Backup target persistence, CRUD, and resolution."""

import json
import sys
from collections.abc import Iterator
from pathlib import Path

from .env import CONFIG, ROOT_DIR

DATA_FILE = ROOT_DIR / CONFIG["targets_file"]


def load() -> list[dict]:
    """Return configured backup targets, or [] if unset."""
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE) as f:
        return json.load(f)


def save(targets: list[dict]) -> None:
    """Persist backup targets sorted by name."""
    ordered = sorted(targets, key=lambda t: t["name"])
    with open(DATA_FILE, "w") as f:
        json.dump(ordered, f, indent=2)
        f.write("\n")


def find(name: str) -> dict | None:
    """Return the target entry matching `name`, or None."""
    return next((t for t in load() if t["name"] == name), None)


def add(name: str, path: str) -> None:
    """Register a new backup target, raising ValueError on duplicate names."""
    targets = load()
    if any(t["name"] == name for t in targets):
        raise ValueError(f"a target named '{name}' already exists")

    resolved = Path(path).expanduser()
    if not resolved.exists():
        print(f"Warning: '{resolved}' doesn't exist yet. Adding it anyway.")

    targets.append({"name": name, "path": path})
    save(targets)
    print(f"Added backup target '{name}' -> {path}")


def remove(name: str) -> None:
    """Unregister a backup target by name (does not delete remote snapshots)."""
    targets = load()
    remaining = [t for t in targets if t["name"] != name]
    if len(remaining) == len(targets):
        print(f"'{name}' not found in backup targets")
        return
    save(remaining)
    print(f"Removed backup target '{name}'")


def resolve(names: list[str]) -> list[dict]:
    """Resolve target names (or ['all']) into target dicts, warning on unknown names."""
    all_targets = load()
    if not all_targets:
        return []
    if names == ["all"]:
        return all_targets

    by_name = {t["name"]: t for t in all_targets}
    resolved = []
    for name in names:
        if name not in by_name:
            print(f"Warning: no backup target named '{name}', skipping", file=sys.stderr)
            continue
        resolved.append(by_name[name])
    return resolved


def iter_existing(names: list[str], empty_msg: str | None = None) -> Iterator[tuple[dict, Path]]:
    """Yield `(target, expanded_path)` for each matching target that exists on disk."""
    matched = resolve(names)
    if not matched:
        print(empty_msg or "No matching backup targets. Use 'dotbackup add <name> <path>' first.")
        return

    for target in matched:
        resolved = Path(target["path"]).expanduser()
        if not resolved.exists():
            print(f"\n{target['name']} ({resolved}): doesn't exist, skipping")
            continue
        yield target, resolved
