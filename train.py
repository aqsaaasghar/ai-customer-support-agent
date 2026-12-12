import re
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# ---------- 1. Load Bitext ----------
df = pd.read_csv("ml/data/bitext.csv")
df = df[["instruction", "intent"]].rename(columns={"instruction": "text"})

# ---------- 2. Map 27 intents -> 5 categories ----------
mapping = {
    "check_invoice": "billing", "get_invoice": "billing", "payment_issue": "billing",
    "check_payment_methods": "billing", "check_cancellation_fee": "billing",
    "get_refund": "refund", "track_refund": "refund", "check_refund_policy": "refund",
    "cancel_order": "refund",
    "recover_password": "technical", "registration_problems": "technical",
    "create_account": "technical", "edit_account": "technical",
    "switch_account": "technical", "delete_account": "technical",
    "complaint": "complaint", "review": "complaint",
    "contact_customer_service": "general", "contact_human_agent": "general",
    "delivery_period": "general", "delivery_options": "general",
    "newsletter_subscription": "general", "place_order": "general",
    "change_order": "general", "track_order": "general",
    "set_up_shipping_address": "general", "change_shipping_address": "general",
}
df["category"] = df["intent"].map(mapping)
df = df.dropna(subset=["text", "category"])


# ---------- 3. Clean ----------
def clean_text(t):
    t = str(t).lower()
    t = re.sub(r"<.*?>", " ", t)
    t = re.sub(r"http\S+|www\S+", " ", t)
    t = re.sub(r"\S+@\S+", " ", t)
    t = re.sub(r"\{\{.*?\}\}|\{.*?\}", " ", t)   # placeholders
    t = re.sub(r"[^a-z\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


df["text"] = df["text"].apply(clean_text)
df = df[df["text"].str.len() > 5]
df = df.drop_duplicates(subset=["text"])
df = df[["text", "category"]]
print("Bitext (cleaned):")
print(df["category"].value_counts(), "\n")

# ---------- 4. Split Bitext ----------
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["category"], test_size=0.2, stratify=df["category"], random_state=42
)

# ---------- 5. Extra realistic tickets (apne likhe hue) ----------
extra = pd.concat([pd.read_csv("ml/data/extra_tickets.csv"),
                   pd.read_csv("ml/data/extra_tickets2.csv"),
                   pd.read_csv("ml/data/extra_tickets3.csv")], ignore_index=True)
extra["text"] = extra["text"].apply(clean_text)
extra = extra[extra["text"].str.len() > 2].drop_duplicates(subset=["text"])

# Extra ka 25% hissa test ke liye alag (taake real-style accuracy sach ho)
extra_train, extra_test = train_test_split(
    extra, test_size=0.25, stratify=extra["category"], random_state=42
)
extra_rep = pd.concat([extra_train] * 8, ignore_index=True)
X_train = pd.concat([X_train, extra_rep["text"]], ignore_index=True)
y_train = pd.concat([y_train, extra_rep["category"]], ignore_index=True)
print("Train size (extra ke sath):", len(X_train))
print("Real-style test size (extra):", len(extra_test), "\n")

# Clean data save
pd.concat([df, extra], ignore_index=True).to_csv("ml/data/tickets_clean.csv", index=False)

# ---------- 6. Train + compare ----------
models = {
    "LogisticRegression": LogisticRegression(max_iter=1000, class_weight="balanced"),
    "NaiveBayes": MultinomialNB(),
}
labels = sorted(df["category"].unique())
best_name, best_pipe, best_score = None, None, -1
for name, clf in models.items():
    pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2)), ("clf", clf)])
    pipe.fit(X_train, y_train)

    acc_bitext = accuracy_score(y_test, pipe.predict(X_test))
    acc_real = accuracy_score(extra_test["category"], pipe.predict(extra_test["text"]))
    print(f"=== {name}")
    print(f"    Bitext test accuracy     : {acc_bitext:.4f}")
    print(f"    Real-style test accuracy : {acc_real:.4f}")
    print(classification_report(extra_test["category"], pipe.predict(extra_test["text"]), zero_division=0))

    score = (acc_bitext + acc_real) / 2   # dono ka average
    if score > best_score:
        best_name, best_pipe, best_score = name, pipe, score

# ---------- 7. Confusion matrix (real-style test par) ----------
print("Best model:", best_name)
print("Labels:", labels)
print("Confusion matrix (real-style test, rows=actual, cols=predicted):")
print(confusion_matrix(extra_test["category"], best_pipe.predict(extra_test["text"]), labels=labels))

# ---------- 8. Save ----------
joblib.dump(best_pipe, "ml/ticket_classifier.pkl")

# ---------- 9. Smoke test (confidence ke sath) ----------
samples = [
    ("Why is there a double payment on my statement", "billing"),
    ("I'm really angry, nobody is helping me with anything", "complaint"),
    ("The website gives me an error when I try to log in", "technical"),
    ("I want to return the item and get a refund", "refund"),
    ("How long will delivery take to Lahore", "general"),
    ("My card got charged but the order was cancelled", "billing"),
    ("Your service is awful and I am done with this company", "complaint"),
    ("The app is not working after the update", "technical"),
    ("I have an issue with login, can you help?", "technical"),
    ("I am having trouble logging into my account", "technical"),
    ("mera refund abhi tak nahi aya", "refund"),
]
cleaned = [clean_text(s) for s, _ in samples]
preds = best_pipe.predict(cleaned)
probs = best_pipe.predict_proba(cleaned)
correct = 0
print("\nSmoke test:")
for (s, true), p, pr in zip(samples, preds, probs):
    ok = "OK " if p == true else "BAD"
    correct += p == true
    print(f"{ok} predicted={p:10} conf={pr.max():.2f} expected={true:10} <- {s}")
print(f"Smoke accuracy: {correct}/{len(samples)}")