import os,secrets
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent
DATA_DIR=BASE_DIR/'data'; DATA_DIR.mkdir(exist_ok=True)
DB_PATH=DATA_DIR/'app.sqlite3'
DOWNLOAD_DIR=Path(os.environ.get('TRANSMISSION_DOWNLOAD_DIR',str(Path.home()/'storage/downloads/Transmission'))).expanduser()
MAX_STORAGE_BYTES=15*1024**3; POLL_SECONDS=15; GOFILE_API='https://upload.gofile.io/uploadFile'
HOST='127.0.0.1'; PORT=5000
keyfile=DATA_DIR/'flask_session_key'
if keyfile.exists(): SECRET_KEY=keyfile.read_text().strip()
else:
    SECRET_KEY=secrets.token_hex(32); keyfile.write_text(SECRET_KEY)
    try:keyfile.chmod(0o600)
    except OSError:pass
