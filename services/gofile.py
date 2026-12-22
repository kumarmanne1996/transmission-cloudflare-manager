from pathlib import Path
import requests
from requests_toolbelt.multipart.encoder import MultipartEncoder,MultipartEncoderMonitor
from config import GOFILE_API
from database import upsert_upload,update_upload
def upload_file(path):
    path=Path(path); size=path.stat().st_size; upsert_upload(path,path.name,size,status='Uploading')
    with path.open('rb') as f:
        enc=MultipartEncoder(fields={'file':(path.name,f,'application/octet-stream')}); last=[-1]
        def progress(m):
            pct=min(99,int(m.bytes_read*100/max(m.len,1)))
            if pct!=last[0]:last[0]=pct; update_upload(path,progress=pct,status='Uploading')
        mon=MultipartEncoderMonitor(enc,progress)
        response=requests.post(GOFILE_API,data=mon,headers={'Content-Type':mon.content_type},timeout=(30,3600))
    response.raise_for_status(); data=response.json()
    if data.get('status')!='ok':raise RuntimeError(data.get('message','GoFile upload failed'))
    info=data.get('data',{}); link=info.get('downloadPage') or info.get('link')
    if not link:raise RuntimeError('GoFile did not return a link')
    update_upload(path,progress=100,status='Completed',gofile_link=link,error=None); return link
