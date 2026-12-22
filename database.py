import sqlite3
from contextlib import contextmanager
from config import DB_PATH
@contextmanager
def dbconn():
    c=sqlite3.connect(DB_PATH,timeout=30); c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA journal_mode=WAL'); yield c; c.commit()
    finally:c.close()
def init_db():
    with dbconn() as c:
        c.executescript("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,created_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS torrents(id INTEGER PRIMARY KEY,transmission_id TEXT,name TEXT NOT NULL,magnet_link TEXT,status TEXT,percent REAL DEFAULT 0,submitted_at TEXT,completed_at TEXT,removed_from_transmission INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS uploads(id INTEGER PRIMARY KEY,file_path TEXT UNIQUE,file_name TEXT,size_bytes INTEGER,progress INTEGER,status TEXT,gofile_link TEXT,error TEXT,created_at TEXT,updated_at TEXT);")
def user_exists():
    with dbconn() as c:return c.execute('SELECT 1 FROM users LIMIT 1').fetchone() is not None
def get_user(name):
    with dbconn() as c:
        r=c.execute('SELECT * FROM users WHERE username=?',(name,)).fetchone(); return dict(r) if r else None
def create_user(name,pw,now):
    with dbconn() as c:c.execute('INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)',(name,pw,now))
def save_torrent(tid,name,magnet,status,percent,now):
    with dbconn() as c:c.execute('INSERT INTO torrents(transmission_id,name,magnet_link,status,percent,submitted_at) VALUES(?,?,?,?,?,?)',(str(tid) if tid else None,name,magnet,status,percent,now))
def update_torrent(tid,**v):
    allowed={'name','status','percent','completed_at','removed_from_transmission'}; v={k:x for k,x in v.items() if k in allowed}
    if v:
        with dbconn() as c:c.execute('UPDATE torrents SET '+','.join(k+'=?' for k in v)+' WHERE transmission_id=?',(*v.values(),str(tid)))
def list_torrents():
    with dbconn() as c:return [dict(x) for x in c.execute('SELECT * FROM torrents ORDER BY id DESC LIMIT 200')]
def upsert_upload(path,name,size,status='Pending',progress=0,link=None,error=None):
    from datetime import datetime,timezone
    now=datetime.now(timezone.utc).isoformat()
    with dbconn() as c:c.execute('INSERT INTO uploads(file_path,file_name,size_bytes,progress,status,gofile_link,error,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(file_path) DO UPDATE SET file_name=excluded.file_name,size_bytes=excluded.size_bytes,progress=excluded.progress,status=excluded.status,gofile_link=excluded.gofile_link,error=excluded.error,updated_at=excluded.updated_at',(str(path),name,size,progress,status,link,error,now,now))
def update_upload(path,**v):
    from datetime import datetime,timezone
    v['updated_at']=datetime.now(timezone.utc).isoformat(); allowed={'progress','status','gofile_link','error','size_bytes','updated_at'}; v={k:x for k,x in v.items() if k in allowed}
    with dbconn() as c:c.execute('UPDATE uploads SET '+','.join(k+'=?' for k in v)+' WHERE file_path=?',(*v.values(),str(path)))
def list_uploads():
    with dbconn() as c:return [dict(x) for x in c.execute('SELECT * FROM uploads ORDER BY id DESC LIMIT 300')]

def upload_completed(path):
    with dbconn() as c:
        r=c.execute("SELECT status FROM uploads WHERE file_path=?",(str(path),)).fetchone()
        return bool(r and r['status']=='Completed')
