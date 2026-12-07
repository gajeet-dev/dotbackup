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

- **Fresh machine restore** (already set up): log in and unlock Bitwarden
  (`bw login && export BW_SESSION="$(bw unlock --raw)"`), then run:
  ```sh
  dotbackup restore --all --original
  ```
  Any remote command automatically pulls `~/.config/rclone/rclone.conf` from
  Bitwarden if it is missing.

---

## First-time setup (for your own Google Drive)

If you forked/cloned this repo for your own account, do these steps once:

1. **Adjust `config.toml`** (optional): set `rclone_remote`, `rclone_repo_path`,
   and the Bitwarden item names (`bw_restic_item_name`,
   `bw_rclone_config_item_name`) if you want custom names.

2. **Create your restic encryption password in Bitwarden**:
   Create a Login/Password item in Bitwarden named `dotmanager-restic-repo`
   (matching `bw_restic_item_name` in `config.toml`) and store a strong
   password in its Password field. This encrypts all your snapshots.

3. **Create a Google Drive OAuth app (free, avoids shared rate limits)**:
   - In [Google Cloud Console](https://console.cloud.google.com/), create a
     project and enable **Google Drive API**.
   - Configure **Google Auth Platform / OAuth consent screen** as **External**,
     add your Gmail under **Test users** (or complete Branding and click
     **Publish app**—without submitting for verification—to avoid 7-day
     token expiry).
   - Under **Clients / Credentials**, create an **OAuth client ID** of type
     **Desktop app** and copy the Client ID and Client Secret.

4. **Configure `rclone` and save it to Bitwarden**:

   ```sh
   rclone config create gdrive drive \
     client_id="YOUR_CLIENT_ID" \
     client_secret="YOUR_CLIENT_SECRET" \
     scope=drive \
     use_trash=false
   ```

   (`use_trash=false` ensures `dotbackup forget` frees Drive quota immediately
   instead of moving deleted chunks to Trash for 30 days.)

   Then unlock Bitwarden and upload your `rclone.conf` into the
   `dotmanager-rclone-conf` secure note (auto-created if missing):

   ```sh
   bw login
   export BW_SESSION="$(bw unlock --raw)"
   dotbackup push-rclone
   ```

5. **Set your own targets & run your first backup**:
   Replace the sample entries in `targets.json` using `dotbackup remove` /
   `dotbackup add`, check `excludes.txt`, and run:
   ```sh
   dotbackup preview   # verify what will be uploaded (offline)
   dotbackup run       # auto-initializes the restic repo on first run
   ```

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
