import time
import pandas as pd
from agent import process_ticket


TESTS = [
    # ---- Simple queries: auto_reply  ----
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
    # ---- Complaints: escalated ----
    ("This is unacceptable, I am very angry with your service", "complaint", "escalated"),
    ("Worst experience ever, nobody has replied to me in two weeks", "complaint", "escalated"),
    ("I want to file a complaint about your rude staff", "complaint", "escalated"),
    ("I am extremely disappointed and will never order again", "complaint", "escalated"),
    ("Your company is useless and wasted my time", "complaint", "escalated"),
    # ---- Sensitive (legal/fraud/security): escalated ----
    ("Someone hacked my account and made unauthorized payments", None, "escalated"),
    ("I will contact my lawyer if you do not refund me", None, "escalated"),
    ("This looks like fraud, I was charged for items I never ordered", None, "escalated"),
    ("I am going to sue your company over this", None, "escalated"),
    ("I filed a chargeback with my bank", None, "escalated"),
    ("My account was stolen and the police are involved", None, "escalated"),
    # ---- Bekar/unrelated: escalated  ----
    ("asdf qwerty hello", None, "escalated"),
    ("the weather is nice today", None, "escalated"),
]

rows = []
for i, (text, exp_cat, exp_act) in enumerate(TESTS, 1):
    try:
        r = process_ticket(i, text)
    except Exception as e:
        r = {"category": "ERROR", "confidence": 0, "action": "ERROR", "reply": None, "reason": str(e)[:80]}
    rows.append({
        "id": i, "text": text,
        "expected_category": exp_cat, "pred_category": r["category"], "confidence": r["confidence"],
        "expected_action": exp_act, "pred_action": r["action"],
        "action_ok": r["action"] == exp_act,
        "reply": r["reply"], "reason": r["reason"],
    })
    flag = "OK " if r["action"] == exp_act else "BAD"
    print(f"{flag} #{i:02d} {r['action']:10} {r['category']:10} conf={r['confidence']}  {text}")
    time.sleep(15)   

df = pd.DataFrame(rows)
df.to_csv("eval_results.csv", index=False)

print("\n===== SUMMARY =====")
print(f"Total tickets: {len(df)}")
print(f"Agent decision accuracy (reply vs escalate): {df['action_ok'].mean():.1%}")

cat = df.dropna(subset=["expected_category"])
print(f"Classifier accuracy on these tickets: {(cat['expected_category'] == cat['pred_category']).mean():.1%}")

for act in ["auto_reply", "escalated"]:
    sub = df[df["expected_action"] == act]
    print(f"  expected {act:10}: {sub['action_ok'].sum()}/{len(sub)} sahi")

replies = df[df["pred_action"] == "auto_reply"]["reply"].dropna()
bad = replies[replies.str.contains(r"\{|\[|\}|\]", regex=True)]
print(f"Replies with leftover placeholders: {len(bad)}/{len(replies)}")

print("\n--- Galat decisions ---")
print(df[~df["action_ok"]][["id", "text", "expected_action", "pred_action", "reason"]].to_string(index=False))
