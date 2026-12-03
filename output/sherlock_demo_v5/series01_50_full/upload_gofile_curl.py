#!/usr/bin/env python3
"""Parallel GoFile upload via curl (streaming) — resume into existing folder."""
from __future__ import annotations
import json, subprocess, time, sys, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

UPLOAD_DIR = Path('/workspace/output/sherlock_demo_v5/series01_50_full/gofile_upload')
OUT = Path('/workspace/output/sherlock_demo_v5/series01_50_full')
STATE = OUT / 'gofile_state.json'
LOG = OUT / 'gofile_upload_curl.log'
WORKERS = 6
lock = threading.RLock()

def log(msg):
    line=time.strftime('%H:%M:%S')+' '+msg
    print(line, flush=True)
    with lock:
        with LOG.open('a') as fh:
            fh.write(line+'\n')

def save(state):
    with lock:
        STATE.write_text(json.dumps(state, indent=2))

def servers():
    import urllib.request
    data=json.loads(urllib.request.urlopen('https://api.gofile.io/servers', timeout=30).read())
    return [s['name'] for s in data['data']['servers']]

def upload_curl(path: Path, token: str, folder_id: str, folder_code: str, server: str) -> dict:
    url=f'https://{server}.gofile.io/contents/uploadfile'
    last=None
    for attempt in range(1,5):
        try:
            # Quote local path so spaces/commas never break curl -F
            local = str(path.resolve())
            cmd=[
                'curl','-sS','--http1.1','--fail-with-body',
                '-X','POST', url,
                '-H', f'Authorization: Bearer {token}',
                '-F', f'folderId={folder_id}',
                '-F', f'file=@"{local}";type=video/mp4;filename={path.name}',
                '--max-time','10800',
            ]
            t0=time.time()
            p=subprocess.run(cmd, capture_output=True, text=True)
            if p.returncode!=0:
                raise RuntimeError((p.stderr or p.stdout)[:400])
            data=json.loads(p.stdout)
            if data.get('status')!='ok':
                raise RuntimeError(p.stdout[:400])
            info=data['data']
            dt=time.time()-t0
            mb=path.stat().st_size/1e6
            log(f'OK {path.name} {mb:.0f}MB in {dt:.0f}s ({mb/max(dt,1):.1f}MB/s) via {server}')
            return {
                'file': path.name,
                'id': info.get('fileId') or info.get('id'),
                'downloadPage': info.get('downloadPage') or f'https://gofile.io/d/{folder_code}',
                'size': path.stat().st_size,
            }
        except Exception as e:
            last=e
            log(f'FAIL {path.name} attempt {attempt}: {e}')
            try:
                server=servers()[attempt % 8]
            except Exception:
                pass
            time.sleep(2*attempt)
    raise RuntimeError(f'gave up {path.name}: {last}')

def main():
    state=json.loads(STATE.read_text())
    token=state['token']; folder_id=state['folder_id']; folder_code=state['folder_code']
    done={u['file'] for u in state.get('uploads',[])}
    files=sorted(UPLOAD_DIR.glob('*.mp4'))
    pending=[p for p in files if p.name not in done]
    srv=servers()
    log(f'resume done={len(done)} pending={len(pending)} workers={WORKERS} servers={srv[:6]}')

    def job(i_p):
        i,p=i_p
        server=srv[i % len(srv)]
        log(f'START {p.name} via {server}')
        entry=upload_curl(p, token, folder_id, folder_code, server)
        with lock:
            # dedupe by filename
            state['uploads']=[u for u in state['uploads'] if u['file']!=entry['file']]
            state['uploads'].append(entry)
            state['uploads'].sort(key=lambda u:u['file'])
            save(state)
        log(f'PROGRESS {len(state["uploads"])}/50')
        return entry

    errs=[]
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs=[ex.submit(job,(i,p)) for i,p in enumerate(pending)]
        for fut in as_completed(futs):
            try: fut.result()
            except Exception as e:
                errs.append(str(e)); log(f'ERROR {e}')

    n=len(state['uploads'])
    folder_link=f'https://gofile.io/d/{folder_code}'
    final={'folder_link':folder_link,'folder_code':folder_code,'folder_id':folder_id,'count':n,'uploads':state['uploads']}
    (OUT/'gofile_links.json').write_text(json.dumps(final, indent=2))
    lines=['# Sherlock Holmes Episodes 01–50 — GoFile (Complete)','',
           f'**Folder (all {n} full videos, numbered 01–50):** {folder_link}','',
           '| # | File |','|---|------|']
    for u in state['uploads']:
        lines.append(f"| {u['file'][:2]} | `{u['file']}` |")
    (OUT/'LINKS.md').write_text('\n'.join(lines)+'\n')
    if n<50 or errs:
        log(f'INCOMPLETE count={n} errors={len(errs)}'); sys.exit(1)
    log(f'DONE folder={folder_link} files={n}')
    print(json.dumps({'folder_link':folder_link,'count':n}, indent=2))

if __name__=='__main__':
    main()
