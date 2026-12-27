#!/usr/bin/env python3
"""
Generalized private resumable Google Drive uploader with idempotent MD5+size verification.
Never creates public sharing links, never prints OAuth credentials, and never mutates the token file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import mimetypes
import time
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

DEFAULT_TOKEN = Path(os.environ.get("GOOGLE_DRIVE_TOKEN", "token_drive.json"))
DEFAULT_PARENT_ID = os.environ.get("GOOGLE_DRIVE_PARENT_ID", "root")
CHUNK_BYTES = 16 * 1024 * 1024


def local_md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def guess_mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    if mime:
        return mime
    if path.suffix.lower() == ".srt":
        return "text/plain"
    return "application/octet-stream"


def find_or_create_folder(svc: Any, name: str, parent_id: str) -> dict[str, Any]:
    escaped = name.replace("'", "\\'")
    res = svc.files().list(
        q=(
            f"'{parent_id}' in parents and name = '{escaped}' "
            "and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        ),
        fields="files(id,name,webViewLink)",
        pageSize=10,
    ).execute()
    existing = res.get("files", [])
    if existing:
        return dict(existing[0])
    created = svc.files().create(
        body={"name": name, "mimeType": "application/vnd.google-apps.folder", "parents": [parent_id]},
        fields="id,name,webViewLink",
    ).execute()
    return dict(created)


def upload_or_reuse(svc: Any, path: Path, folder_id: str) -> dict[str, Any]:
    size = path.stat().st_size
    md5 = local_md5(path)
    escaped = path.name.replace("'", "\\'")
    matches = svc.files().list(
        q=f"'{folder_id}' in parents and name = '{escaped}' and trashed = false",
        fields="files(id,name,size,md5Checksum,webViewLink,webContentLink)",
        pageSize=10,
    ).execute().get("files", [])

    if matches:
        m = matches[0]
        if str(m.get("size", "")) == str(size) and m.get("md5Checksum") == md5:
            return {
                "id": m["id"],
                "name": m["name"],
                "size_bytes": int(m["size"]),
                "md5Checksum": m["md5Checksum"],
                "webViewLink": m["webViewLink"],
                "webContentLink": m.get("webContentLink"),
                "status": "reused",
            }
        target_id: str | None = m["id"]
        action = "update"
    else:
        target_id = None
        action = "create"

    media = MediaFileUpload(str(path), mimetype=guess_mime(path), chunksize=CHUNK_BYTES, resumable=True)
    fields = "id,name,size,md5Checksum,webViewLink,webContentLink"
    if action == "create":
        req = svc.files().create(body={"name": path.name, "parents": [folder_id]}, media_body=media, fields=fields)
    else:
        req = svc.files().update(fileId=target_id, body={"name": path.name}, media_body=media, fields=fields)

    resp: dict[str, Any] | None = None
    retries = 0
    last_pct = -1
    while resp is None:
        try:
            status, resp = req.next_chunk()
            retries = 0
            if status:
                pct = int(status.progress() * 100)
                if pct >= last_pct + 20:
                    print(f"  {path.name}: {pct}%", flush=True)
                    last_pct = pct
        except HttpError as exc:
            if exc.resp.status in (500, 502, 503, 504) and retries < 5:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise
        except OSError:
            if retries < 5:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise

    remote_size = int(resp.get("size", -1))
    remote_md5 = str(resp.get("md5Checksum", ""))
    if remote_size != size or remote_md5 != md5:
        raise RuntimeError(
            f"Integrity mismatch for {path.name}: local=({size}, {md5}) remote=({remote_size}, {remote_md5})"
        )
    return {
        "id": resp["id"],
        "name": resp["name"],
        "size_bytes": remote_size,
        "md5Checksum": remote_md5,
        "webViewLink": resp["webViewLink"],
        "webContentLink": resp.get("webContentLink"),
        "status": f"{action}d",
    }


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Upload files privately to Google Drive with MD5 verification.")
    ap.add_argument("--folder-name", type=str, required=True, help="Target Drive folder name")
    ap.add_argument("--parent-id", type=str, default=DEFAULT_PARENT_ID, help="Parent Drive folder ID")
    ap.add_argument("--token", type=Path, default=DEFAULT_TOKEN, help="Authorized OAuth Drive JSON token path")
    ap.add_argument("--receipt", type=Path, default=None, help="Optional production_receipt.json to update and upload last")
    ap.add_argument("files", nargs="+", type=Path, help="Local files to upload")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    creds = Credentials.from_authorized_user_file(str(args.token))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    svc = build("drive", "v3", credentials=creds, cache_discovery=False)

    about = svc.about().get(fields="user(emailAddress)").execute()
    account = about.get("user", {}).get("emailAddress", "unknown")
    folder = find_or_create_folder(svc, args.folder_name, args.parent_id)
    print(f"[FOLDER] {folder['name']} ({folder['id']})", flush=True)

    uploaded = [upload_or_reuse(svc, p, folder["id"]) for p in args.files]
    record: dict[str, Any] = {
        "account": account,
        "visibility": "private",
        "folder": folder,
        "files": uploaded,
    }

    if args.receipt is not None and args.receipt.exists():
        receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
        receipt["google_drive"] = record
        args.receipt.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        receipt_entry = upload_or_reuse(svc, args.receipt, folder["id"])
        record["files"].append(receipt_entry)
        receipt["google_drive"] = record
        args.receipt.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
