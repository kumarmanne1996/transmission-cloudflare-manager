"""Poll Transmission, upload completed files, then remove torrent records."""
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from config import DOWNLOAD_DIR, POLL_SECONDS
from database import update_torrent, update_upload, upload_completed
from services.transmission import list_active, get_torrent_info, remove_torrent_keep_data
from services.gofile import upload_file
from services.storage import enforce_limit

_lock = threading.Lock()
_started = False
_processed = set()


def files_for_torrent(torrent_id, torrent_name):
    """Resolve the real Transmission location before falling back to default path."""
    info = get_torrent_info(torrent_id)
    location_match = re.search(r"^Location:\s*(.+?)\s*$", info, re.MULTILINE)
    name_match = re.search(r"^Name:\s*(.+?)\s*$", info, re.MULTILINE)
    location = Path(location_match.group(1)).expanduser() if location_match else DOWNLOAD_DIR
    name = name_match.group(1).strip() if name_match else torrent_name.strip()

    candidates = [location / name, location]
    # The default download directory is also checked, for older Transmission builds
    # whose info output omits Location.
    candidates.extend([DOWNLOAD_DIR / name, DOWNLOAD_DIR / torrent_name.strip()])
    for candidate in candidates:
        try:
            if candidate.is_file():
                return [candidate]
            if candidate.is_dir():
                found = [p for p in candidate.rglob("*") if p.is_file() and
                         "incomplete" not in p.relative_to(DOWNLOAD_DIR).parts]
                if found:
                    return found
        except (OSError, ValueError):
            continue
    return []


def monitor_once():
    for torrent in list_active():
        tid = torrent["id"]
        update_torrent(tid, name=torrent["name"], percent=torrent["percent"],
                       status=torrent["status"])
        if torrent["percent"] < 100:
            continue

        try:
            paths = files_for_torrent(tid, torrent["name"])
        except Exception as exc:
            print(f"[monitor] Cannot inspect completed torrent {tid}: {exc}", flush=True)
            continue
        if not paths:
            print(f"[monitor] Torrent {tid} is 100%, but no files were found for "
                  f"'{torrent['name']}'. Check its Transmission download location.", flush=True)
            continue

        all_uploaded = True
        for path in paths:
            key = str(path.resolve())
            if key in _processed or upload_completed(path):
                _processed.add(key)
                continue
            try:
                upload_file(path)
                _processed.add(key)
            except Exception as exc:
                all_uploaded = False
                update_upload(path, status="Failed", error=str(exc))
                print(f"[monitor] Will retry {path.name} on next poll: {exc}", flush=True)

        if all_uploaded:
            try:
                remove_torrent_keep_data(tid)
                update_torrent(
                    tid, status="Uploaded", percent=100,
                    completed_at=datetime.now(timezone.utc).isoformat(),
                    removed_from_transmission=1
                )
                print(f"[monitor] Torrent {tid} removed from Transmission; files kept.", flush=True)
            except Exception as exc:
                print(f"[monitor] Uploaded files, but could not remove torrent {tid}: {exc}", flush=True)

    try:
        enforce_limit()
    except Exception as exc:
        print(f"[storage] Cleanup failed: {exc}", flush=True)


def _loop():
    while True:
        if _lock.acquire(blocking=False):
            try:
                monitor_once()
            except Exception as exc:
                print(f"[monitor] Poll failed: {exc}", flush=True)
            finally:
                _lock.release()
        time.sleep(POLL_SECONDS)


def start_monitor():
    global _started
    if not _started:
        _started = True
        threading.Thread(target=_loop, daemon=True, name="torrent-monitor").start()
