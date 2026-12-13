from dotenv import load_dotenv
load_dotenv()

import re
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def clean_text(t):
    t = str(t).lower()
    t = re.sub(r"<.*?>", " ", t)
    t = re.sub(r"http\S+|www\S+", " ", t)
    t = re.sub(r"\S+@\S+", " ", t)
    t = re.sub(r"\{\{.*?\}\}|\{.*?\}", " ", t)
    t = re.sub(r"[^a-z\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ---- load once ----
classifier = joblib.load("ml/ticket_classifier.pkl")
kb = pd.read_csv("ml/data/bitext.csv")[["instruction", "intent", "response"]]
kb["clean"] = kb["instruction"].apply(clean_text)
vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2)
kb_matrix = vec.fit_transform(kb["clean"])


def classify_ticket(text):
    
    probs = classifier.predict_proba([clean_text(text)])[0]
    i = probs.argmax()
    return {"category": str(classifier.classes_[i]), "confidence": round(float(probs[i]), 3)}


def search_knowledge_base(query, top_k=3):
    
    sims = cosine_similarity(vec.transform([clean_text(query)]), kb_matrix)[0]
    top = sims.argsort()[::-1][:top_k]
    return [
        {"intent": kb.iloc[i]["intent"], "score": round(float(sims[i]), 3), "answer": kb.iloc[i]["response"]}
        for i in top
    ]


def escalate_ticket(ticket_id, reason):
    
    return {"ticket_id": ticket_id, "status": "escalated", "reason": reason}


if __name__ == "__main__":
    t = "I was charged twice for my order, please help"
    print(classify_ticket(t))
    for r in search_knowledge_base(t):
        print(r["intent"], r["score"], "|", r["answer"][:120])
    print(escalate_ticket(1, "test"))