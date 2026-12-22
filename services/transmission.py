import subprocess
def command(*args):
    r=subprocess.run(['transmission-remote',*map(str,args)],capture_output=True,text=True,timeout=45)
    if r.returncode:raise RuntimeError(r.stderr.strip() or r.stdout.strip() or 'Transmission command failed')
    return r.stdout
def add_magnet(link):return command('-a',link)
def list_active():
    rows=[]
    for line in command('-l').splitlines():
        p=line.split(None,8)
        if len(p)<9 or not p[0].isdigit():continue
        try:percent=float(p[1].rstrip('%'))
        except ValueError:percent=0
        rows.append(dict(id=p[0],percent=percent,have=p[2],eta=p[3],upload=p[4],download=p[5],ratio=p[6],status=p[7],name=p[8]))
    return rows
def remove_torrent_keep_data(tid):return command('-t',str(tid),'-r')
