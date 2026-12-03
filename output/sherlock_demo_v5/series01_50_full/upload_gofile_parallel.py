#!/usr/bin/env python3
"""Fast parallel resume upload into existing GoFile folder (01-50)."""
from __future__ import annotations

import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

UPLOAD_DIR = Path("/workspace/output/sherlock_demo_v5/series01_50_full/gofile_upload")
OUT = Path("/workspace/output/sherlock_demo_v5/series01_50_full")
STATE = OUT / "gofile_state.json"
LOG = OUT / "gofile_upload_parallel.log"
WORKERS = 4

lock = threading.Lock()


def log(msg: str) -> None:
    line = time.strftime("%H:%M:%S") + " " + msg
    print(line, flush=True)
    with lock:
        with LOG.open("a") as f:
            f.write(line + "\n")


def save_state(state: dict) -> None:
    with lock:
        STATE.write_text(json.dumps(state, indent=2))


def upload_one(path: Path, token: str, folder_id: str, folder_code: str, server: str) -> dict:
    last_err = None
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
                raise RuntimeError(resp.text[:400])
            info = data["data"]
            return {
                "file": path.name,
                "id": info.get("fileId") or info.get("id"),
                "downloadPage": info.get("downloadPage") or f"https://gofile.io/d/{folder_code}",
                "size": path.stat().st_size,
            }
        except Exception as e:
            last_err = e
            log(f"FAIL {path.name} attempt {attempt}: {e}")
            try:
                servers = requests.get("https://api.gofile.io/servers", timeout=30).json()["data"]["servers"]
                server = servers[attempt % len(servers)]["name"]
            except Exception:
                pass
            time.sleep(3 * attempt)
    raise RuntimeError(f"gave up {path.name}: {last_err}")


def main() -> None:
    state = json.loads(STATE.read_text())
    token = state["token"]
    folder_id = state["folder_id"]
    folder_code = state["folder_code"]
    done_names = {u["file"] for u in state.get("uploads", [])}

    files = sorted(UPLOAD_DIR.glob("*.mp4"))
    pending = [p for p in files if p.name not in done_names]
    log(f"resume: done={len(done_names)} pending={len(pending)} workers={WORKERS}")

    servers = requests.get("https://api.gofile.io/servers", timeout=30).json()["data"]["servers"]
    # round-robin servers across workers
    server_names = [s["name"] for s in servers[: max(WORKERS, 4)]]

    def job(idx_path):
        idx, path = idx_path
        server = server_names[idx % len(server_names)]
        log(f"START {path.name} via {server}")
        entry = upload_one(path, token, folder_id, folder_code, server)
        with lock:
            state["uploads"].append(entry)
            # keep uploads sorted by filename for numbering
            state["uploads"].sort(key=lambda u: u["file"])
            save_state(state)
        log(f"OK {path.name} ({len(state['uploads'])}/50)")
        return entry

    errors = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(job, (i, p)): p for i, p in enumerate(pending)}
        for fut in as_completed(futs):
            try:
                fut.result()
            except Exception as e:
                errors.append(str(e))
                log(f"ERROR {e}")

    n = len(state["uploads"])
    folder_link = f"https://gofile.io/d/{folder_code}"
    final = {
        "folder_link": folder_link,
        "folder_code": folder_code,
        "folder_id": folder_id,
        "count": n,
        "uploads": state["uploads"],
    }
    # no token in committed artifact
    (OUT / "gofile_links.json").write_text(json.dumps(final, indent=2))
    lines = [
        "# Sherlock Holmes Episodes 01–50 — GoFile (Complete)",
        "",
        f"**Folder (all {n} full videos, numbered 01–50):** {folder_link}",
        "",
        "| # | File |",
        "|---|------|",
    ]
    for u in sorted(state["uploads"], key=lambda x: x["file"]):
        lines.append(f"| {u['file'][:2]} | `{u['file']}` |")
    (OUT / "LINKS.md").write_text("\n".join(lines) + "\n")

    if errors or n < 50:
        log(f"INCOMPLETE count={n} errors={len(errors)}")
        sys.exit(1)
    log(f"DONE folder={folder_link} files={n}")
    print(json.dumps({"folder_link": folder_link, "count": n}, indent=2))


if __name__ == "__main__":
    main()
