import base64
import hashlib
import hmac
import os
import time
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from db import insert_ticket, get_ticket, list_tickets, update_ticket
from agent import process_ticket
from gmail_service import (make_flow, save_credentials, get_credentials,
                           fetch_unread_emails, mark_read,
                           send_reply, is_auto_sender, clean_address)

app = FastAPI(title="AI Customer Support Agent")

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", FRONTEND_URL],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATUSES = {"pending", "resolved", "awaiting_customer", "escalated"}

# ---------- Admin login (token) ----------

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
AUTH_SECRET = os.environ.get("AUTH_SECRET", "dev-secret-change-me")
TOKEN_TTL = 12 * 3600   # 12 ghante


def _sign(text):
    return hmac.new(AUTH_SECRET.encode(), text.encode(), hashlib.sha256).hexdigest()


def make_token(email):
    payload = f"{email}|{int(time.time()) + TOKEN_TTL}"
    raw = f"{payload}|{_sign(payload)}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def verify_token(token):
    try:
        raw = base64.urlsafe_b64decode(token.encode()).decode()
        email, exp, sig = raw.rsplit("|", 2)
        if hmac.compare_digest(sig, _sign(f"{email}|{exp}")) and int(exp) > time.time():
            return email
    except Exception:
        pass
    return None


def require_admin(authorization: Optional[str] = Header(None)):
    token = (authorization or "").replace("Bearer ", "").strip()
    if not verify_token(token):
        raise HTTPException(401, "Please sign in")


ADMIN = [Depends(require_admin)]


class LoginIn(BaseModel):
    email: str
    password: str


@app.post("/auth/login")
def admin_login(body: LoginIn):
    if not ADMIN_EMAIL or not ADMIN_PASSWORD:
        raise HTTPException(500, "ADMIN_EMAIL / ADMIN_PASSWORD .env mein set nahi hain")
    email_ok = hmac.compare_digest(body.email.strip().lower().encode(), ADMIN_EMAIL.lower().encode())
    pass_ok = hmac.compare_digest(body.password.encode(), ADMIN_PASSWORD.encode())
    if not (email_ok and pass_ok):
        raise HTTPException(401, "Invalid email or password.")
    return {"access_token": make_token(ADMIN_EMAIL), "token_type": "bearer",
            "admin": {"name": "Administrator", "email": ADMIN_EMAIL}}


# ---------- Ticket pipeline (form aur Gmail dono yahi use karte hain) ----------

class TicketIn(BaseModel):
    content: str


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    reply: Optional[str] = None


def run_ticket(text, extra=None):
    ticket = insert_ticket(text, extra)
    tid = ticket["id"]
    try:
        r = process_ticket(tid, text)
        # Status agent khud batata hai: resolved / awaiting_customer / escalated
        status = r["status"] or "pending"
        handled_by = None if r["action"] == "escalated" else "ai"
        return update_ticket(tid, {
            "category": r["category"],
            "confidence": r["confidence"],
            "status": status,
            "reply": r["reply"],
            "reason": r["reason"],
            "handled_by": handled_by,
        })
    except Exception as e:
        return update_ticket(tid, {"reason": f"Agent error: {str(e)[:150]}"})


def send_ticket_email(ticket, reply_text, my_address=""):
    """Customer ko usi email thread mein jawab bhejta hai. True = bhej diya."""
    to = ticket.get("customer_email")
    if not to or not reply_text:
        return False                      # form wala ticket ya khali jawab
    if is_auto_sender(to) or clean_address(to) == my_address:
        return False                      # noreply / automatic / apni hi email
    try:
        send_reply(to, ticket.get("subject"), reply_text,
                   ticket.get("gmail_thread_id"), ticket.get("gmail_message_id"))
        return True
    except Exception as e:
        print("Email send failed:", e)
        return False


@app.post("/tickets", dependencies=ADMIN)
def create_ticket(body: TicketIn):
    text = body.content.strip()
    if len(text) < 3 or len(text) > 2000:
        raise HTTPException(400, "Ticket 3 se 2000 characters ke beech hona chahiye")
    return run_ticket(text)


@app.get("/tickets", dependencies=ADMIN)
def get_tickets(status: Optional[str] = None, category: Optional[str] = None):
    return list_tickets(status, category)


@app.get("/tickets/{tid}", dependencies=ADMIN)
def read_ticket(tid: int):
    t = get_ticket(tid)
    if not t:
        raise HTTPException(404, "Ticket nahi mila")
    return t


@app.patch("/tickets/{tid}", dependencies=ADMIN)
def patch_ticket(tid: int, body: TicketUpdate):
    """Admin ticket ka status badle ya apna reply likhe."""
    t = get_ticket(tid)
    if not t:
        raise HTTPException(404, "Ticket nahi mila")
    if body.status is not None and body.status not in STATUSES:
        raise HTTPException(400, f"status in mein se ho: {sorted(STATUSES)}")

    fields = {}
    if body.status is not None:
        fields["status"] = body.status
        fields["handled_by"] = "human" if body.status == "resolved" else None
    if body.reply is not None:
        fields["reply"] = body.reply
        if body.status is None:
            fields["handled_by"] = "human"
    if not fields:
        return t

    updated = update_ticket(tid, fields)

    # "Send & resolve" dabaya (reply + resolved) -> customer ko email bhi bhejo
    if body.reply and body.status == "resolved":
        if send_ticket_email(t, body.reply):
            updated = update_ticket(tid, {"reply_sent": True})
    return updated


# ---------- Stats ----------

@app.get("/stats", dependencies=ADMIN)
def get_stats():
    tickets = list_tickets(None, None)
    by_category = {}
    by_status = {"pending": 0, "resolved": 0, "awaiting_customer": 0, "escalated": 0}
    ai_resolved = human_resolved = 0
    confs = []
    for t in tickets:
        cat = t.get("category") or "unknown"
        by_category[cat] = by_category.get(cat, 0) + 1
        st = t.get("status") or "pending"
        by_status[st] = by_status.get(st, 0) + 1
        if st == "resolved" and t.get("handled_by") == "ai":
            ai_resolved += 1
        if st == "resolved" and t.get("handled_by") == "human":
            human_resolved += 1
        if t.get("confidence") is not None:
            confs.append(float(t["confidence"]))
    total = len(tickets)
    return {
        "total": total,
        "by_category": by_category,
        "by_status": by_status,
        "ai_resolved": ai_resolved,
        "human_resolved": human_resolved,
        "resolution_rate": round(by_status["resolved"] / total * 100, 1) if total else 0,
        "avg_confidence": round(sum(confs) / len(confs), 3) if confs else None,
    }


# ---------- Gmail ----------

@app.get("/gmail/connect")
def gmail_connect(token: str = ""):
    # Browser seedha Google par jata hai (header nahi bhej sakta), is liye token URL mein
    if not verify_token(token):
        raise HTTPException(401, "Please sign in first")
    flow = make_flow()
    url, _ = flow.authorization_url(access_type="offline", prompt="consent",
                                    include_granted_scopes="true")
    return RedirectResponse(url)


@app.get("/auth/callback")
def gmail_callback(code: str):
    flow = make_flow()
    flow.fetch_token(code=code)
    save_credentials(flow.credentials)
    return RedirectResponse(FRONTEND_URL + "?gmail=connected")


@app.get("/gmail/status", dependencies=ADMIN)
def gmail_status():
    return {"connected": get_credentials() is not None}


@app.post("/gmail/fetch", dependencies=ADMIN)
def gmail_fetch():
    try:
        service, emails = fetch_unread_emails()
    except RuntimeError as e:
        raise HTTPException(400, str(e))

    try:   # apna Gmail address (apni hi email ko jawab dene se bachne ke liye)
        me = service.users().getProfile(userId="me").execute().get("emailAddress", "").lower()
    except Exception:
        me = ""

    created, sent = [], 0
    for em in emails:
        text = f"{em['subject']}\n{em['body']}".strip()[:1900]
        try:
            if len(text) >= 3:
                ticket = run_ticket(text, {
                    "customer_email": clean_address(em["from"]),
                    "subject": (em["subject"] or "")[:200],
                    "gmail_thread_id": em.get("thread_id"),
                    "gmail_message_id": em.get("message_id"),
                })
                created.append(ticket.get("id"))
                # Sirf AI ke jawab khud jayen. Escalated par insaan faisla karega.
                if (ticket.get("handled_by") == "ai"
                        and ticket.get("status") in ("resolved", "awaiting_customer")
                        and ticket.get("reply")):
                    if send_ticket_email(ticket, ticket["reply"], me):
                        update_ticket(ticket["id"], {"reply_sent": True})
                        sent += 1
            mark_read(service, em["id"])
        except Exception:
            continue   # is email ko unread rehne do, agli baar dobara koshish hogi
    return {"fetched": len(emails), "tickets_created": created, "replies_sent": sent}