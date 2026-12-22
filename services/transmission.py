"""Small, checked wrapper around transmission-remote."""
import subprocess
import re


def command(*args):
    result = subprocess.run(
        ["transmission-remote", *map(str, args)],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or
                           f"transmission-remote exited with {result.returncode}")
    return result.stdout


def add_magnet(link):
    return command("-a", link)


def list_active():
    """Return torrent rows from transmission-remote -l (including seeding)."""
    rows = []
    output = command("-l")
    for line in output.splitlines():
        parts = line.split(None, 8)
        if len(parts) < 9 or not parts[0].isdigit():
            continue
        match = re.search(r"(\d+(?:\.\d+)?)%", parts[1])
        percent = float(match.group(1)) if match else 0.0
        rows.append({
            "id": parts[0], "percent": percent, "have": parts[2],
            "eta": parts[3], "upload": parts[4], "download": parts[5],
            "ratio": parts[6], "status": parts[7], "name": parts[8].strip()
        })
    return rows


def get_torrent_info(torrent_id):
    return command("-t", str(torrent_id), "-i")


def remove_torrent_keep_data(torrent_id):
    # -r removes only the torrent record. Never replace this with -rad.
    return command("-t", str(torrent_id), "-r")
