"""Compare working directories against the latest restic snapshot per target."""

from . import targets
from .check import require_ready
from .env import dry_run_events, exclude_file, human_size, restic_env


def changes(names: list[str], paths: list[str] | None = None) -> None:
    """List new and modified files compared to each target's latest remote snapshot."""
    if not require_ready("checking for changes"):
        return

    exclude_file()
    env = restic_env()

    for target, resolved in targets.iter_existing(names):
        events = dry_run_events(resolved, paths, env)
        new_files, changed_files = [], []

        for msg in events:
            item = msg["item"].lstrip("/")
            size = msg.get("data_size", 0)
            action = msg.get("action")
            if action == "new":
                new_files.append((size, item))
            elif action in ("changed", "modified"):
                # restic 0.16.x emits "modified"; 0.19.x emits "changed".
                changed_files.append((size, item))

        print(f"\n{target['name']} ({resolved}):")
        if not new_files and not changed_files:
            print("  No changes since the last snapshot.")
            continue

        for heading, entries in (("New", new_files), ("Changed", changed_files)):
            if not entries:
                continue
            print(f"  {heading} ({len(entries)}):")
            for size, item in sorted(entries, reverse=True):
                print(f"    {human_size(size):<8} {item}")

        total = sum(s for s, _ in new_files) + sum(s for s, _ in changed_files)
        print(
            f"  Total to upload: {human_size(total)} "
            f"({len(new_files)} new, {len(changed_files)} changed)"
        )
