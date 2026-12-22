# Transmission Cloudflare Manager for Termux

Modular Flask app with SQLite persistence, Transmission CLI integration, automatic GoFile uploads, and a 15 GiB download-folder cap.

## Install
Publish this folder to your own GitHub repository, then in Termux run:
```sh
pkg install -y curl
curl -fsSL https://raw.githubusercontent.com/YOUR_USER/YOUR_REPO/main/termux-install.sh -o termux-install.sh
REPO_URL=https://github.com/YOUR_USER/YOUR_REPO.git bash termux-install.sh
```
Or place the project at `~/transmission-cloudflare-manager` and run `bash termux-install.sh`.

First visit shows account creation; later visits show username/password login. Passwords are hashed and stored in `data/app.sqlite3`. The app uses a regular Flask session cookie, not a URL access token.

## Structure
`app.py` entry point; `config.py` settings; `database.py` SQLite; `routes/` web routes; `services/` Transmission, GoFile, monitor and storage logic; `templates/` readable HTML.

## Completion and cleanup
The background monitor checks Transmission every 15 seconds. At 100%, it locates the completed torrent data, streams each file to GoFile, and stores progress/link in SQLite. After successful upload it invokes `transmission-remote -t ID -r`: this removes only the torrent entry. Do not change this to `-rad`, which deletes data. Storage enforcement removes oldest files first above 15 GiB.

Commands: `bash termux-install.sh start|stop|restart|status|logs`.

## Notes
The app expects Transmission's default download directory at `~/storage/downloads/Transmission`. The GoFile API response can change. Review `services/monitor.py` if your Transmission CLI output or download layout differs.
