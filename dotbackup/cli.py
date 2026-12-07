"""CLI entrypoint for `dotbackup`."""

import sys

import click

from . import targets
from .changes import changes
from .check import check, require_bw
from .du import sizes
from .preview import preview
from .rclone_conf import push_rclone_config
from .restore import restore
from .retention import forget, snapshots, stats, unlock
from .run import run

_HELP_CTX = {"help_option_names": ["-h", "--help"]}


def _parse_paths(paths: tuple[str, ...]) -> list[str] | None:
    if not paths:
        return None
    res: list[str] = []
    for p in paths:
        res.extend(p.split())
    return res or None


def _target_list(target_names: tuple[str, ...]) -> list[str]:
    return list(target_names) if target_names else ["all"]


@click.group(
    name="dotbackup",
    help="Encrypted backup via restic + rclone + Bitwarden CLI",
    context_settings=_HELP_CTX,
)
def cli() -> None:
    pass


@cli.command(
    name="add",
    help="Add a folder to the backup target list",
    context_settings=_HELP_CTX,
)
@click.argument("name")
@click.argument("path")
def add_cmd(name: str, path: str) -> None:
    try:
        targets.add(name, path)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command(
    name="remove",
    help="Remove a target by name",
    context_settings=_HELP_CTX,
)
@click.argument("name")
def remove_cmd(name: str) -> None:
    targets.remove(name)


@cli.command(
    name="list",
    help="List configured backup targets",
    context_settings=_HELP_CTX,
)
def list_cmd() -> None:
    configured = targets.load()
    if not configured:
        click.echo("No backup targets configured.")
    for t in configured:
        click.echo(f"  {t['name']:<15} {t['path']}")


@cli.command(
    name="check",
    help="Verify restic/bw/rclone prerequisites (auto-restores rclone.conf if missing)",
    context_settings=_HELP_CTX,
)
def check_cmd() -> None:
    check()


@cli.command(
    name="push-rclone",
    help="Save local ~/.config/rclone/rclone.conf into the Bitwarden secure note",
    context_settings=_HELP_CTX,
)
def push_rclone_cmd() -> None:
    if require_bw("dotbackup push-rclone"):
        push_rclone_config()


@cli.command(
    name="run",
    help="Run a backup snapshot",
    context_settings=_HELP_CTX,
)
@click.argument("target_names", metavar="[TARGETS]...", nargs=-1)
def run_cmd(target_names: tuple[str, ...]) -> None:
    run(_target_list(target_names))


@cli.command(
    name="du",
    help="Show size breakdown per target (no restic/rclone involved)",
    context_settings=_HELP_CTX,
)
@click.argument("target_names", metavar="[TARGETS]...", nargs=-1)
@click.option(
    "--depth",
    type=int,
    default=1,
    show_default=True,
    help="How many directory levels deep to break down",
)
@click.option(
    "--path",
    "paths",
    multiple=True,
    help="Restrict to specific subpath(s) within the target, e.g. --path dotmanager/",
)
def du_cmd(target_names: tuple[str, ...], depth: int, paths: tuple[str, ...]) -> None:
    sizes(_target_list(target_names), depth=depth, paths=_parse_paths(paths))


@cli.command(
    name="preview",
    help="Show what `dotbackup run` would upload right now, AFTER exclusions, with real sizes",
    context_settings=_HELP_CTX,
)
@click.argument("target_names", metavar="[TARGETS]...", nargs=-1)
@click.option(
    "--depth",
    type=int,
    default=2,
    show_default=True,
    help="How many directory levels deep to break down",
)
@click.option(
    "--path",
    "paths",
    multiple=True,
    help="Restrict to specific subpath(s) within the target, e.g. --path dotmanager/",
)
def preview_cmd(target_names: tuple[str, ...], depth: int, paths: tuple[str, ...]) -> None:
    preview(_target_list(target_names), depth=depth, paths=_parse_paths(paths))


@cli.command(
    name="changes",
    help="Show new/changed files vs. the latest snapshot (needs remote connectivity)",
    context_settings=_HELP_CTX,
)
@click.argument("target_names", metavar="[TARGETS]...", nargs=-1)
@click.option(
    "--path",
    "paths",
    multiple=True,
    help="Restrict to specific subpath(s) within the target",
)
def changes_cmd(target_names: tuple[str, ...], paths: tuple[str, ...]) -> None:
    changes(_target_list(target_names), paths=_parse_paths(paths))


@cli.command(
    name="snapshots",
    help="List existing snapshots",
    context_settings=_HELP_CTX,
)
def snapshots_cmd() -> None:
    snapshots()


@cli.command(
    name="stats",
    help="Show total repo size on the remote (post-dedup, post-compression)",
    context_settings=_HELP_CTX,
)
def stats_cmd() -> None:
    stats()


@cli.command(
    name="unlock",
    help="Remove stale locks from the restic repository",
    context_settings=_HELP_CTX,
)
@click.option(
    "--remove-all",
    is_flag=True,
    help="Remove all locks regardless of age (use only if no other backup is running)",
)
def unlock_cmd(remove_all: bool) -> None:
    unlock(remove_all=remove_all)


@cli.command(
    name="forget",
    help="Drop old snapshots per target (--keep-last) or wipe all snapshots for --tag, then prune",
    context_settings=_HELP_CTX,
)
@click.option(
    "--keep-last",
    type=int,
    default=1,
    show_default=True,
    help="How many most-recent snapshots per target to keep",
)
@click.option(
    "--tag",
    default=None,
    help="Wipe ALL snapshots for this tag instead of applying --keep-last",
)
def forget_cmd(keep_last: int, tag: str | None) -> None:
    forget(keep_last=keep_last, tag=tag)


@cli.command(
    name="restore",
    help="Restore latest snapshot for TAG (or --all / --snapshot ID) to staging or --original location",
    context_settings=_HELP_CTX,
)
@click.argument("tag", required=False)
@click.option(
    "--all",
    "all_targets",
    is_flag=True,
    help="Restore the latest snapshot of EVERY configured target",
)
@click.option(
    "--original",
    is_flag=True,
    help="Restore directly to each target's original path (overwrites existing files)",
)
@click.option(
    "--snapshot",
    "snapshot_id",
    default=None,
    help="Restore a specific snapshot ID into ~/restic-restore/<tag>-<id>",
)
def restore_cmd(
    tag: str | None, all_targets: bool, original: bool, snapshot_id: str | None
) -> None:
    if snapshot_id is not None:
        if tag is not None or all_targets or original:
            raise click.UsageError("--snapshot cannot be combined with TAG, --all, or --original.")
        restore(snapshot_id=snapshot_id)
        return

    if all_targets and tag is not None:
        raise click.UsageError("Provide either TAG or --all, not both.")
    if not all_targets and tag is None:
        raise click.UsageError("Provide TAG, --all, or --snapshot ID.")

    restore(tag=tag, all_targets=all_targets, original=original)
