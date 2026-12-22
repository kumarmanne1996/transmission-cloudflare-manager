from config import DOWNLOAD_DIR,MAX_STORAGE_BYTES
def files():
    if not DOWNLOAD_DIR.exists():return []
    out=[]
    for p in DOWNLOAD_DIR.rglob('*'):
        if p.is_file() and 'incomplete' not in p.relative_to(DOWNLOAD_DIR).parts:
            try:out.append((p,p.stat().st_size,p.stat().st_mtime))
            except OSError:pass
    return out
def total_bytes():return sum(s for _,s,_ in files())
def enforce_limit():
    allfiles=files(); total=sum(s for _,s,_ in allfiles); removed=[]
    for p,size,_ in sorted(allfiles,key=lambda x:x[2]):
        if total<=MAX_STORAGE_BYTES:break
        try:p.unlink(); total-=size; removed.append(str(p))
        except OSError:pass
    for d in sorted((x for x in DOWNLOAD_DIR.rglob('*') if x.is_dir()),key=lambda x:len(x.parts),reverse=True) if DOWNLOAD_DIR.exists() else []:
        try:d.rmdir()
        except OSError:pass
    return removed,total
