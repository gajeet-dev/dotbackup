"""Repository auto-initialization and snapshot execution."""

import sys

from . import shell, targets
from .check import require_ready
from .env import exclude_file, repo_url, restic_env, supports_skip_if_unchanged


def _ensure_repo_initialized(env: dict[str, str]) -> bool:
    """Initialize the restic repository automatically if it doesn't exist yet."""
    probe = shell.run_capture(["restic", "cat", "config"], check=False, env=env)
    if probe.returncode == 0:
        return True

    # restic exits with code 10 when the repository does not exist yet.
    if probe.returncode == 10 or "repository does not exist" in probe.stderr.lower():
        print(f"Initializing restic repo at '{repo_url()}'...")
        shell.run(["restic", "init"], env=env)
        return True

    if probe.stderr:
        print(probe.stderr, file=sys.stderr)
    return False


def run(names: list[str]) -> None:
    """Back up matching targets (or all), initializing the repo first if needed."""
    if not require_ready("running a backup"):
        return

    matched = list(targets.iter_existing(names))
    if not matched:
        return

    excl = str(exclude_file())
    env = restic_env()
    if not _ensure_repo_initialized(env):
        return

    skip_flag = ["--skip-if-unchanged"] if supports_skip_if_unchanged() else []
    if not skip_flag:
        print(
            "Note: this restic version predates --skip-if-unchanged (added in 0.17) -\n"
            "      every run will create a snapshot even when nothing changed."
        )

    for target, resolved in matched:
        # Run from inside the target directory (backing up '.') so ancestor
        # directory mtime changes don't defeat --skip-if-unchanged.
        cmd = [
            "restic",
            "backup",
            ".",
            "--tag",
            target["name"],
            "--exclude-file",
            excl,
            *skip_flag,
        ]
        shell.run(cmd, env=env, cwd=str(resolved))
