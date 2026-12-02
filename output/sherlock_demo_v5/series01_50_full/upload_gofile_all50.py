#!/usr/bin/env python3
"""Upload Sherlock episodes 01–50 into one numbered GoFile folder."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

UPLOAD_DIR = Path("/workspace/output/sherlock_demo_v5/series01_50_full/gofile_upload")
OUT = Path("/workspace/output/sherlock_demo_v5/series01_50_full")
LOG = OUT / "gofile_upload.log"
STATE = OUT / "gofile_state.json"
EXPECTED = 50


def log(msg: str) -> None:
    line = time.strftime("%H:%M:%S") + " " + msg
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def main() -> None:
    files = sorted(UPLOAD_DIR.glob("*.mp4"))
    if len(files) != EXPECTED:
        log(f"ERROR expected {EXPECTED} files, found {len(files)}")
        sys.exit(1)

    r = requests.post("https://api.gofile.io/accounts", timeout=60)
    r.raise_for_status()
    acc = r.json()["data"]
    token = acc["token"]
    root = acc["rootFolder"]
    log(f"account={acc['id']} root={root}")

    r = requests.post(
        "https://api.gofile.io/contents/createFolder",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "parentFolderId": root,
            "folderName": "Sherlock Holmes Episodes 01-50 Full (Complete)",
        },
        timeout=60,
    )
    r.raise_for_status()
    folder = r.json()["data"]
    folder_id = folder["id"]
    folder_code = folder.get("code") or folder_id
    log(f"folder_id={folder_id} code={folder_code}")

    rr = requests.put(
        f"https://api.gofile.io/contents/{folder_id}/update",
        headers={"Authorization": f"Bearer {token}"},
        data={"attribute": "public", "attributeValue": "true"},
        timeout=60,
    )
    log(f"set public -> {rr.status_code}")

    servers = requests.get("https://api.gofile.io/servers", timeout=30).json()["data"]["servers"]
    server = servers[0]["name"]
    log(f"server={server}")

    results = []
    state = {
        "token": token,
        "folder_id": folder_id,
        "folder_code": folder_code,
        "downloadPage": f"https://gofile.io/d/{folder_code}",
        "uploads": [],
    }
    STATE.write_text(json.dumps(state, indent=2))

    for i, path in enumerate(files, 1):
        log(f"UPLOAD {i}/{len(files)} {path.name} ({path.stat().st_size / 1e9:.2f}GB)")
        ok = False
        for attempt in range(1, 5):
            try:
                with path.open("rb") as fh:
                    resp = requests.post(
                        f"https://{server}.gofile.io/contents/uploadfile",
                        headers={"Authorization": f"Bearer {token}"},
                        files={"file": (path.name, fh)},
                        data={"folderId": folder_id},
                        timeout=60 * 60 * 3,
                    )
                data = resp.json()
                if data.get("status") != "ok":
                    raise RuntimeError(resp.text[:500])
                info = data["data"]
                entry = {
                    "file": path.name,
                    "id": info.get("fileId") or info.get("id"),
                    "downloadPage": info.get("downloadPage") or f"https://gofile.io/d/{folder_code}",
                    "size": path.stat().st_size,
                }
                results.append(entry)
                state["uploads"].append(entry)
                STATE.write_text(json.dumps(state, indent=2))
                log(f"OK {path.name}")
                ok = True
                break
            except Exception as e:
                log(f"FAIL attempt {attempt}: {e}")
                try:
                    servers = requests.get("https://api.gofile.io/servers", timeout=30).json()["data"]["servers"]
                    server = servers[attempt % len(servers)]["name"]
                    log(f"retry server={server}")
                except Exception:
                    pass
                time.sleep(5 * attempt)
        if not ok:
            log(f"GAVE UP on {path.name}")
            sys.exit(1)

    folder_link = f"https://gofile.io/d/{folder_code}"
    final = {
        "folder_link": folder_link,
        "folder_code": folder_code,
        "folder_id": folder_id,
        "count": len(results),
        "uploads": results,
    }
    (OUT / "gofile_links.json").write_text(json.dumps(final, indent=2))
    lines = [
        "# Sherlock Holmes Episodes 01–50 — GoFile (Complete)",
        "",
        f"**Folder (all {len(results)} full videos, numbered 01–50):** {folder_link}",
        "",
        "| # | File |",
        "|---|------|",
    ]
    for u in results:
        lines.append(f"| {u['file'][:2]} | `{u['file']}` |")
    (OUT / "LINKS.md").write_text("\n".join(lines) + "\n")
    log(f"DONE folder={folder_link} files={len(results)}")
    print(json.dumps({"folder_link": folder_link, "count": len(results)}, indent=2))


if __name__ == "__main__":
    main()
