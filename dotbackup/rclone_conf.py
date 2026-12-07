"""Bitwarden-backed rclone.conf sync (auto-restore on missing + explicit push)."""

import base64
import json
import sys
from pathlib import Path

from . import shell
from .env import CONFIG


def rclone_config_exists() -> bool:
    """Return True if the configured local rclone.conf file exists."""
    return Path(CONFIG["rclone_config_path"]).expanduser().exists()


def ensure_rclone_config() -> bool:
    """Pull rclone.conf from Bitwarden if missing locally; return True if present."""
    conf_path = Path(CONFIG["rclone_config_path"]).expanduser()
    if conf_path.exists():
        return True

    item_name = CONFIG["bw_rclone_config_item_name"]
    note = shell.run_capture(["bw", "get", "notes", item_name], check=False)
    if note.returncode != 0 or not note.stdout.strip():
        print(
            f"[MISSING] No Bitwarden secure note named '{item_name}'.\n"
            "          Configure your remote with 'rclone config', then save it to\n"
            "          Bitwarden with 'dotbackup push-rclone'."
        )
        return False

    conf_path.parent.mkdir(parents=True, exist_ok=True)
    conf_path.write_text(note.stdout)
    conf_path.chmod(0o600)
    print(f"[ok]   restored rclone config from Bitwarden to {conf_path}")
    return True


def push_rclone_config() -> None:
    """Save local rclone.conf into the configured Bitwarden secure note (create or update)."""
    conf_path = Path(CONFIG["rclone_config_path"]).expanduser()
    if not conf_path.exists():
        print(f"[MISSING] {conf_path} does not exist. Run 'rclone config' first.", file=sys.stderr)
        return

    conf_text = conf_path.read_text()
    item_name = CONFIG["bw_rclone_config_item_name"]

    shell.run_capture(["bw", "sync"])
    listed = shell.run_capture(["bw", "list", "items", "--search", item_name])
    matches = [item for item in json.loads(listed.stdout or "[]") if item.get("name") == item_name]

    if len(matches) > 1:
        print(
            f"Error: multiple Bitwarden items named '{item_name}'. Clean up duplicates first.",
            file=sys.stderr,
        )
        return

    if matches:
        item = matches[0]
        item["notes"] = conf_text
        encoded = base64.b64encode(json.dumps(item).encode()).decode()
        shell.run_capture(["bw", "edit", "item", item["id"]], input_text=encoded)
        action = "Updated"
    else:
        tmpl = json.loads(shell.run_capture(["bw", "get", "template", "item"]).stdout)
        note_tmpl = json.loads(shell.run_capture(["bw", "get", "template", "item.secureNote"]).stdout)
        tmpl["type"] = 2
        tmpl["name"] = item_name
        tmpl["notes"] = conf_text
        tmpl["secureNote"] = note_tmpl
        encoded = base64.b64encode(json.dumps(tmpl).encode()).decode()
        shell.run_capture(["bw", "create", "item"], input_text=encoded)
        action = "Created"

    shell.run_capture(["bw", "sync"])
    print(f"[ok]   {action} Bitwarden secure note '{item_name}' from {conf_path}")
