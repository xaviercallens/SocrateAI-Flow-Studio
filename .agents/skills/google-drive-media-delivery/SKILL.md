---
name: google-drive-media-delivery
description: Export source manuscripts from Google Docs and upload generated videos, subtitles, QA contact sheets, and production receipts privately to Google Drive using resumable 16 MiB chunked uploads with strict local-vs-remote MD5 and byte-size verification.
---

# Google Drive Media Delivery (Private, Resumable, MD5-Verified)

Safely pull source documents from Google Drive and deliver large rendered media bundles (`MP4`, `SRT`, `PNG`, `JSON`) into Xavier's private Drive without duplicating files or leaking OAuth credentials.

> Companion script: `tools/upload_to_drive.py`.
> Python environment: `~/cicatrice_dor_spotify_studio/.venv/bin/python3`.

---

## 1. Security & Hygiene Rules

1. **Private by default**: Never grant `anyone` / link-sharing permissions unless explicitly requested by the user.
2. **OAuth token protection**: Load the authorized Drive OAuth file only via `Credentials.from_authorized_user_file(...)`, refresh **in memory only**, never print token contents, and never overwrite/commit the token file.
3. **Unique folder per deliverable**: Create one clearly named folder under `My Drive` (`<DRIVE_PARENT_FOLDER_ID>`) or the user-specified parent folder (`LL-14`, `LL-27`).

---

## 2. Export Source Google Doc Manuscript

When a user provides a Google Doc URL (`https://docs.google.com/document/d/<DOC_ID>/...`) and direct `curl` returns HTTP `401`, export cleanly via Drive API `text/plain` using the pre-authorized `googleapiclient` venv:

```python
svc = build("drive", "v3", credentials=creds, cache_discovery=False)
data = svc.files().export(fileId=doc_id, mimeType="text/plain").execute()
Path(out_txt).write_bytes(data)
```

---

## 3. Private Resumable Bundle Upload (`upload_to_drive.py`)

Upload the companion files first, update `production_receipt.json` with the Drive URLs, and upload the receipt last (idempotent — re-running reuses files whose remote `size` and `md5Checksum` already match local disk):

```bash
~/cicatrice_dor_spotify_studio/.venv/bin/python3 \
  tools/upload_to_drive.py \
  --folder-name "<Titre du projet> (Vidéo Flow 1080p)" \
  --receipt <OUTPUT_DIR>/<project_slug>/production_receipt.json \
  <OUTPUT_DIR>/<project_slug>/final/<clean>.mp4 \
  <OUTPUT_DIR>/<project_slug>/final/<subtitled>.mp4 \
  <OUTPUT_DIR>/<project_slug>/final/<subs>.srt \
  <OUTPUT_DIR>/<project_slug>/final/master_overview_sheet.png
```

---

## 4. Verification & User Communication

- Confirm exit code `0` and `size_bytes` + `md5Checksum` verification printed for every file.
- Validate the updated receipt via `python3 -m json.tool <receipt> >/dev/null`.
- Return clickable Drive links (`https://drive.google.com/file/d/<ID>/view?usp=drivesdk` and folder URL `https://drive.google.com/drive/folders/<FOLDER_ID>`) plus clickable `file://` local links.
- Remind the user transparently that Google Drive may take a few minutes to finish transcoding 1080p streaming previews, while direct download and local playback work immediately.
