import threading,time
from datetime import datetime,timezone
from config import DOWNLOAD_DIR,POLL_SECONDS
from database import update_torrent,update_upload,upload_completed
from services.transmission import list_active,remove_torrent_keep_data
from services.gofile import upload_file
from services.storage import enforce_limit
lock=threading.Lock(); started=False; processed=set()
def files_for(name):
    p=DOWNLOAD_DIR/name
    if p.is_file():return [p]
    if p.is_dir():return [x for x in p.rglob('*') if x.is_file()]
    return []
def monitor_once():
    for t in list_active():
        tid=t['id']; update_torrent(tid,name=t['name'],percent=t['percent'],status=t['status'])
        if t['percent']<100:continue
        paths=files_for(t['name'])
        if not paths:continue
        success=True
        for p in paths:
            if str(p) in processed or upload_completed(p):
                processed.add(str(p)); continue
            try:upload_file(p); processed.add(str(p))
            except Exception as e:success=False; update_upload(p,status='Failed',error=str(e))
        if success:
            remove_torrent_keep_data(tid)
            update_torrent(tid,status='Uploaded',percent=100,completed_at=datetime.now(timezone.utc).isoformat(),removed_from_transmission=1)
    enforce_limit()
def loop():
    while True:
        if lock.acquire(False):
            try:monitor_once()
            except Exception as e:print('[monitor]',e,flush=True)
            finally:lock.release()
        time.sleep(POLL_SECONDS)
def start_monitor():
    global started
    if not started:started=True; threading.Thread(target=loop,daemon=True).start()
