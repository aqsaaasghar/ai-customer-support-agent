import os
from fastapi.responses import RedirectResponse
from gmail_service import make_flow, save_credentials, get_credentials, fetch_unread_emails, mark_read

from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from db import insert_ticket, get_ticket, list_tickets, update_ticket
from agent import process_ticket   

app = FastAPI(title="AI Customer Support Agent")
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class TicketIn(BaseModel):
    content: str


@app.post("/tickets")
def create_ticket(body: TicketIn):
    text = body.content.strip()
    if len(text) < 3 or len(text) > 2000:
        raise HTTPException(400, "Ticket 3 se 2000 characters ke beech hona chahiye")

    ticket = insert_ticket(text)
    tid = ticket["id"]

    try:
        r = process_ticket(tid, text)
        # Status ab agent khud batata hai: resolved / awaiting_customer / escalated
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
@app.get("/tickets")
def get_tickets(status: Optional[str] = None, category: Optional[str] = None):
    return list_tickets(status, category)


@app.get("/tickets/{tid}")
def read_ticket(tid: int):
    t = get_ticket(tid)
    if not t:
        raise HTTPException(404, "Ticket nahi mila")
    return t
class TicketUpdate(BaseModel):
    status: Optional[str] = None
    reply: Optional[str] = None


STATUSES = {"pending", "resolved", "awaiting_customer", "escalated"}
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
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")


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
    created = []
    for em in emails:
        text = f"{em['subject']}\n{em['body']}".strip()[:1900]
        try:
            if len(text) >= 3:
                ticket = create_ticket(TicketIn(content=text))   # wohi pipeline jo form se chalti hai
                created.append(ticket.get("id") if isinstance(ticket, dict) else None)
            mark_read(service, em["id"])
        except Exception:
            continue   # is email ko unread rehne do, agli baar dobara koshish hogi
    return {"fetched": len(emails), "tickets_created": created}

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
    return update_ticket(tid, fields)


@app.get("/stats")
def stats():
    rows = list_tickets(limit=1000)
    by_category = {}
    by_status = {"pending": 0, "resolved": 0, "escalated": 0}
    ai_resolved = human_resolved = 0
    confs = []
    for t in rows:
        cat = t["category"] or "unknown"
        by_category[cat] = by_category.get(cat, 0) + 1
        by_status[t["status"]] = by_status.get(t["status"], 0) + 1
        if t["status"] == "resolved":
            if t["handled_by"] == "ai":
                ai_resolved += 1
            elif t["handled_by"] == "human":
                human_resolved += 1
        if t["confidence"] is not None:
            confs.append(t["confidence"])
    total = len(rows)
    return {
        "total": total,
        "by_category": by_category,
        "by_status": by_status,
        "ai_resolved": ai_resolved,
        "human_resolved": human_resolved,
        "resolution_rate": round(by_status["resolved"] / total * 100, 1) if total else 0,
        "avg_confidence": round(sum(confs) / len(confs), 3) if confs else None,
    }