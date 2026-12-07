# dotbackup

Encrypted backup & sync via `restic` (encryption, dedup, snapshots) + `rclone`
(transport to Google Drive), with credentials pulled automatically from `bw`
(Bitwarden CLI, once unlocked via `export BW_SESSION="$(bw unlock --raw)"`).

All configuration lives right inside this repo (`config.toml`, `targets.json`,
`excludes.txt`, `collapse_dirs.txt`).

## Install

```sh
git clone <this-repo> ~/Projects/dotbackup
uv tool install -e ~/Projects/dotbackup
```

Requires `restic`, `rclone`, and `bitwarden-cli` (`bw`).

- **Fresh machine restore**: unlock Bitwarden (`export BW_SESSION="$(bw unlock --raw)"`)
  and run `dotbackup restore --all --original`. Any remote command automatically
  pulls `~/.config/rclone/rclone.conf` from Bitwarden if it is missing.
- **First backup on a new repo**: `dotbackup run` initializes the `restic`
  repository automatically if it does not exist yet.

---

## Target management

```sh
dotbackup add zen-profile ~/.zen
dotbackup add pictures ~/Pictures
dotbackup add projects ~/Projects
dotbackup remove pictures
dotbackup list
```

## Diagnostics, lock cleanup & rclone sync

```sh
dotbackup check       # verify restic/bw/rclone (auto-restores rclone.conf if missing)
dotbackup push-rclone # save local ~/.config/rclone/rclone.conf to Bitwarden
dotbackup unlock      # remove stale locks (or --remove-all to clear all locks)
```

## Running & inspecting backups

```sh
dotbackup run
dotbackup run zen-profile
dotbackup run zen-profile projects

dotbackup du
dotbackup du projects --depth 2 --path dotbackup/

dotbackup preview
dotbackup preview projects --depth 2 --path dotbackup/

dotbackup changes
dotbackup changes projects --path dotbackup/
```

## Snapshots, stats, restore & retention

```sh
dotbackup snapshots
dotbackup stats

dotbackup restore zen-profile
dotbackup restore zen-profile --original
dotbackup restore --all
dotbackup restore --all --original
dotbackup restore --snapshot 9be6be21

dotbackup forget
dotbackup forget --keep-last 3
dotbackup forget --tag projects
```
