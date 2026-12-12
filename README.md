# AI-Powered Customer Support Agent

An AI agent that reads customer support tickets, classifies them with a trained ML model,
replies to simple queries using a knowledge base, and escalates complex or sensitive cases
to a human. Everything is tracked on an admin dashboard.

5th Semester AI Course Project — Aqsa Asghar (AI / backend) and Hiba Akram (frontend dashboard).

## Why this project

Support teams spend most of their time sorting tickets and answering the same questions.
This system automates the repetitive part and keeps humans for cases that need judgment.

## Features

- Ticket classification into billing, technical, complaint, refund and general
- Hybrid design: classical ML classifier + LLM agent with tool calling (Gemini)
- Auto-reply from a knowledge base; escalation for complaints, legal/fraud/security keywords and low-confidence cases
- Status tracking: pending, resolved, awaiting_customer, escalated
- Dashboard: ticket list and filters, ticket details, escalation queue, analytics, customer portal
- Supports English and Roman Urdu tickets

## How it works

```
Customer ticket
      |
      v
[Classifier]  TF-IDF + Logistic Regression  ->  category + confidence
      |
      v
[Safety rules]  complaint / low confidence / risk keywords  ->  escalate
      |
      v
[Gemini agent]  tools: search_kb, escalate_ticket_tool  ->  reply or escalate
      |
      v
[Supabase]  ticket, category, status, reply, reason
      |
      v
[React dashboard]
```

## Tech stack

| Part | Technology |
|---|---|
| Classifier | Python, scikit-learn (TF-IDF, Logistic Regression, Naive Bayes) |
| LLM agent | Google Gemini API (function calling) |
| Backend | FastAPI, Uvicorn |
| Database | Supabase (PostgreSQL) |
| Frontend | React, Vite |
| Knowledge base | JSON / CSV FAQ |

## Project structure

```
agent.py          agent logic: rules + Gemini tool calling
api.py            FastAPI endpoints
db.py             Supabase access
tools.py          classifier, knowledge base search, escalation
train.py          classifier training and evaluation
eval_agent.py     agent evaluation on test tickets
ml/               datasets and the trained model
src/App.jsx       dashboard
```

## Setup

### 1. Backend

```bash
python -m venv venv312
venv312\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
SUPABASE_URL=
SUPABASE_KEY=
GEMINI_API_KEY=
```

Run:

```bash
uvicorn api:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
npm install
npm run dev
```

Open http://localhost:5173

### 3. Database

A `tickets` table in Supabase with columns:
`id, content, category, confidence, status, reply, reason, handled_by, created_at`.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | /tickets | Submit a ticket (classify, agent decides) |
| GET | /tickets | List tickets (`status`, `category` filters) |
| GET | /tickets/{id} | Ticket details |
| PATCH | /tickets/{id} | Update status or reply (human agent) |
| GET | /stats | Dashboard statistics |

## Results

### Classifier

- A public Kaggle customer-support dataset was tested first. Accuracy was **19.8%**, which is
  random level for 5 classes, because its text and labels are unrelated.
  So we trained on the Bitext support dataset plus our own English and Roman Urdu tickets.
- Bitext test accuracy: **0.9951%**
- Real-style test (held-out English and Roman Urdu tickets): **91.5%** (43 of 47).
  This test set is small, so real-world accuracy may be lower.

### Agent evaluation

Run `python eval_agent.py`. Results for 40 test tickets:

| Metric | Result |
|---|---|
| Agent decision accuracy (reply vs escalate) | TBD |
| Classifier accuracy on test tickets | TBD |
| Wrong decisions and reasons | TBD |

## Limitations and future work

- Risk keywords are English only; Roman Urdu legal/fraud words are not detected by rules.
- Gmail integration (OAuth 2.0 + Gmail API) to receive tickets as emails.
- Multi-company support: one connected inbox per company.
- Gemini free tier rate limits slow down large evaluations.

