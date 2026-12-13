from dotenv import load_dotenv
load_dotenv()
import os
from supabase import create_client

supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


def insert_ticket(content, extra=None):
    row = {"content": content}
    if extra:
        row.update(extra)
    res = supabase.table("tickets").insert(row).execute()
    return res.data[0]


def get_ticket(tid):
    res = supabase.table("tickets").select("*").eq("id", tid).execute()
    return res.data[0] if res.data else None


def list_tickets(status=None, category=None, limit=200):
    q = supabase.table("tickets").select("*").order("id", desc=True).limit(limit)
    if status:
        q = q.eq("status", status)
    if category:
        q = q.eq("category", category)
    return q.execute().data


def update_ticket(tid, fields):
    res = supabase.table("tickets").update(fields).eq("id", tid).execute()
    return res.data[0] if res.data else None