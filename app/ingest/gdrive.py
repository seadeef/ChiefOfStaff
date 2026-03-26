"""Google Drive poller using `changes.list`.

Converts:
  - Google Docs → text/plain via `files.export`
  - Google Sheets → csv via `files.export`
  - PDFs → text via pdfminer.six
  - Other text/* → fetched verbatim

Stubs when creds missing.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..utils.timeparse import now_utc, parse
from .base import Ingestor
from .markdown_writer import write_and_upsert

log = get_logger(__name__)


class GdriveIngestor(Ingestor):
    source = "gdrive"

    def __init__(self):
        self._service = None

    def _get_service(self):
        if self._service is not None:
            return self._service
        settings = get_settings()
        token_path = Path(settings.absolute(settings.google_token_path))
        if not token_path.exists():
            return None
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
        except ImportError:
            log.info("google libs not installed; gdrive stubbed")
            return None
        try:
            creds = Credentials.from_authorized_user_file(str(token_path))
            self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
            return self._service
        except Exception as e:
            log.warning("gdrive auth failed: %s", e)
            return None

    def poll(self) -> list[dict[str, Any]]:
        service = self._get_service()
        if service is None:
            log.debug("gdrive stubbed (no credentials)")
            self.touch()
            return []
        out: list[dict[str, Any]] = []
        try:
            token = self.get_cursor()
            if not token:
                resp = service.changes().getStartPageToken().execute()
                token = resp.get("startPageToken")
                self.set_cursor(str(token))
                return out

            page_token: str | None = token
            while page_token:
                resp = (
                    service.changes()
                    .list(pageToken=page_token, fields="newStartPageToken, nextPageToken, changes(fileId, time, removed, file(id,name,mimeType,modifiedTime,owners))")
                    .execute()
                )
                for ch in resp.get("changes", []) or []:
                    if ch.get("removed"):
                        continue
                    f = ch.get("file") or {}
                    item = self._store_file(service, f)
                    if item:
                        out.append(item)
                page_token = resp.get("nextPageToken")
                if resp.get("newStartPageToken"):
                    self.set_cursor(str(resp["newStartPageToken"]))
                    break
        except Exception as e:
            log.exception("gdrive poll error: %s", e)
        return out

    def _store_file(self, service, f: dict[str, Any]) -> dict[str, Any] | None:
        fid = f.get("id")
        if not fid:
            return None
        mime = f.get("mimeType", "")
        name = f.get("name", fid)
        modified = parse(f.get("modifiedTime")) or now_utc()
        body = self._export_body(service, fid, mime)
        if body is None:
            return None
        owners = [o.get("emailAddress", "").lower() for o in (f.get("owners") or []) if o.get("emailAddress")]
        sender = owners[0] if owners else None
        return write_and_upsert(
            source=self.source,
            source_id=fid,
            thread_key=None,
            sender=sender,
            sender_display=(f.get("owners") or [{}])[0].get("displayName") if f.get("owners") else None,
            recipients=[],
            subject=name,
            body_text=body,
            received_at=modified,
            raw_payload={"mimeType": mime, "name": name},
            extra_metadata={"mime_type": mime, "drive_file_id": fid},
        )

    def _export_body(self, service, fid: str, mime: str) -> str | None:
        try:
            if mime == "application/vnd.google-apps.document":
                data = service.files().export(fileId=fid, mimeType="text/plain").execute()
                return data.decode("utf-8", errors="replace") if isinstance(data, bytes) else str(data)
            if mime == "application/vnd.google-apps.spreadsheet":
                data = service.files().export(fileId=fid, mimeType="text/csv").execute()
                return data.decode("utf-8", errors="replace") if isinstance(data, bytes) else str(data)
            if mime.startswith("text/"):
                req = service.files().get_media(fileId=fid)
                data = req.execute()
                return data.decode("utf-8", errors="replace") if isinstance(data, bytes) else str(data)
            if mime == "application/pdf":
                req = service.files().get_media(fileId=fid)
                data = req.execute()
                if not isinstance(data, (bytes, bytearray)):
                    return None
                try:
                    from pdfminer.high_level import extract_text

                    return extract_text(io.BytesIO(bytes(data))) or ""
                except Exception:
                    return None
        except Exception as e:
            log.debug("gdrive export %s (%s) failed: %s", fid, mime, e)
        return None
