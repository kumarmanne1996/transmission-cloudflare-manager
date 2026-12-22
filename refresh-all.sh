#!/data/data/com.termux/files/usr/bin/bash
# Update the entire project from GitHub and restart Flask. No Termux package reinstall.
# Usage: bash refresh-all.sh [branch]
set -Eeuo pipefail
PROJECT_DIR="${PROJECT_DIR:-$HOME/transmission-cloudflare-manager}"
BRANCH="${1:-main}"
cd "$PROJECT_DIR"
[[ -d .git ]] || { echo "ERROR: $PROJECT_DIR is not a Git clone"; exit 1; }

echo "Pulling origin/$BRANCH..."
git pull --ff-only origin "$BRANCH"
if [[ -x venv/bin/pip ]]; then
  echo "Synchronizing Python dependencies in the existing virtual environment..."
  venv/bin/pip install -r requirements.txt
fi
if [[ -f flask.pid ]]; then
  pid="$(cat flask.pid 2>/dev/null || true)"
  [[ "$pid" =~ ^[0-9]+$ ]] && kill "$pid" 2>/dev/null || true
  rm -f flask.pid
fi
pkill -f '[p]ython app.py' 2>/dev/null || true
sleep 2
[[ -x venv/bin/python ]] || { echo "ERROR: venv/bin/python not found. Run the main installer once."; exit 1; }
nohup "$PROJECT_DIR/venv/bin/python" "$PROJECT_DIR/app.py" >> "$PROJECT_DIR/flask.log" 2>&1 < /dev/null &
echo $! > flask.pid
sleep 2
curl -fsS http://127.0.0.1:5000/health >/dev/null && echo "Project refresh successful." || {
  echo "Flask health check failed. Inspect: tail -n 80 $PROJECT_DIR/flask.log"; exit 1;
}
