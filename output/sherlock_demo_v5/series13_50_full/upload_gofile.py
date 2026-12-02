#!/usr/bin/env python3
"""Upload all series 13-50 full videos into one GoFile folder."""
from __future__ import annotations
import json, time, sys
from pathlib import Path
import requests

UPLOAD_DIR = Path('/workspace/output/sherlock_demo_v5/series13_50_full/gofile_upload')
OUT = Path('/workspace/output/sherlock_demo_v5/series13_50_full')
LOG = OUT / 'gofile_upload.log'
STATE = OUT / 'gofile_state.json'

def log(msg: str):
    line = time.strftime('%H:%M:%S') + ' ' + msg
    print(line, flush=True)
    with LOG.open('a') as f:
        f.write(line + '\n')

def main():
    files = sorted(UPLOAD_DIR.glob('*.mp4'))
    if len(files) != 38:
        log(f'WARN expected 38 files, found {len(files)}')
    # guest account
    r = requests.post('https://api.gofile.io/accounts', timeout=60)
    r.raise_for_status()
    acc = r.json()['data']
    token = acc['token']
    root = acc['rootFolder']
    log(f'account={acc["id"]} root={root}')

    # create folder
    r = requests.post(
        'https://api.gofile.io/contents/createFolder',
        headers={'Authorization': f'Bearer {token}'},
        data={'parentFolderId': root, 'folderName': 'Sherlock Holmes Episodes 13-50 Full'},
        timeout=60,
    )
    r.raise_for_status()
    folder = r.json()['data']
    folder_id = folder['id']
    folder_code = folder.get('code') or folder.get('id')
    log(f'folder_id={folder_id} code={folder_code} raw={json.dumps(folder)[:400]}')

    # make public
    for attr, val in (('public', 'true'), ('directLink', 'true')):
        try:
            rr = requests.put(
                f'https://api.gofile.io/contents/{folder_id}/update',
                headers={'Authorization': f'Bearer {token}'},
                data={'attribute': attr, 'attributeValue': val},
                timeout=60,
            )
            log(f'set {attr} -> {rr.status_code} {rr.text[:200]}')
        except Exception as e:
            log(f'set {attr} failed: {e}')

    # pick server
    servers = requests.get('https://api.gofile.io/servers', timeout=30).json()['data']['servers']
    server = servers[0]['name']
    log(f'server={server}')

    results = []
    state = {'token': token, 'folder_id': folder_id, 'folder_code': folder_code, 'uploads': []}
    STATE.write_text(json.dumps(state, indent=2))

    for i, path in enumerate(files, 1):
        log(f'UPLOAD {i}/{len(files)} {path.name} ({path.stat().st_size/1e9:.2f}GB)')
        ok = False
        for attempt in range(1, 5):
            try:
                with path.open('rb') as fh:
                    resp = requests.post(
                        f'https://{server}.gofile.io/contents/uploadfile',
                        headers={'Authorization': f'Bearer {token}'},
                        files={'file': (path.name, fh)},
                        data={'folderId': folder_id},
                        timeout=60 * 60 * 3,  # up to 3h per file
                    )
                data = resp.json()
                if data.get('status') != 'ok':
                    raise RuntimeError(resp.text[:500])
                info = data['data']
                entry = {
                    'file': path.name,
                    'id': info.get('fileId') or info.get('id'),
                    'downloadPage': info.get('downloadPage'),
                    'size': path.stat().st_size,
                }
                results.append(entry)
                state['uploads'].append(entry)
                # keep latest folder code/page
                if info.get('parentFolder'):
                    state['folder_id'] = info.get('parentFolder')
                if info.get('downloadPage'):
                    # parent page often .../d/CODE — strip file if needed
                    state['downloadPage'] = info['downloadPage']
                STATE.write_text(json.dumps(state, indent=2))
                log(f'OK {path.name} -> {entry.get("downloadPage")}')
                ok = True
                break
            except Exception as e:
                log(f'FAIL attempt {attempt}: {e}')
                # refresh server
                try:
                    servers = requests.get('https://api.gofile.io/servers', timeout=30).json()['data']['servers']
                    server = servers[attempt % len(servers)]['name']
                    log(f'retry server={server}')
                except Exception:
                    pass
                time.sleep(5 * attempt)
        if not ok:
            log(f'GAVE UP on {path.name}')
            sys.exit(1)

    # folder download page
    # Prefer content code from folder create / last upload parent
    page = state.get('downloadPage')
    # If downloadPage is file-level, convert to folder via API get content
    try:
        meta = requests.get(
            f'https://api.gofile.io/contents/{folder_id}',
            headers={'Authorization': f'Bearer {token}'},
            params={'wt': '4fd6sg89d7s6'},  # website token often required for guest content fetch; may fail
            timeout=60,
        )
        log(f'folder meta {meta.status_code} {meta.text[:300]}')
    except Exception as e:
        log(f'folder meta err {e}')

    # Standard guest folder link uses code field from createFolder
    folder_link = f'https://gofile.io/d/{folder_code}' if folder_code and '-' not in str(folder_code) else None
    # createFolder may return id UUID; look for code in uploads parentFolderCode
    for u in results:
        dp = u.get('downloadPage') or ''
        if '/d/' in dp:
            # For files uploaded into a folder, downloadPage is still folder page on some API versions
            folder_link = 'https://gofile.io/d/' + dp.split('/d/')[-1].split('/')[0].split('?')[0]
            break

    final = {
        'folder_id': folder_id,
        'folder_code': folder_code,
        'folder_link': folder_link or page,
        'token': token,
        'count': len(results),
        'uploads': results,
    }
    (OUT / 'gofile_links.json').write_text(json.dumps(final, indent=2))
    links_md = ['# Sherlock Holmes Episodes 13–50 — GoFile', '',
                f'**Folder (all {len(results)} full videos):** {final["folder_link"]}', '',
                '| Ep | File | Link |', '|----|------|------|']
    for u in results:
        links_md.append(f"| {u['file'][:2]} | `{u['file']}` | {u.get('downloadPage','')} |")
    (OUT / 'LINKS.md').write_text('\n'.join(links_md) + '\n')
    log(f'DONE folder={final["folder_link"]} files={len(results)}')
    print(json.dumps({'folder_link': final['folder_link'], 'count': len(results)}, indent=2))

if __name__ == '__main__':
    main()
