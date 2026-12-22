"""GoFile upload client.

GoFile assigns uploads to an available upload server. Do not post to the old
static upload.gofile.io hostname: discover a server from /servers first.
"""
from pathlib import Path
import requests
from requests_toolbelt.multipart.encoder import MultipartEncoder, MultipartEncoderMonitor
from database import upsert_upload, update_upload

API_BASE = "https://api.gofile.io"
CONNECT_TIMEOUT = 30
UPLOAD_TIMEOUT = 3600


def get_upload_server(session=None):
    client = session or requests
    response = client.get(f"{API_BASE}/servers", timeout=CONNECT_TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "ok":
        raise RuntimeError(f"GoFile server lookup failed: {payload}")
    servers = payload.get("data", {}).get("servers", [])
    if not servers:
        raise RuntimeError(f"GoFile returned no upload servers: {payload}")
    server = servers[0].get("name")
    if not server:
        raise RuntimeError(f"GoFile returned an invalid upload server: {payload}")
    return f"https://{server}.gofile.io/uploadFile"


def upload_file(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Downloaded file does not exist: {path}")
    size = path.stat().st_size
    upsert_upload(path, path.name, size, status="Connecting to GoFile", progress=0)
    try:
        upload_url = get_upload_server()
        update_upload(path, status="Uploading", progress=0, error=None)
        last_percent = -1
        with path.open("rb") as file_handle:
            encoder = MultipartEncoder(fields={
                "file": (path.name, file_handle, "application/octet-stream")
            })

            def report_progress(monitor):
                nonlocal last_percent
                percent = min(99, int(monitor.bytes_read * 100 / max(monitor.len, 1)))
                if percent != last_percent:
                    last_percent = percent
                    update_upload(path, status="Uploading", progress=percent)

            monitor = MultipartEncoderMonitor(encoder, report_progress)
            response = requests.post(
                upload_url,
                data=monitor,
                headers={"Content-Type": monitor.content_type},
                timeout=(CONNECT_TIMEOUT, UPLOAD_TIMEOUT),
            )
        response.raise_for_status()
        try:
            payload = response.json()
        except ValueError as exc:
            raise RuntimeError(f"GoFile returned non-JSON response: {response.text[:500]}") from exc
        if payload.get("status") != "ok":
            raise RuntimeError(f"GoFile upload rejected: {payload}")
        data = payload.get("data") or {}
        link = data.get("downloadPage") or data.get("link")
        if not link:
            raise RuntimeError(f"GoFile upload succeeded but no download link was returned: {payload}")
        update_upload(path, progress=100, status="Completed", gofile_link=link, error=None)
        print(f"[gofile] Uploaded {path.name}: {link}", flush=True)
        return link
    except Exception as exc:
        update_upload(path, status="Failed", error=str(exc))
        print(f"[gofile] Upload failed for {path}: {exc}", flush=True)
        raise
