import os
import re
import time
from google import genai
from google.genai import types
from tools import classify_ticket, search_knowledge_base, escalate_ticket

# ---------- Settings ----------

MODEL = "gemini-3.8-flash"

FALLBACK_MODELS = ["gemini-3.7-flash", "gemini-3.6-flash"]
MODELS = [MODEL] + [m for m in FALLBACK_MODELS if m != MODEL]

CONF_THRESHOLD = 0.60
RISK_WORDS = ["lawyer", "legal", "sue", "court", "fraud", "scam", "police",
              "chargeback", "stolen", "hacked", "unauthorized", "unauthorised"]

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

SYSTEM = """You are a customer support agent. For each ticket:
1. Call search_kb with the customer's question to find relevant answers.
2. If the knowledge base answers it, write a short, polite, professional reply (3-6 sentences) based on it.
   Do not invent policies, prices or links that are not in the knowledge base.
3. Never output placeholders like {{Order Number}} or [name]. Rewrite generically instead.
4. If the knowledge base does NOT cover the issue, or the case is sensitive (money disputes, legal threats,
   account security breach, angry customer), call escalate_ticket_tool with a short reason and do not write a reply.
Reply only with the final customer-facing message."""


# ---------- Placeholder helpers ----------
def fill_placeholders(t):
    """KB ke {{Order Number}} jaise placeholders ko saaf karta hai."""
    def repl(m):
        name = (m.group(1) or m.group(2)).strip().lower()
        if "name" in name or "salutation" in name:
            return ""
        return "your " + name
    return re.sub(r"\{\{(.*?)\}\}|\{(.*?)\}", repl, t)


def strip_placeholders(t):
    """Final reply mein agar koi bracket wala placeholder reh jaye to hata do."""
    t = re.sub(r"\{\{.*?\}\}|\{.*?\}|\[.*?\]", "", t)
    return re.sub(r"[ \t]{2,}", " ", t).strip()


# ---------- Main function ----------
def process_ticket(ticket_id, text):
    """Returns: {ticket_id, category, confidence, action, reply, reason}
    action: "auto_reply" ya "escalated"."""
    cls = classify_ticket(text)
    category, conf = cls["category"], cls["confidence"]
    result = {"ticket_id": ticket_id, "category": category, "confidence": conf,
              "action": None, "reply": None, "reason": None}

    # ---- Rule-based safety checks ----
    reason = None
    lowered = text.lower()
    if category == "complaint":
        reason = "Complaint: needs human handling"
    elif conf < CONF_THRESHOLD:
        reason = f"Low classifier confidence ({conf})"
    elif any(w in lowered for w in RISK_WORDS):
        reason = "Sensitive keyword detected (legal/fraud/security)"
    if reason:
        escalate_ticket(ticket_id, reason)
        result.update(action="escalated", reason=reason)
        return result

    # ---- LLM agent with tool calling ----
    state = {"escalated": None}

    def search_kb(query: str) -> list:
        """Search the support knowledge base for answers similar to the customer's question."""
        results = search_knowledge_base(query, top_k=3)
        for r in results:
            r["answer"] = fill_placeholders(r["answer"])
        return results

    def escalate_ticket_tool(reason: str) -> str:
        """Escalate this ticket to a human agent when the knowledge base cannot answer or the case is sensitive."""
        state["escalated"] = reason
        return "Ticket escalated to a human agent."

    prompt = f"Category: {category}\nCustomer ticket: {text}"
    cfg = types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.3,
                                      tools=[search_kb, escalate_ticket_tool])

    reply, err, done = "", "", False
    for m in MODELS:
        for attempt in range(3):
            try:
                resp = client.models.generate_content(model=m, contents=prompt, config=cfg)
                reply = (resp.text or "").strip()
                done = True
                break
            except Exception as e:
                err = str(e)
                if "503" in err or "UNAVAILABLE" in err or "429" in err:
                    time.sleep(3 * (attempt + 1))   
                    continue
                break   
        if done:
            break

    if state["escalated"]:
        escalate_ticket(ticket_id, state["escalated"])
        result.update(action="escalated", reason=state["escalated"])
    elif not done or not reply:
        
        reason = f"LLM unavailable, needs human: {err[:80]}"
        escalate_ticket(ticket_id, reason)
        result.update(action="escalated", reason=reason)
    else:
        result.update(action="auto_reply", reply=strip_placeholders(reply))
    return result


if __name__ == "__main__":
    tests = [
        "How do I get an invoice for my last order?",
        "I want to reset my password, I forgot it",
        "Where can I see the delivery options for my city?",
        "This is unacceptable, I am furious about your service",
        "Someone hacked my account and made unauthorized payments",
    ]
    for i, t in enumerate(tests, 1):
        r = process_ticket(i, t)
        print(f"\n#{i} {t}")
        print(f"   category={r['category']} conf={r['confidence']} action={r['action']}")
        if r["reason"]:
            print("   reason:", r["reason"])
        if r["reply"]:
            print("   reply:", r["reply"][:300])
        time.sleep(4)   