"""Google Drive MCP server.

Tools:
- list_files, read_file (read-only)
- create_doc, create_folder, upload_file, share_file, edit_doc (approval-gated)
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from app.logging import get_logger
from app.side_effects import recorder as sfx
from mcp_servers._runtime import google_service, stubbed

log = get_logger("mcp.gdrive")


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("gdrive")

    @mcp.tool()
    def list_files(query: str | None = None, page_size: int = 50) -> Any:
        """List files matching a Drive query (defaults to recent, non-trashed)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials")
        q = query or "trashed = false"
        resp = svc.files().list(
            q=q,
            pageSize=page_size,
            fields="files(id,name,mimeType,modifiedTime,owners(emailAddress,displayName))",
            orderBy="modifiedTime desc",
        ).execute()
        return {"files": resp.get("files", [])}

    @mcp.tool()
    def read_file(file_id: str) -> Any:
        """Return the text contents of a Drive file (docs → text, sheets → csv, text/* verbatim)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", file_id=file_id)
        meta = svc.files().get(fileId=file_id, fields="name,mimeType").execute()
        mime = meta.get("mimeType", "")
        try:
            if mime == "application/vnd.google-apps.document":
                data = svc.files().export(fileId=file_id, mimeType="text/plain").execute()
            elif mime == "application/vnd.google-apps.spreadsheet":
                data = svc.files().export(fileId=file_id, mimeType="text/csv").execute()
            elif mime.startswith("text/"):
                data = svc.files().get_media(fileId=file_id).execute()
            else:
                return {"error": f"unsupported mime {mime}"}
            if isinstance(data, (bytes, bytearray)):
                text = data.decode("utf-8", errors="replace")
            else:
                text = str(data)
            return {"name": meta.get("name"), "mimeType": mime, "text": text}
        except Exception as e:  # pragma: no cover
            return {"error": str(e)}

    @mcp.tool()
    def create_doc(name: str, body: str, parent_folder_id: str | None = None) -> Any:
        """Create a new Google Doc with the given body (approval-gated)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", name=name)
        meta = {"name": name, "mimeType": "application/vnd.google-apps.document"}
        if parent_folder_id:
            meta["parents"] = [parent_folder_id]
        from googleapiclient.http import MediaIoBaseUpload  # type: ignore

        media = MediaIoBaseUpload(io.BytesIO(body.encode("utf-8")), mimetype="text/plain", resumable=False)
        resp = svc.files().create(body=meta, media_body=media, fields="id,webViewLink,name").execute()
        sfx.emit(
            kind="doc_created",
            summary=f"doc {name}",
            payload={"file_id": resp.get("id"), "name": name},
            external_id=resp.get("id"),
            reversible=True,
            undo_payload={"file_id": resp.get("id")},
        )
        return {"file_id": resp.get("id"), "link": resp.get("webViewLink"), "name": resp.get("name")}

    @mcp.tool()
    def create_folder(name: str, parent_folder_id: str | None = None) -> Any:
        """Create a new Drive folder (approval-gated)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", name=name)
        meta = {"name": name, "mimeType": "application/vnd.google-apps.folder"}
        if parent_folder_id:
            meta["parents"] = [parent_folder_id]
        resp = svc.files().create(body=meta, fields="id,name").execute()
        sfx.emit(
            kind="folder_created",
            summary=f"folder {name}",
            payload={"folder_id": resp.get("id"), "name": name},
            external_id=resp.get("id"),
            reversible=True,
            undo_payload={"folder_id": resp.get("id")},
        )
        return {"folder_id": resp.get("id"), "name": resp.get("name")}

    @mcp.tool()
    def upload_file(local_path: str, name: str | None = None, parent_folder_id: str | None = None) -> Any:
        """Upload a local file to Drive (approval-gated)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", path=local_path)
        from googleapiclient.http import MediaFileUpload  # type: ignore

        p = Path(local_path)
        if not p.exists():
            return {"error": f"missing {local_path}"}
        meta: dict[str, Any] = {"name": name or p.name}
        if parent_folder_id:
            meta["parents"] = [parent_folder_id]
        media = MediaFileUpload(str(p), resumable=False)
        resp = svc.files().create(body=meta, media_body=media, fields="id,name,webViewLink").execute()
        sfx.emit(
            kind="file_uploaded",
            summary=f"upload {p.name}",
            payload={"file_id": resp.get("id"), "name": meta["name"]},
            external_id=resp.get("id"),
            reversible=True,
            undo_payload={"file_id": resp.get("id")},
        )
        return {"file_id": resp.get("id"), "link": resp.get("webViewLink")}

    @mcp.tool()
    def share_file(file_id: str, email: str, role: str = "reader") -> Any:
        """Share a file with a user via Drive permissions (approval-gated)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", file_id=file_id)
        perm = {"type": "user", "role": role, "emailAddress": email}
        resp = svc.permissions().create(fileId=file_id, body=perm, fields="id").execute()
        sfx.emit(
            kind="file_shared",
            summary=f"shared {file_id} with {email} ({role})",
            payload={"file_id": file_id, "email": email, "role": role, "permission_id": resp.get("id")},
            external_id=resp.get("id"),
            reversible=True,
            undo_payload={"file_id": file_id, "permission_id": resp.get("id")},
        )
        return {"permission_id": resp.get("id")}

    @mcp.tool()
    def edit_doc(file_id: str, new_body: str) -> Any:
        """Replace the full text of a Google Doc (approval-gated)."""
        svc = google_service("drive", "v3")
        if svc is None:
            return stubbed("no gdrive credentials", file_id=file_id)
        from googleapiclient.http import MediaIoBaseUpload  # type: ignore

        media = MediaIoBaseUpload(io.BytesIO(new_body.encode("utf-8")), mimetype="text/plain", resumable=False)
        resp = svc.files().update(fileId=file_id, media_body=media, fields="id").execute()
        sfx.emit(
            kind="doc_edited",
            summary=f"doc {file_id} rewritten",
            payload={"file_id": file_id, "bytes": len(new_body)},
            external_id=file_id,
            reversible=False,
        )
        return {"file_id": resp.get("id")}

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
