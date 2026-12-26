import os
import re
import json
import base64
from email.message import EmailMessage
from email.utils import parseaddr
from dotenv import load_dotenv
load_dotenv()

# Local development ke liye (http://localhost par OAuth chalane ke liye)
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
TOKEN_FILE = "token.json"
USE_DB = os.environ.get("TOKEN_STORAGE", "file") == "db"   # server par "db", local par file


def make_flow():
    config = {"web": {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": [os.environ["GOOGLE_REDIRECT_URI"]],
    }}
    flow = Flow.from_client_config(config, scopes=SCOPES, autogenerate_code_verifier=False)
    flow.redirect_uri = os.environ["GOOGLE_REDIRECT_URI"]
    return flow


def _db():
    from db import supabase
    return supabase


def save_credentials(creds):
    data = creds.to_json()
    if USE_DB:
        _db().table("gmail_tokens").upsert({"id": 1, "data": data}).execute()
    else:
        with open(TOKEN_FILE, "w") as f:
            f.write(data)


def _load_token_info():
    if USE_DB:
        res = _db().table("gmail_tokens").select("data").eq("id", 1).execute()
        return json.loads(res.data[0]["data"]) if res.data else None
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        return json.load(f)


def get_credentials():
    info = _load_token_info()
    if not info:
        return None
    creds = Credentials.from_authorized_user_info(info, SCOPES)
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            save_credentials(creds)
        except Exception:
            return None   # login expire ho gaya -> dashboard par dobara Connect Gmail dikhe ga
    return creds if creds.valid else None


def get_service():
    creds = get_credentials()
    if not creds:
        raise RuntimeError("Gmail connected nahi hai. Pehle Connect Gmail dabayein.")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _get_body(payload):
    """Email ka plain text hissa nikalta hai."""
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
    for part in payload.get("parts", []) or []:
        text = _get_body(part)
        if text:
            return text
    return ""


def _clean_body(text):
    lines = [l for l in text.splitlines() if not l.strip().startswith(">")]
    text = "\n".join(lines).split("\nOn ")[0]   # purane quoted reply hata do
    return re.sub(r"\n{3,}", "\n\n", text).strip()[:1500]


def fetch_unread_emails(max_results=10):
    service = get_service()
    res = service.users().messages().list(
        userId="me", q="is:unread in:inbox", maxResults=max_results).execute()
    emails = []
    for m in res.get("messages", []):
        msg = service.users().messages().get(userId="me", id=m["id"], format="full").execute()
        headers = {h["name"].lower(): h["value"] for h in msg["payload"].get("headers", [])}
        body = _clean_body(_get_body(msg["payload"])) or msg.get("snippet", "")
        emails.append({"id": m["id"],
                       "thread_id": msg.get("threadId"),
                       "message_id": headers.get("message-id", ""),
                       "from": headers.get("from", ""),
                       "subject": headers.get("subject", ""),
                       "body": body})
    return service, emails


def mark_read(service, msg_id):
    service.users().messages().modify(
        userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD"]}).execute()


# ---------- Customer ko jawab bhejna ----------

AUTO_SENDER_HINTS = (
    "noreply", "no-reply", "donotreply", "do-not-reply",
    "mailer-daemon", "notifications@", "newsletter",
    "@accounts.google.com", "@google.com",
)


def clean_address(sender):
    """'Ali <ali@gmail.com>' -> 'ali@gmail.com'"""
    return parseaddr(sender or "")[1].lower()


def is_auto_sender(sender):
    """True agar email kisi automatic/noreply sender ki hai (jawab nahi bhejna)."""
    addr = clean_address(sender)
    return (not addr) or any(h in addr for h in AUTO_SENDER_HINTS)


def send_reply(to_email, subject, body, thread_id=None, in_reply_to=None):
    """Jawab usi email thread mein bhejta hai."""
    service = get_service()
    msg = EmailMessage()
    msg["To"] = to_email
    subj = subject or "Your support request"
    msg["Subject"] = subj if subj.lower().startswith("re:") else f"Re: {subj}"
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to
    msg.set_content(body)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    payload = {"raw": raw}
    if thread_id:
        payload["threadId"] = thread_id
    return service.users().messages().send(userId="me", body=payload).execute()