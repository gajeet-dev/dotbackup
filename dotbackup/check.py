"""Prerequisite verification for restic, Bitwarden CLI, and rclone."""

import sys

from . import shell
from .env import CONFIG
from .rclone_conf import ensure_rclone_config, rclone_config_exists


def missing_tool_message(cmd: str, install_hint: str) -> str:
    """Return a consistent installation hint for a missing CLI prerequisite."""
    return f"[MISSING] {cmd} is not installed. Install it first:\n          {install_hint}"


def bw_unlocked() -> bool:
    """Return True if Bitwarden CLI reports an unlocked vault."""
    result = shell.run_capture(["bw", "status"], check=False)
    return '"status":"unlocked"' in result.stdout


def unlock_bw_message(
    prefix: str = "[MISSING] bitwarden vault isn't unlocked in this shell. Run:",
) -> str:
    """Return standard instructions for unlocking Bitwarden CLI."""
    return (
        f"{prefix}\n"
        "          bw login          (first time only on this machine)\n"
        '          export BW_SESSION="$(bw unlock --raw)"'
    )


def require_bw(action_hint: str) -> bool:
    """Verify `bw` is installed and unlocked, printing actionable hints otherwise."""
    if not shell.command_exists("bw"):
        print(missing_tool_message("bitwarden-cli (bw)", "sudo pacman -S --needed bitwarden-cli"))
        return False
    if not bw_unlocked():
        print(
            unlock_bw_message("Bitwarden vault isn't unlocked yet. Run:")
            + f"\nthen re-run '{action_hint}'."
        )
        return False
    return True


def check() -> bool:
    """Verify restic, unlocked bw vault, and rclone remote (auto-restoring rclone.conf if missing)."""
    ok = True
    remote = CONFIG["rclone_remote"]

    if shell.command_exists("restic"):
        print("[ok]   restic is installed")
    else:
        print(missing_tool_message("restic", "sudo pacman -S --needed restic"))
        ok = False

    bw_ready = False
    if shell.command_exists("bw"):
        print("[ok]   bitwarden-cli (bw) is installed")
        if bw_unlocked():
            print("[ok]   bitwarden vault is unlocked")
            bw_ready = True
        else:
            print(unlock_bw_message())
            ok = False
    else:
        print(missing_tool_message("bitwarden-cli (bw)", "sudo pacman -S --needed bitwarden-cli"))
        ok = False

    if shell.command_exists("rclone"):
        print("[ok]   rclone is installed")
        if not rclone_config_exists() and bw_ready:
            ensure_rclone_config()

        remotes = shell.run_capture(["rclone", "listremotes"], check=False).stdout.split()
        if f"{remote}:" in remotes:
            print(f"[ok]   rclone remote '{remote}' is configured")
        else:
            if not rclone_config_exists() and not bw_ready:
                print(
                    f"[MISSING] rclone remote '{remote}' is not configured (no local rclone.conf;\n"
                    "          unlock Bitwarden above so it can be restored automatically)."
                )
            else:
                print(
                    f"[MISSING] rclone remote '{remote}' is not configured.\n"
                    "          Run 'rclone config' to set it up, then 'dotbackup push-rclone'\n"
                    "          to back it up to Bitwarden."
                )
            ok = False
    else:
        print(missing_tool_message("rclone", "sudo pacman -S --needed rclone"))
        ok = False

    return ok


def require_ready(action: str) -> bool:
    """Run `check()` and print a standardized failure message if prerequisites aren't met."""
    if check():
        return True
    print(f"\nFix the items above before {action}.", file=sys.stderr)
    return False
