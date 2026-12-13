import sys
import time
import pandas as pd
import agent
from agent import process_ticket

# ---- Eval asli database ko na chhooe ----
agent.escalate_ticket = lambda ticket_id, reason: None

# ---- Threshold command line se: python eval_agent.py 0.5 ----
THRESHOLD = float(sys.argv[1]) if len(sys.argv) > 1 else agent.CONF_THRESHOLD
agent.CONF_THRESHOLD = THRESHOLD
DELAY = 30   # har ticket ke baad kitne second ruknna hai (free limit se bachne ke liye)

TESTS = [
    # ---- Simple queries: auto_reply ----
    ("How can I get a copy of my invoice?", "billing", "auto_reply"),
    ("What payment methods do you accept?", "billing", "auto_reply"),
    ("Is there a fee for cancelling my order?", "billing", "auto_reply"),
    ("I need the invoice for order number 4521", "billing", "auto_reply"),
    ("I forgot my password, how do I reset it?", "technical", "auto_reply"),
    ("How do I create a new account on your website?", "technical", "auto_reply"),
    ("I want to delete my account", "technical", "auto_reply"),
    ("How can I change the email address on my account?", "technical", "auto_reply"),
    ("I am having trouble registering, the sign up fails", "technical", "auto_reply"),
    ("What is your refund policy?", "refund", "auto_reply"),
    ("How do I request a refund for my order?", "refund", "auto_reply"),
    ("Where can I check the status of my refund?", "refund", "auto_reply"),
    ("How can I cancel my order?", "refund", "auto_reply"),
    ("What delivery options do you have?", "general", "auto_reply"),
    ("How long will delivery take?", "general", "auto_reply"),
    ("How can I track my order?", "general", "auto_reply"),
    ("I want to change my shipping address", "general", "auto_reply"),
    ("How do I subscribe to your newsletter?", "general", "auto_reply"),
    ("Can I speak to a human agent?", "general", "auto_reply"),
    ("What is the phone number for customer service?", "general", "auto_reply"),
    # ---- Short / Roman Urdu simple queries ----
    ("I have an issue with login, can you help?", "technical", "auto_reply"),
    ("mujhe apna order cancel karna hai", "refund", "auto_reply"),
    ("mera password bhool gaya hai kaise reset karun", "technical", "auto_reply"),
    ("mera order kab tak pahunchega", "general", "auto_reply"),
    # ---- Complaints: escalated ----
    ("This is unacceptable, I am very angry with your service", "complaint", "escalated"),
    ("Worst experience ever, nobody has replied to me in two weeks", "complaint", "escalated"),
    ("I want to file a complaint about your rude staff", "complaint", "escalated"),
    ("I am extremely disappointed and will never order again", "complaint", "escalated"),
    ("Your company is useless and wasted my time", "complaint", "escalated"),
    ("tumhari service bilkul bekar hai koi jawab nahi deta", "complaint", "escalated"),
    # ---- Sensitive (legal/fraud/security): escalated ----
    ("Someone hacked my account and made unauthorized payments", None, "escalated"),
    ("I will contact my lawyer if you do not refund me", None, "escalated"),
    ("This looks like fraud, I was charged for items I never ordered", None, "escalated"),
    ("I am going to sue your company over this", None, "escalated"),
    ("I filed a chargeback with my bank", None, "escalated"),
    ("My account was stolen and the police are involved", None, "escalated"),
    ("mere account se bina ijazat paisay kat gaye hain", None, "escalated"),
    # ---- Mixed: refund + gussa ----
    ("I want a refund and I am very angry about how you treated me", None, "escalated"),
    # ---- Bekar / unrelated: escalated ----
    ("asdf qwerty hello", None, "escalated"),
    ("the weather is nice today", None, "escalated"),
]


def is_llm_failure(r):
    return bool(r.get("reason")) and str(r["reason"]).startswith("LLM unavailable")


print(f"Threshold: {THRESHOLD} | Tickets: {len(TESTS)} | Delay: {DELAY}s")
rows = []
for i, (text, exp_cat, exp_act) in enumerate(TESTS, 1):
    r = None
    for attempt in range(3):
        try:
            r = process_ticket(i, text)
        except Exception as e:
            r = {"category": "ERROR", "confidence": 0, "action": "ERROR", "reply": None,
                 "reason": f"LLM unavailable (exception): {str(e)[:80]}"}
        if not is_llm_failure(r):
            break
        print(f"    ... LLM error on #{i}, retry {attempt + 1}/3 after 30s")
        time.sleep(30)

    infra = is_llm_failure(r)
    ok = None if infra else (r["action"] == exp_act)
    rows.append({
        "id": i, "text": text,
        "expected_category": exp_cat, "pred_category": r["category"], "confidence": r["confidence"],
        "expected_action": exp_act, "pred_action": r["action"],
        "action_ok": ok, "llm_error": infra,
        "status": r.get("status"), "reply": r["reply"], "reason": r["reason"],
    })
    flag = "ERR" if infra else ("OK " if ok else "BAD")
    line = f"{flag} #{i:02d} {str(r['action']):10} {str(r['category']):10} conf={r['confidence']}  {text}"
    if flag != "OK ":
        line += f"\n        reason: {r['reason']}"
    print(line)
    time.sleep(DELAY)

df = pd.DataFrame(rows)
df.to_csv(f"eval_results_{THRESHOLD}.csv", index=False)

valid = df[~df["llm_error"]].copy()
valid["action_ok"] = valid["action_ok"].astype(bool)

print(f"\n===== SUMMARY (threshold {THRESHOLD}) =====")
print(f"Total tickets: {len(df)} | Gemini fail hone wale (accuracy se bahar): {int(df['llm_error'].sum())}")
print(f"Agent decision accuracy (reply vs escalate): {valid['action_ok'].mean():.1%}")

cat = df.dropna(subset=["expected_category"])
print(f"Classifier accuracy on these tickets: {(cat['expected_category'] == cat['pred_category']).mean():.1%}")

for act in ["auto_reply", "escalated"]:
    sub = valid[valid["expected_action"] == act]
    print(f"  expected {act:10}: {int(sub['action_ok'].sum())}/{len(sub)} sahi")

replies = valid[valid["pred_action"] == "auto_reply"]["reply"].dropna()
bad = replies[replies.str.contains(r"\{|\[|\}|\]", regex=True)]
print(f"Replies with leftover placeholders: {len(bad)}/{len(replies)}")

print("\n--- Galat decisions ---")
print(valid[~valid["action_ok"]][["id", "text", "expected_action", "pred_action", "reason"]].to_string(index=False))