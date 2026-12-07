"""Offline backup preview: shows what survives excludes.txt with real sizes."""

from pathlib import Path

from . import shell, targets
from .check import missing_tool_message
from .env import (
    ALWAYS_COLLAPSE,
    CONFIG,
    dry_run_events,
    exclude_file,
    human_size,
    print_size_tree,
)


def _preview_env() -> dict[str, str]:
    return {
        "RESTIC_REPOSITORY": str(Path(CONFIG["preview_scratch_repo"]).expanduser()),
        "RESTIC_PASSWORD": "dotbackup-local-preview-scratch-not-a-real-secret",
    }


def _ensure_preview_repo() -> None:
    repo_path = Path(CONFIG["preview_scratch_repo"]).expanduser()
    if (repo_path / "config").exists():
        return
    repo_path.mkdir(parents=True, exist_ok=True)
    shell.run(["restic", "init"], env=_preview_env(), check=False)


def _included_paths(resolved: Path, scan_paths: list[str] | None = None) -> list[Path]:
    """Return files restic would include right now using a throwaway local scratch repo."""
    _ensure_preview_repo()
    events = dry_run_events(resolved, scan_paths, _preview_env())
    return [resolved / msg["item"].lstrip("/") for msg in events]


def _build_size_tree(base: Path, paths: list[Path], depth: int) -> dict:
    """Group `paths` into a size tree up to `depth`, collapsing `ALWAYS_COLLAPSE` dirs."""
    root: dict = {"size": 0, "children": {}}
    for p in paths:
        try:
            size = p.stat().st_size
        except OSError:
            continue
        root["size"] += size
        node = root
        for part in p.relative_to(base).parts[:depth]:
            node = node["children"].setdefault(part, {"size": 0, "children": {}})
            node["size"] += size
            if part in ALWAYS_COLLAPSE:
                break
    return root


def preview(names: list[str], depth: int = 2, paths: list[str] | None = None) -> None:
    """Preview post-exclusion backup contents and sizes offline."""
    if not shell.command_exists("restic"):
        print(missing_tool_message("restic", "sudo pacman -S --needed restic"))
        return

    exclude_file()

    for target, resolved in targets.iter_existing(names):
        print(f"\n{target['name']} ({resolved}) - would back up:")
        roots = [(rel, resolved / rel) for rel in paths] if paths else [(None, resolved)]

        for rel, root_path in roots:
            if not root_path.exists():
                print(f"\n  {rel}: doesn't exist, skipping")
                continue

            indent = "  " if rel is None else "    "
            level = 0 if rel is None else 1
            if rel is not None:
                print(f"\n  -- {rel} --")

            scan_paths = [rel] if rel is not None else None
            included = _included_paths(resolved, scan_paths=scan_paths)
            tree = _build_size_tree(root_path, included, depth)
            print(
                f"{indent}{human_size(tree['size']):<8} (total, {len(included)} files, after exclusions)"
            )
            print_size_tree(tree, level=level)
