"""Pure-Python disk-usage tree breakdown per backup target (no exclusions)."""

import os
from pathlib import Path

from . import targets
from .env import human_size, load_collapse_dirs, print_size_tree


def _entry_bytes(entry: os.DirEntry[str]) -> int:
    """Return on-disk bytes for a directory entry without following symlinks."""
    try:
        st = entry.stat(follow_symlinks=False)
        return st.st_blocks * 512 if st.st_blocks else st.st_size
    except OSError:
        return 0


def _dir_size(path: Path) -> int:
    """Sum disk usage recursively inside `path` without allocating child tree nodes."""
    total = 0
    try:
        with os.scandir(path) as it:
            for entry in it:
                if entry.is_dir(follow_symlinks=False):
                    total += _dir_size(Path(entry.path))
                else:
                    total += _entry_bytes(entry)
    except OSError:
        pass
    return total


def _scan_tree(base: Path, max_depth: int, collapse: set[str], level: int = 0) -> dict:
    """Build a size tree up to `max_depth`, collapsing directories named in `collapse`."""
    if base.is_symlink() or not base.is_dir():
        try:
            st = base.lstat()
            size = st.st_blocks * 512 if st.st_blocks else st.st_size
        except OSError:
            size = 0
        return {"size": size, "children": {}}

    node: dict = {"size": 0, "children": {}}
    try:
        with os.scandir(base) as it:
            entries = list(it)
    except OSError:
        return node

    for entry in entries:
        if entry.is_dir(follow_symlinks=False):
            if level + 1 < max_depth and entry.name not in collapse:
                child = _scan_tree(Path(entry.path), max_depth, collapse, level + 1)
            else:
                child = {"size": _dir_size(Path(entry.path)), "children": {}}
        else:
            child = {"size": _entry_bytes(entry), "children": {}}

        node["size"] += child["size"]
        node["children"][entry.name] = child

    return node


def sizes(names: list[str], depth: int = 1, paths: list[str] | None = None) -> None:
    """Print raw disk-usage size trees for the selected targets (and optional subpaths)."""
    collapse = load_collapse_dirs()

    for target, resolved in targets.iter_existing(names):
        print(f"\n{target['name']} ({resolved}):")
        roots = [(rel, resolved / rel) for rel in paths] if paths else [(None, resolved)]

        for rel, root_path in roots:
            if not root_path.exists():
                print(f"\n  {rel}: doesn't exist, skipping")
                continue

            indent = "  " if rel is None else "    "
            level = 0 if rel is None else 1
            if rel is not None:
                print(f"\n  -- {rel} --")

            tree = _scan_tree(root_path, max_depth=depth, collapse=collapse)
            print(f"{indent}{human_size(tree['size']):<8} (total)")
            print_size_tree(tree, level=level)
