"""Repo-local configuration loader and shared restic/formatting helpers."""

import json
import tomllib
from pathlib import Path

from . import shell

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.toml"
ALWAYS_COLLAPSE = {".git"}


def load_config() -> dict:
    """Load repo-local settings from `config.toml`."""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"config.toml not found at {CONFIG_PATH}")
    return tomllib.loads(CONFIG_PATH.read_text())


CONFIG = load_config()
EXCLUDE_FILE_PATH = ROOT_DIR / CONFIG["exclude_file"]
COLLAPSE_DIRS_PATH = ROOT_DIR / CONFIG["collapse_dirs_file"]


def exclude_file() -> Path:
    """Return the required restic exclude file path, validating lazily at runtime."""
    if not EXCLUDE_FILE_PATH.exists():
        raise FileNotFoundError(
            f"{EXCLUDE_FILE_PATH.name} not found at {EXCLUDE_FILE_PATH}\n"
            "This file is required - it controls what actually leaves your machine, "
            "so a missing file is treated as a hard error rather than 'no excludes'.\n"
            f"  touch {EXCLUDE_FILE_PATH}"
        )
    return EXCLUDE_FILE_PATH


def repo_url() -> str:
    """Return the restic rclone backend URL."""
    return f"rclone:{CONFIG['rclone_remote']}:{CONFIG['rclone_repo_path']}"


def restic_env() -> dict[str, str]:
    """Environment dict configuring restic's rclone repository and Bitwarden password lookup."""
    return {
        "RESTIC_REPOSITORY": repo_url(),
        "RESTIC_PASSWORD_COMMAND": f'bw get password "{CONFIG["bw_restic_item_name"]}"',
    }


def supports_skip_if_unchanged() -> bool:
    """Detect whether the installed restic binary supports `--skip-if-unchanged` (>= 0.17.0)."""
    result = shell.run_capture(["restic", "backup", "--help"], check=False)
    return "--skip-if-unchanged" in result.stdout


def human_size(n: int) -> str:
    """Format a byte count using binary units (rough `du -h` equivalent)."""
    size = float(n)
    for unit in ("B", "K", "M", "G"):
        if size < 1024:
            return f"{int(size)}{unit}" if unit == "B" else f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}T"


def load_collapse_dirs() -> set[str]:
    """Load directory names that `dotbackup du` should show as a collapsed total."""
    if not COLLAPSE_DIRS_PATH.exists():
        return set(ALWAYS_COLLAPSE)
    names = {
        line.strip()
        for line in COLLAPSE_DIRS_PATH.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    return names | ALWAYS_COLLAPSE


def dry_run_events(
    resolved: Path, scan_paths: list[str] | None, env: dict[str, str]
) -> list[dict]:
    """Run `restic backup --dry-run --json --verbose=2` and return file `verbose_status` events."""
    targets_arg = scan_paths if scan_paths else ["."]
    result = shell.run_capture(
        [
            "restic",
            "backup",
            *targets_arg,
            "--dry-run",
            "--json",
            "--verbose=2",
            "--exclude-file",
            str(exclude_file()),
        ],
        check=False,
        env=env,
        cwd=str(resolved),
    )

    events = []
    for line in result.stdout.splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("message_type") != "verbose_status":
            continue
        item = msg.get("item", "")
        if not item or item.endswith("/"):
            continue
        events.append(msg)
    return events


def print_size_tree(node: dict, level: int = 0) -> None:
    """Print a `{"size": int, "children": dict}` tree sorted biggest-first."""
    items = sorted(node["children"].items(), key=lambda kv: kv[1]["size"], reverse=True)
    for name, child in items:
        print(f"  {'  ' * level}{human_size(child['size']):<8} {name}")
        print_size_tree(child, level + 1)
    if level == 0 and items:
        print()
