from core.config import SCOPES
import os, json, base64, hashlib, tempfile
from core.logger import setup_logger
logger = setup_logger(__name__)

from typing import List, Optional, Dict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from email.mime.text import MIMEText

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request


class MailClient:
    def __init__(self, client_secret_upload):
        """
        Initialize with the uploaded client_secret.json (Streamlit file-like object).
        Stores the uploaded contents in a temp file and prepares a token path based on a hash.
        """
        if not client_secret_upload:
            raise ValueError("⚠️ You must upload a client_secret.json file.")

        content = client_secret_upload.read()
        hash_key = hashlib.md5(content).hexdigest()[:8]

        tmp_path = os.path.join(
            tempfile.gettempdir(),
            f"client_secret_{hash_key}.json"
        )
        with open(tmp_path, "wb") as f:
            f.write(content)
        self.client_secret_path = tmp_path

        # Persist token per uploaded client secret
        self.token_path = os.path.join(
            tempfile.gettempdir(),
            f"token_{hash_key}.json"
        )

        self._service = None

    # ---------- helpers ----------

    def _to_local_iso(self, internal_ms: int) -> str:
        """Convert Gmail internalDate (ms) to configured timezone ISO string (defaults to IST)."""
        try:
            tz = ZoneInfo(os.getenv("TIMEZONE", "Asia/Kolkata"))
        except Exception:
            tz = timezone.utc
        dt_utc = datetime.fromtimestamp(internal_ms / 1000, tz=timezone.utc)
        return dt_utc.astimezone(tz).isoformat()

    def _ensure_credentials(self):
        """
        Build and cache the Gmail API service, refreshing/creating credentials as needed.
        """
        if self._service:
            return self._service

        creds = None
        if os.path.exists(self.token_path):
            try:
                creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
            except Exception:
                creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    creds = None

            if not creds:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.client_secret_path, SCOPES
                )
                try:
                    creds = flow.run_local_server(port=0)
                except Exception as e:
                    logger.exception("OAuth run_local_server failed")
                    raise RuntimeError(
                        "Failed to complete OAuth flow. "
                        "Check client_secret.json and that a browser can open the auth URL. "
                        + str(e)
                    )
                with open(self.token_path, "w") as token:
                    token.write(creds.to_json())

        self._service = build("gmail", "v1", credentials=creds)
        return self._service

    # ---------- fast list (headers/snippets) ----------

    def fetch_email_headers(
        self,
        limit: int = 100,
        q: Optional[str] = None,
        label_ids: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Efficiently fetch message headers/snippets using a list call + batch metadata gets.
        Returns a list of dicts: id, threadId, from, subject, snippet, date (UTC Z), date_local (TZ).
        """
        service = self._ensure_credentials()
        label_ids = label_ids or ["INBOX"]

        # 1) List only message IDs (cheap)
        resp = service.users().messages().list(
            userId="me",
            labelIds=label_ids,
            q=q,
            maxResults=min(int(limit), 500),
        ).execute()

        ids = [m["id"] for m in resp.get("messages", [])]
        if not ids:
            return []

        # 2) Batch get metadata for each id
        results: Dict[str, Dict] = {}

        def _cb(request_id, response, exception):
            if exception is None and response:
                # Extract headers
                hdrs = {}
                for h in (response.get("payload", {}) or {}).get("headers", []):
                    name = (h.get("name") or "").lower()
                    if name in ("from", "subject", "date"):
                        hdrs[name] = h.get("value")

                internal_ms = int(response.get("internalDate", "0"))
                results[request_id] = {
                    "id": response.get("id"),
                    "threadId": response.get("threadId"),
                    "from": hdrs.get("from", ""),
                    "subject": hdrs.get("subject", ""),
                    "snippet": response.get("snippet", ""),
                    "date": (
                        datetime.fromtimestamp(internal_ms / 1000, tz=timezone.utc)
                        .isoformat()
                        .replace("+00:00", "Z")
                        if internal_ms
                        else None
                    ),
                    "date_local": (
                        self._to_local_iso(internal_ms) if internal_ms else None
                    ),
                }
            else:
                results[request_id] = {
                    "id": request_id,
                    "error": str(exception) if exception else "Unknown error",
                }

        batch = service.new_batch_http_request(callback=_cb)
        for mid in ids:
            req = service.users().messages().get(
                userId="me",
                id=mid,
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            )
            batch.add(req, request_id=mid)
        batch.execute()

        # Preserve original order from the list() call
        return [results.get(mid, {"id": mid, "error": "no response"}) for mid in ids]

    # Backward-compatible API: previous code called fetch_emails for the list view.
    def fetch_emails(
        self,
        limit: int = 100,
        q: Optional[str] = None,
        label_ids: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Backed by fetch_email_headers() to keep the UI snappy.
        """
        return self.fetch_email_headers(limit=limit, q=q, label_ids=label_ids)

    # ---------- full message (on demand) ----------

    def get_full_message(self, message_id: str) -> str:
        """
        Fetch the full message by id and return a plaintext version of the body.
        Prefers text/plain; otherwise, converts HTML to text. Falls back to snippet.
        """
        service = self._ensure_credentials()
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        payload = msg.get("payload", {})
        parts = payload.get("parts", []) or []

        # helpers
        import html
        import re

        def _b64_to_text(b64_data: str) -> str:
            try:
                b = base64.urlsafe_b64decode(b64_data + "==")
                return b.decode("utf-8", errors="replace")
            except Exception:
                return ""

        def _html_to_text(html_str: str) -> str:
            # very small heuristic to convert simple HTML to text
            text = re.sub(r"<script[^>]*>.*?</script>", "", html_str, flags=re.S | re.I)
            text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
            text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
            text = re.sub(r"<li>", "- ", text, flags=re.I)
            text = re.sub(r"<[^>]+>", "", text)
            text = html.unescape(text)
            # collapse multiple newlines
            text = re.sub(r"\n\s*\n+", "\n\n", text)
            return text.strip()

        # traverse parts to find text/plain first
        candidate_html = None
        for part in [payload] + parts:
            mime = part.get("mimeType", "") or ""
            body = part.get("body", {}) or {}
            data = body.get("data")

            if mime.startswith("text/plain") and data:
                return _b64_to_text(data)

            if mime.startswith("text/html") and data and not candidate_html:
                candidate_html = data

            # nested parts
            for sub in part.get("parts", []) or []:
                smime = sub.get("mimeType", "") or ""
                sbody = (sub.get("body", {}) or {})
                sdata = sbody.get("data")

                if smime.startswith("text/plain") and sdata:
                    return _b64_to_text(sdata)

                if smime.startswith("text/html") and sdata and not candidate_html:
                    candidate_html = sdata

        if candidate_html:
            return _html_to_text(_b64_to_text(candidate_html))

        # fallback: use snippet
        return msg.get("snippet", "")

    # For code that expects fetch_full_message()
    def fetch_full_message(self, message_id: str) -> str:
        return self.get_full_message(message_id)

    # ---------- send reply ----------

    def send_reply(self, to_email: str, subject: str, body_text: str, thread_id: str):
        """
        Send a reply to an existing thread.
        """
        service = self._ensure_credentials()
        message = MIMEText(body_text)
        message["to"] = to_email
        message["subject"] = "Re: " + subject
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

        send_result = (
            service.users()
            .messages()
            .send(
                userId="me",
                body={"raw": raw_message, "threadId": thread_id},
            )
            .execute()
        )
        return send_result
