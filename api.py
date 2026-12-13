import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from db import insert_ticket, get_ticket, list_tickets, update_ticket
from agent import process_ticket
from gmail_service import (make_flow, save_credentials, get_credentials,
                           fetch_unread_emails, mark_read,
                           send_reply, is_auto_sender, clean_address)

app = FastAPI(title="AI Customer Support Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")
STATUSES = {"pending", "resolved", "awaiting_customer", "escalated"}


class TicketIn(BaseModel):
    content: str


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    reply: Optional[str] = None


# ---------- Ticket pipeline (form aur Gmail dono yahi use karte hain) ----------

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


@app.post("/tickets")
def create_ticket(body: TicketIn):
    text = body.content.strip()
    if len(text) < 3 or len(text) > 2000:
        raise HTTPException(400, "Ticket 3 se 2000 characters ke beech hona chahiye")
    return run_ticket(text)


@app.get("/tickets")
def get_tickets(status: Optional[str] = None, category: Optional[str] = None):
    return list_tickets(status, category)


@app.get("/tickets/{tid}")
def read_ticket(tid: int):
    t = get_ticket(tid)
    if not t:
        raise HTTPException(404, "Ticket nahi mila")
    return t


@app.patch("/tickets/{tid}")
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

@app.get("/stats")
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

@app.get("/auth/login")
def gmail_login():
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


@app.get("/gmail/status")
def gmail_status():
    return {"connected": get_credentials() is not None}


@app.post("/gmail/fetch")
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