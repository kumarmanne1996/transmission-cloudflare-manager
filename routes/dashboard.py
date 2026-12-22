import re
from datetime import datetime,timezone
from flask import Blueprint,render_template,request,redirect,url_for,flash,jsonify,send_from_directory,abort
from config import DOWNLOAD_DIR,MAX_STORAGE_BYTES
from database import save_torrent,list_torrents,list_uploads
from services.transmission import add_magnet,list_active,remove_torrent_keep_data
from services.storage import total_bytes,enforce_limit
from pathlib import Path
from config import DOWNLOAD_DIR
dashboard_bp=Blueprint('dashboard',__name__)
@dashboard_bp.get('/dashboard')
def index():
    try:active=list_active(); error=None
    except Exception as e:active=[];error=str(e)
    return render_template('dashboard.html',active=active,history=list_torrents(),uploads=list_uploads(),error=error,storage_bytes=total_bytes(),max_storage=MAX_STORAGE_BYTES,download_dir=DOWNLOAD_DIR)
@dashboard_bp.post('/torrents/add')
def add():
    magnet=request.form.get('magnet_link','').strip()
    if not magnet.startswith('magnet:?'):flash('Invalid magnet link.','error');return redirect(url_for('dashboard.index'))
    try:
        before={item['id'] for item in list_active()}
        out=add_magnet(magnet)
        after=list_active()
        added=next((item for item in after if item['id'] not in before), None)
        match=re.search(r'\((\d+)\)',out)
        tid=added['id'] if added else (match.group(1) if match else None)
        name=added['name'] if added else 'New torrent'
        save_torrent(tid,name,magnet,'Queued',0,datetime.now(timezone.utc).isoformat());flash('Torrent added.','success')
    except Exception as e:flash(str(e),'error')
    return redirect(url_for('dashboard.index'))
@dashboard_bp.post('/torrents/remove/<tid>')
def remove(tid):
    try:remove_torrent_keep_data(tid);flash('Torrent ID removed; downloaded files kept.','success')
    except Exception as e:flash(str(e),'error')
    return redirect(url_for('dashboard.index'))
@dashboard_bp.post('/storage/cleanup')
def cleanup():
    removed,_=enforce_limit();flash(f'Cleanup complete; removed {len(removed)} oldest file(s).','success');return redirect(url_for('dashboard.index'))
@dashboard_bp.get('/api/status')
def status():return jsonify(active=list_active(),uploads=list_uploads(),storage_bytes=total_bytes(),max_storage=MAX_STORAGE_BYTES)

@dashboard_bp.get('/videos')
def videos():
    allowed={'.mkv','.mp4','.webm','.avi'}; items=[]
    if DOWNLOAD_DIR.exists():
        for p in sorted(DOWNLOAD_DIR.rglob('*')):
            if p.is_file() and p.suffix.lower() in allowed:
                items.append({'name':p.relative_to(DOWNLOAD_DIR).as_posix(),'size_mb':round(p.stat().st_size/1024**2,1)})
    return render_template('videos.html',videos=items)

@dashboard_bp.get('/video/<path:filename>')
def video_file(filename):
    path=(DOWNLOAD_DIR/filename).resolve()
    if DOWNLOAD_DIR.resolve() not in path.parents or path.suffix.lower() not in {'.mkv','.mp4','.webm','.avi'} or not path.is_file(): abort(404)
    return send_from_directory(DOWNLOAD_DIR,filename,conditional=True,as_attachment=False)
